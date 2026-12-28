"""Reading the PDF of a manual and saving its text, one row per page."""

import logging
import re
import unicodedata
from typing import BinaryIO

from fastapi import HTTPException, status
from pypdf import PasswordType, PdfReader
from sqlalchemy import delete, func, or_
from sqlalchemy.orm import Session

from app.mileage import lock_vehicle
from app.models import MANUAL_LANGUAGES, Manual, ManualPage, Vehicle

MAX_FILE_SIZE = 50 * 1024 * 1024
MAX_PAGES = 1_000
# The average of all pages. Many scans have a stamp or a page number as text, so
# a little text doesn't mean that the pages can be read.
MIN_CHARACTERS_PER_PAGE = 50
# A PDF starts with this, sometimes after a few other bytes.
PDF_MARK = b"%PDF-"
PDF_MARK_WITHIN = 1024

# A hyphen between two letters, with a line break after it. The second letter is
# only looked at and not replaced. Some PDFs use one of the two other hyphens.
SPLIT_WORD = re.compile(
    r"(?<=[^\W\d_])[-\N{SOFT HYPHEN}\N{HYPHEN}][^\S\n]*\n[^\S\n]*(?=([^\W\d_]))"
)
# Single characters such as "ﬁ" that stand for two or three letters.
LIGATURES = {
    code: unicodedata.normalize("NFKC", chr(code)) for code in range(0xFB00, 0xFB07)
}

# A page without text needs no vector.
PAGE_IS_READY = or_(ManualPage.embedding.is_not(None), ManualPage.content == "")

# pypdf writes long warnings about PDFs that it can read without a problem.
logging.getLogger("pypdf").setLevel(logging.ERROR)


def remove_unsavable(text: str) -> str:
    """Remove the characters that PostgreSQL can't save.

    These are the null character and halves of characters, which pypdf returns
    for some fonts. Two halves that belong together become one character.
    """
    text = text.replace("\0", "")
    return text.encode("utf-16", "surrogatepass").decode("utf-16", "ignore")


def clean_text(text: str) -> str:
    text = remove_unsavable(text).translate(LIGATURES)
    # Before an uppercase letter, the hyphen usually belongs to the word.
    text = SPLIT_WORD.sub(lambda hyphen: "" if hyphen[1].islower() else hyphen[0], text)
    return text.strip()


def refusal(reason: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, reason)


def read_pages(file: BinaryIO) -> list[str]:
    """Return the text of every page of a PDF, or answer 422."""
    unreadable = refusal("This file can't be read as a PDF")
    # Without this check, pypdf can search a big file of another kind for a
    # minute.
    if PDF_MARK not in file.read(PDF_MARK_WITHIN):
        raise unreadable
    try:
        reader = PdfReader(file)
        # A PDF that only needs a password for changes opens with an empty one.
        if reader.is_encrypted and reader.decrypt("") == PasswordType.NOT_DECRYPTED:
            raise refusal("This PDF needs a password")
        if len(reader.pages) > MAX_PAGES:
            raise refusal(f"The PDF has more than {MAX_PAGES:,} pages")
        texts = [page.extract_text() for page in reader.pages]
    except HTTPException:
        raise
    except Exception:
        # A damaged PDF can cause any kind of error, not only those of pypdf.
        raise unreadable from None

    pages = [clean_text(text) for text in texts]
    characters = sum(len(page) for page in pages)
    if not pages or characters < MIN_CHARACTERS_PER_PAGE * len(pages):
        raise refusal("This PDF has no text. It is probably a scan.")
    return pages


def save_manual(
    session: Session, vehicle: Vehicle, file_name: str, language: str, pages: list[str]
) -> None:
    """Replace the manual of the vehicle. The caller has to commit."""
    # Without the lock, two uploads at the same time could both delete the old
    # manual, and the second one couldn't save its own.
    lock_vehicle(session, vehicle)
    session.execute(delete(Manual).where(Manual.vehicle_id == vehicle.id))
    manual = Manual(
        vehicle_id=vehicle.id, file_name=remove_unsavable(file_name), language=language
    )
    session.add(manual)
    # The pages need the id of the manual.
    session.flush()
    session.add_all(
        ManualPage(
            manual_id=manual.id,
            page_number=number,
            content=content,
            search_vector=func.to_tsvector(MANUAL_LANGUAGES[language], content),
        )
        for number, content in enumerate(pages, start=1)
    )
    session.flush()

"""Reading the PDF of a manual, saving its text page by page, and searching it."""

import logging
import re
import unicodedata
from collections import defaultdict
from functools import reduce
from typing import BinaryIO

from fastapi import HTTPException, status
from pypdf import PasswordType, PdfReader
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.mileage import lock_vehicle
from app.models import MANUAL_LANGUAGES, Manual, ManualPage, Vehicle
from app.n8n_tools import Excerpt, PreparedQuestion

MAX_FILE_SIZE = 50 * 1024 * 1024
MAX_PAGES = 1_000
# The average of all pages. Many scans have a stamp or a page number as text, so
# a little text doesn't mean that the pages can be read.
MIN_CHARACTERS_PER_PAGE = 50
# A PDF starts with this, sometimes after a few other bytes.
PDF_MARK = b"%PDF-"
PDF_MARK_WITHIN = 1024

# Each of the two searches finds so many pages, and the best ones go to Gemini.
PAGES_PER_SEARCH = 20
PAGES_PER_QUESTION = 6
# The usual number for merging two searches. It keeps the first place of one search
# from counting more than a good place in both.
RANK_CONSTANT = 60
# Without spaces. A shorter text could be on almost any page.
MIN_EXCERPT_CHARACTERS = 10

# A hyphen between two letters, with a line break after it. The second letter is
# only looked at and not replaced. Some PDFs use one of the two other hyphens.
SPLIT_WORD = re.compile(
    r"(?<=[^\W\d_])[-\N{SOFT HYPHEN}\N{HYPHEN}][^\S\n]*\n[^\S\n]*(?=([^\W\d_]))"
)
# Single characters such as "ﬁ" that stand for two or three letters.
LIGATURES = {
    code: unicodedata.normalize("NFKC", chr(code)) for code in range(0xFB00, 0xFB07)
}

# Gemini sometimes writes a quote or a dash in another way than the manual.
PLAIN_CHARACTERS = str.maketrans(
    dict.fromkeys("‘’‚‛‹›′", "'")
    | dict.fromkeys("“”„‟«»″", '"')
    | dict.fromkeys("\N{HYPHEN}\N{NON-BREAKING HYPHEN}‒–—―−", "-")
)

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


def search_by_words(
    session: Session, manual_id: int, language: str, terms: list[str]
) -> list[int]:
    """Return the numbers of the pages with one of the terms, the best one first."""
    if not terms:
        return []
    queries = [
        func.plainto_tsquery(MANUAL_LANGUAGES[language], remove_unsavable(term))
        for term in terms
    ]
    # || means that one of the two queries has to match.
    query = reduce(lambda one, other: one.op("||")(other), queries)
    rank = func.ts_rank(ManualPage.search_vector, query)
    pages = (
        select(ManualPage.page_number)
        .where(
            ManualPage.manual_id == manual_id,
            ManualPage.search_vector.bool_op("@@")(query),
        )
        .order_by(rank.desc(), ManualPage.page_number)
        .limit(PAGES_PER_SEARCH)
    )
    return list(session.scalars(pages))


def search_by_meaning(
    session: Session, manual_id: int, vector: list[float]
) -> list[int]:
    """Return the numbers of the pages closest to the question, the best one first."""
    distance = ManualPage.embedding.cosine_distance(vector)
    pages = (
        select(ManualPage.page_number)
        .where(ManualPage.manual_id == manual_id, ManualPage.embedding.is_not(None))
        .order_by(distance, ManualPage.page_number)
        .limit(PAGES_PER_SEARCH)
    )
    return list(session.scalars(pages))


def merge_searches(*searches: list[int]) -> dict[int, float]:
    """Merge the results with reciprocal rank fusion.

    Return the sum of every page, the highest one first.
    """
    sums = defaultdict(float)
    for pages in searches:
        for place, page in enumerate(pages, start=1):
            sums[page] += 1 / (RANK_CONSTANT + place)
    return dict(sorted(sums.items(), key=lambda item: (-item[1], item[0])))


def find_pages(
    session: Session, manual_id: int, language: str, question: PreparedQuestion
) -> dict[int, str]:
    """Return the text of the best pages for a question, the best one first."""
    searches = [search_by_words(session, manual_id, language, question.search_terms)]
    if question.embedding is not None:
        searches.append(search_by_meaning(session, manual_id, question.embedding))
    best = list(merge_searches(*searches))[:PAGES_PER_QUESTION]
    rows = session.execute(
        select(ManualPage.page_number, ManualPage.content).where(
            ManualPage.manual_id == manual_id, ManualPage.page_number.in_(best)
        )
    )
    texts = {row.page_number: row.content for row in rows}
    # The manual can be deleted between two of these queries.
    return {number: texts[number] for number in best if number in texts}


def simplify(text: str) -> str:
    """Return the text without spaces, and with plain quotes and dashes."""
    return "".join(text.split()).translate(PLAIN_CHARACTERS)


def keep_valid_excerpts(
    excerpts: list[Excerpt], pages: dict[int, str]
) -> list[Excerpt]:
    """Return only the excerpts that really are on their page.

    The pages are the ones that Gemini got.
    """
    simple_pages = {number: simplify(text) for number, text in pages.items()}
    return [
        each
        for each in excerpts
        if len(simplify(each.excerpt)) >= MIN_EXCERPT_CHARACTERS
        and simplify(each.excerpt) in simple_pages.get(each.page_number, "")
    ]

import pytest
from helpers import all_rows, new_pdf, new_vehicle, save
from sqlalchemy import delete, func, select, update

from app.manuals import MAX_FILE_SIZE, clean_text
from app.models import EMBEDDING_DIMENSIONS, Manual, ManualPage, Vehicle

# Long enough that a PDF with this text on every page isn't a scan.
TIRES = "Check the tire pressure once a month, also the spare wheel."
WIPERS = "Replace the wiper blades about once a year, before the winter."
VECTOR = [0.5] * EMBEDDING_DIMENSIONS


def address(vehicle: Vehicle) -> str:
    return f"/api/vehicles/{vehicle.id}/manual"


def upload(client, vehicle, content: bytes, language="en", file_name="megane.pdf"):
    return client.put(
        address(vehicle),
        files={"file": (file_name, content, "application/pdf")},
        data={"language": language},
    )


def pages(session, vehicle) -> dict[int, str]:
    """Return the text of every page of the vehicle's manual."""
    rows = session.execute(
        select(ManualPage.page_number, ManualPage.content)
        .join(Manual, Manual.id == ManualPage.manual_id)
        .where(Manual.vehicle_id == vehicle.id)
        .order_by(ManualPage.page_number)
    )
    return dict(tuple(row) for row in rows)


@pytest.fixture
def old_manual(user_client, session, vehicle) -> None:
    """A manual with two pages. The first one already has its vector."""
    response = upload(user_client, vehicle, new_pdf(TIRES, WIPERS), file_name="old.pdf")
    assert response.status_code == 200
    session.execute(
        update(ManualPage)
        .where(ManualPage.page_number == 1)
        .values(embedding=VECTOR)
        .execution_options(synchronize_session=False)
    )


# Uploading


def test_a_vehicle_has_no_manual_at_first(user_client, vehicle):
    response = user_client.get(address(vehicle))

    assert response.status_code == 200
    assert response.json() is None


def test_an_upload_saves_the_text_of_every_page(user_client, session, vehicle):
    response = upload(user_client, vehicle, new_pdf(TIRES, WIPERS))

    assert response.status_code == 200
    assert response.json() == {
        "file_name": "megane.pdf",
        "language": "en",
        "page_count": 2,
        "ready_page_count": 0,
        "is_preparing": False,
    }
    assert user_client.get(address(vehicle)).json() == response.json()
    assert pages(session, vehicle) == {1: TIRES, 2: WIPERS}


def test_empty_pages_keep_their_number_and_are_ready(user_client, session, vehicle):
    response = upload(user_client, vehicle, new_pdf("", TIRES * 2, " \n ", WIPERS * 2))

    assert response.json()["page_count"] == 4
    assert response.json()["ready_page_count"] == 2
    assert pages(session, vehicle) == {1: "", 2: TIRES * 2, 3: "", 4: WIPERS * 2}


def test_pages_with_a_vector_are_ready(user_client, vehicle, old_manual):
    manual = user_client.get(address(vehicle)).json()

    assert (manual["page_count"], manual["ready_page_count"]) == (2, 1)


def test_a_new_manual_replaces_the_old_one(
    user_client, session, user, vehicle, old_manual
):
    other_vehicle = save(session, new_vehicle(user))
    upload(user_client, other_vehicle, new_pdf(TIRES))

    response = upload(user_client, vehicle, new_pdf(WIPERS), "de", "new.pdf")

    assert response.json() == {
        "file_name": "new.pdf",
        "language": "de",
        "page_count": 1,
        "ready_page_count": 0,
        "is_preparing": False,
    }
    assert pages(session, vehicle) == {1: WIPERS}
    assert pages(session, other_vehicle) == {1: TIRES}


@pytest.mark.parametrize(
    ("language", "configuration", "content", "question"),
    [
        ("en", "english", "Checking the tires", "check tire"),
        ("bs", "serbian", "Provjerite nivo ulja u motoru", "ulje motor"),
        ("de", "german", "Die Reifen regelmäßig prüfen", "regelmäßige Reifens"),
    ],
)
def test_the_search_knows_other_forms_of_a_word(
    user_client, session, vehicle, language, configuration, content, question
):
    upload(user_client, vehicle, new_pdf(f"{content}\n{'.' * 50}"), language)

    query = func.plainto_tsquery(configuration, question)
    found = session.scalars(
        select(ManualPage.content).where(ManualPage.search_vector.bool_op("@@")(query))
    )
    assert len(found.all()) == 1


# Refused uploads


REFUSED_FILES = {
    "another file": (b"Not a PDF. " * 100, "This file can't be read as a PDF"),
    "empty": (b"", "This file can't be read as a PDF"),
    "only the start": (new_pdf(TIRES)[:200], "This file can't be read as a PDF"),
    "a password": (
        new_pdf(TIRES, user_password="secret"),
        "This PDF needs a password",
    ),
    "1,001 pages": (new_pdf(*[TIRES] * 1_001), "The PDF has more than 1,000 pages"),
    "no text": (new_pdf("", ""), "This PDF has no text. It is probably a scan."),
    "only a stamp": (
        new_pdf(*["Scan 24 December 2026"] * 10),
        "This PDF has no text. It is probably a scan.",
    ),
    "no pages": (new_pdf(), "This PDF has no text. It is probably a scan."),
}


@pytest.mark.parametrize(
    ("content", "sentence"), REFUSED_FILES.values(), ids=REFUSED_FILES
)
def test_a_refused_file_leaves_the_old_manual(
    user_client, session, vehicle, old_manual, content, sentence
):
    rows = all_rows(session)

    response = upload(user_client, vehicle, content)

    assert response.status_code == 422
    assert response.json() == {"detail": sentence}
    assert all_rows(session) == rows


def test_a_refused_file_saves_nothing(user_client, session, vehicle):
    assert upload(user_client, vehicle, b"Not a PDF").status_code == 422

    assert user_client.get(address(vehicle)).json() is None


def test_a_file_has_at_most_50_mb(user_client, session, vehicle, old_manual):
    rows = all_rows(session)
    assert MAX_FILE_SIZE == 50 * 1024 * 1024
    largest = bytes(MAX_FILE_SIZE)

    # It isn't a PDF, but its size is allowed.
    assert upload(user_client, vehicle, largest).status_code == 422

    response = upload(user_client, vehicle, largest + b"\0")
    assert response.status_code == 413
    assert response.json() == {"detail": "The file is larger than 50 MB"}
    assert all_rows(session) == rows


def test_1000_pages_are_accepted(user_client, vehicle):
    response = upload(user_client, vehicle, new_pdf(*[TIRES] * 1_000))

    assert response.status_code == 200
    assert response.json()["page_count"] == 1_000


@pytest.mark.parametrize(("characters", "status_code"), [(99, 422), (100, 200)])
def test_a_page_needs_50_characters_on_average(
    user_client, vehicle, characters, status_code
):
    response = upload(user_client, vehicle, new_pdf("a" * characters, ""))

    assert response.status_code == status_code


def test_a_pdf_that_only_protects_changes_is_accepted(user_client, session, vehicle):
    content = new_pdf(
        TIRES, user_password="", owner_password="secret", algorithm="AES-256"
    )

    assert upload(user_client, vehicle, content).status_code == 200
    assert pages(session, vehicle) == {1: TIRES}


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"files": {"other": b""}}, "file"),
        ({"files": None}, "file"),
        ({"data": {}}, "language"),
        ({"data": {"language": ""}}, "language"),
        ({"data": {"language": "hr"}}, "language"),
        ({"data": {"language": "EN"}}, "language"),
    ],
)
def test_invalid_fields_are_listed(
    user_client, session, vehicle, old_manual, changes, field
):
    rows = all_rows(session)
    values = {"files": {"file": new_pdf(TIRES)}, "data": {"language": "en"}}

    response = user_client.put(address(vehicle), **values | changes)

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert all_rows(session) == rows


def test_a_vehicle_that_is_deleted_during_the_upload(
    user_client, session, vehicle, monkeypatch
):
    def delete_vehicle_meanwhile(file):
        session.execute(delete(Vehicle).where(Vehicle.id == vehicle.id))
        return [TIRES]

    monkeypatch.setattr("app.routers.manual.read_pages", delete_vehicle_meanwhile)

    response = upload(user_client, vehicle, new_pdf(TIRES))

    assert response.status_code == 404
    assert response.json() == {"detail": "Vehicle not found"}


# The text


@pytest.mark.parametrize(
    ("text", "cleaned"),
    [
        ("the main-\ntenance", "the maintenance"),
        ("the main- \n tenance", "the maintenance"),
        ("a main-\nte-\nnance b", "a maintenance b"),
        ("koč-\nnice", "kočnice"),
        ("prüf-\nöl", "prüföl"),
        ("the main\u00ad\ntenance", "the maintenance"),
        ("the main\u2010\ntenance", "the maintenance"),
        # The hyphen stays.
        ("the main-tenance", "the main-tenance"),
        ("Diesel-\nMotor", "Diesel-\nMotor"),
        ("SAE 5-\nw30", "SAE 5-\nw30"),
        ("the 2-\n3 years", "the 2-\n3 years"),
        ("a list -\nof words", "a list -\nof words"),
        ("main-\n\ntenance", "main-\n\ntenance"),
        # Ligatures
        ("oil \ufb01lter", "oil filter"),
        ("o\ufb00, \ufb02uid, o\ufb03ce", "off, fluid, office"),
        ("re-\n\ufb01ll", "refill"),
        # Characters that PostgreSQL can't save
        ("the\0 oil", "the oil"),
        ("the main-\0\ntenance", "the maintenance"),
        ("the \ud83d oil", "the  oil"),
        ("the \ud83d\ude97", "the 🚗"),
        ("  \n the oil\n", "the oil"),
        ("", ""),
    ],
)
def test_the_text_is_cleaned(text, cleaned):
    assert clean_text(text) == cleaned


def test_the_text_of_a_pdf_is_cleaned(user_client, session, vehicle):
    content = new_pdf(f"Main-\ntenance of the oil \ufb01l\0ter \ud83d\n{TIRES}")

    assert upload(user_client, vehicle, content).status_code == 200
    assert pages(session, vehicle) == {1: f"Maintenance of the oil filter \n{TIRES}"}


# Deleting


def test_deleting_the_manual(user_client, session, user, vehicle, old_manual):
    other_vehicle = save(session, new_vehicle(user))
    upload(user_client, other_vehicle, new_pdf(TIRES))

    response = user_client.delete(address(vehicle))

    assert response.status_code == 204
    assert user_client.get(address(vehicle)).json() is None
    assert user_client.get(f"/api/vehicles/{vehicle.id}").status_code == 200
    assert session.scalar(select(func.count()).select_from(ManualPage)) == 1
    assert pages(session, other_vehicle) == {1: TIRES}


def test_without_a_manual_there_is_nothing_to_delete(user_client, vehicle):
    response = user_client.delete(address(vehicle))

    assert response.status_code == 404
    assert response.json() == {"detail": "Manual not found"}

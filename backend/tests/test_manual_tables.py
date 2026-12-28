import pytest
from helpers import MISSING_ID, ids, new_vehicle, save
from sqlalchemy import delete, func, insert, null, select
from sqlalchemy.exc import DataError, IntegrityError

from app.models import EMBEDDING_DIMENSIONS, Manual, ManualPage, Vehicle


def new_manual(vehicle: Vehicle, **changes) -> Manual:
    values = {"vehicle_id": vehicle.id, "file_name": "manual.pdf", "language": "en"}
    return Manual(**values | changes)


def page_values(manual: Manual, **changes) -> dict:
    values = {
        "manual_id": manual.id,
        "page_number": 1,
        "content": "Check the tire pressure every month.",
    }
    values |= changes
    values.setdefault(
        "search_vector", func.to_tsvector("english", values["content"] or "")
    )
    return values


def new_page(manual: Manual, **changes) -> ManualPage:
    return ManualPage(**page_values(manual, **changes))


@pytest.fixture
def manual(session, vehicle) -> Manual:
    return save(session, new_manual(vehicle))


@pytest.fixture
def other_manual(session, user) -> Manual:
    """The manual of the user's second vehicle."""
    return save(session, new_manual(save(session, new_vehicle(user))))


def pages(session) -> set[tuple[int, int]]:
    """Return all pages as pairs of manual and page number."""
    rows = session.execute(select(ManualPage.manual_id, ManualPage.page_number))
    return {tuple(row) for row in rows}


# manuals


def test_a_vehicle_has_one_manual(vehicle, manual, assert_refused):
    assert_refused(new_manual(vehicle), "uq_manuals_vehicle_id")


@pytest.mark.parametrize("language", ["DE", "deu", "d", "", "d1", "de\n", "german"])
def test_a_language_must_be_a_two_letter_code(vehicle, assert_refused, language):
    assert_refused(new_manual(vehicle, language=language), "ck_manuals_language_code")


@pytest.mark.parametrize("language", ["de", "en", "hr"])
def test_language_codes_are_accepted(session, vehicle, language):
    save(session, new_manual(vehicle, language=language))


def test_the_time_of_the_upload_is_filled_automatically(session, manual):
    # now() stays the same within a transaction.
    assert manual.uploaded_at == session.scalar(select(func.now()))


@pytest.mark.parametrize(
    "column", ["vehicle_id", "file_name", "language", "uploaded_at"]
)
def test_required_manual_columns(vehicle, assert_refused, column):
    # null() instead of None, because None would use the default of uploaded_at.
    assert_refused(new_manual(vehicle, **{column: null()}), column)


def test_a_manual_needs_an_existing_vehicle(vehicle, assert_refused):
    assert_refused(
        new_manual(vehicle, vehicle_id=MISSING_ID), "fk_manuals_vehicle_id_vehicles"
    )


# manual_pages


def test_a_page_number_exists_once_per_manual(session, manual, assert_refused):
    save(session, new_page(manual))
    # Otherwise SQLAlchemy warns about the duplicate before the database does.
    session.expunge_all()

    assert_refused(new_page(manual), "pk_manual_pages")


def test_two_manuals_can_have_the_same_page_number(session, manual, other_manual):
    save(session, new_page(manual))
    save(session, new_page(other_manual))


@pytest.mark.parametrize("page_number", [0, -1])
def test_page_numbers_start_at_one(manual, assert_refused, page_number):
    assert_refused(
        new_page(manual, page_number=page_number),
        "ck_manual_pages_page_number_positive",
    )


def test_a_page_can_be_empty(session, manual):
    save(session, new_page(manual, content=""))


@pytest.mark.parametrize(
    "column", ["manual_id", "page_number", "content", "search_vector"]
)
def test_required_page_columns(session, manual, column):
    # Two of the columns are the primary key, and SQLAlchemy would complain about
    # an empty one in a model object before the database sees it.
    values = page_values(manual, **{column: None})

    with pytest.raises(IntegrityError) as error:
        session.execute(insert(ManualPage).values(**values))
    assert error.value.orig.diag.column_name == column


def test_a_page_needs_an_existing_manual(manual, assert_refused):
    assert_refused(
        new_page(manual, manual_id=MISSING_ID), "fk_manual_pages_manual_id_manuals"
    )


def test_a_search_finds_other_forms_of_a_word_in_one_manual(
    session, manual, other_manual
):
    save(session, new_page(manual, page_number=1))
    save(session, new_page(manual, page_number=2, content="Replace the wiper blades."))
    save(session, new_page(other_manual, page_number=3))

    # The pages contain "check" and "tire".
    query = func.plainto_tsquery("english", "checking tires")
    found = session.scalars(
        select(ManualPage.page_number)
        .where(ManualPage.manual_id == manual.id)
        .where(ManualPage.search_vector.bool_op("@@")(query))
    )

    assert found.all() == [1]


def test_a_page_can_have_a_vector(session, manual):
    vector = [0.5, -0.25] * (EMBEDDING_DIMENSIONS // 2)
    save(session, new_page(manual, page_number=1))
    save(session, new_page(manual, page_number=2, embedding=vector))
    session.expire_all()

    found = session.scalars(select(ManualPage.embedding).order_by("page_number"))

    assert found.all() == [None, vector]


@pytest.mark.parametrize("dimensions", [767, 769])
def test_a_vector_has_768_dimensions(session, manual, dimensions):
    with pytest.raises(DataError, match="expected 768 dimensions"):
        save(session, new_page(manual, embedding=[0.5] * dimensions))


# Deletions


def test_deleting_a_manual_removes_only_its_pages(
    session, vehicle, manual, other_manual
):
    save(session, new_page(manual))
    save(session, new_page(manual, page_number=2))
    save(session, new_page(other_manual))

    session.execute(delete(Manual).where(Manual.id == manual.id))

    assert vehicle.id in ids(session, Vehicle)
    assert ids(session, Manual) == {other_manual.id}
    assert pages(session) == {(other_manual.id, 1)}


def test_a_new_manual_can_replace_a_deleted_one(session, vehicle, manual):
    session.execute(delete(Manual).where(Manual.id == manual.id))

    save(session, new_manual(vehicle))

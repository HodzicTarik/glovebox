"""Finding the right pages of a manual and answering questions, without n8n."""

from collections.abc import Callable
from math import cos, radians, sin

import pytest
from helpers import all_rows, new_vehicle, save
from sqlalchemy import delete, select, update

from app import database, n8n_tools
from app.config import settings
from app.manuals import (
    find_pages,
    keep_valid_excerpts,
    merge_searches,
    save_manual,
    search_by_meaning,
    search_by_words,
)
from app.models import EMBEDDING_DIMENSIONS, Manual, ManualPage
from app.n8n_tools import Answer, Excerpt, LimitReached, PreparedQuestion, ToolFailed

OIL = "Check the oil level once a month and before every long trip."
TIRES = "Check the tire pressure every two weeks, also the spare wheel."
RADIO = "Turn the left button to change the volume."

LIMIT = {"detail": "The limit for questions is reached. Please try again later."}
FAILED = {"detail": "We can't answer questions right now. Please try again later."}
NO_ANSWER = {"answer": None, "excerpts": []}


def new_vector(degrees: float, length: float = 1) -> list[float]:
    """Return a vector in this direction. Similar directions mean similar texts."""
    angle = radians(degrees)
    rest = [0.0] * (EMBEDDING_DIMENSIONS - 2)
    return [length * cos(angle), length * sin(angle), *rest]


def new_manual(session, vehicle, *pages: str, language="en", degrees=None) -> int:
    """Save a manual and return its id.

    The degrees belong to the vectors of the pages: {page number: degrees}.
    """
    save_manual(session, vehicle, "megane.pdf", language, list(pages))
    manual_id = session.scalar(
        select(Manual.id).where(Manual.vehicle_id == vehicle.id)
    )
    for number, angle in (degrees or {}).items():
        page = update(ManualPage).where(
            ManualPage.manual_id == manual_id, ManualPage.page_number == number
        )
        session.execute(page.values(embedding=new_vector(angle)))
    return manual_id


# The search by words


@pytest.mark.parametrize(
    ("language", "content", "term"),
    [
        ("en", "Checking the tires", "check tire"),
        ("bs", "Provjerite nivo ulja u motoru", "ulje motor"),
        ("de", "Die Reifen regelmäßig prüfen", "regelmäßige Reifens"),
    ],
)
def test_the_search_finds_other_forms_of_a_word(
    session, vehicle, language, content, term
):
    manual_id = new_manual(session, vehicle, "1 2 3", content, language=language)

    assert search_by_words(session, manual_id, language, [term]) == [2]


def test_one_term_has_to_match_with_all_its_words(session, vehicle):
    manual_id = new_manual(
        session,
        vehicle,
        "The oil of the engine",
        "The engine",
        "The pressure of a tire",
        "The brakes",
    )

    found = search_by_words(session, manual_id, "en", ["engine oil", "tire pressure"])

    assert sorted(found) == [1, 3]


def test_the_page_with_the_most_matches_comes_first(session, vehicle):
    manual_id = new_manual(session, vehicle, RADIO, OIL, f"{OIL} The oil filter. Oil.")

    assert search_by_words(session, manual_id, "en", ["oil"]) == [3, 2]


def test_the_search_by_words_returns_20_pages(session, vehicle):
    manual_id = new_manual(session, vehicle, *[OIL] * 25)

    # All pages are equally good, so the first ones win.
    assert search_by_words(session, manual_id, "en", ["oil"]) == list(range(1, 21))


@pytest.mark.parametrize(
    ("terms", "found"),
    [
        ([], []),
        ([""], []),
        # The search leaves out words such as "the".
        (["the"], []),
        (["the", "oil"], [1]),
        # Signs that mean something in a search are only text.
        (["oil & !level | <-> :*"], [1]),
        (["'; DROP TABLE manuals"], []),
        # PostgreSQL can't read these characters.
        (["o\0il", "\ud83d"], [1]),
    ],
)
def test_unusual_terms(session, vehicle, terms, found):
    manual_id = new_manual(session, vehicle, OIL, RADIO)

    assert search_by_words(session, manual_id, "en", terms) == found


# The search by meaning


def test_the_closest_page_comes_first(session, vehicle):
    degrees = {1: 90, 2: 10, 3: -30, 5: 10}
    manual_id = new_manual(session, vehicle, *"abcde", degrees=degrees)
    # Only the direction of a vector counts and not its length.
    page = update(ManualPage).where(ManualPage.page_number == 2)
    session.execute(page.values(embedding=new_vector(10, length=5)))

    # Page 4 has no vector yet.
    assert search_by_meaning(session, manual_id, new_vector(0)) == [2, 5, 3, 1]


def test_the_search_by_meaning_returns_20_pages(session, vehicle):
    degrees = {number: 60 - number for number in range(1, 26)}
    manual_id = new_manual(session, vehicle, *"a" * 25, degrees=degrees)

    found = search_by_meaning(session, manual_id, new_vector(0))

    assert found == list(range(25, 5, -1))


# Both searches together


def test_the_example_from_the_spec():
    by_words = [58, 207]
    by_meaning = [1, 2, 58]

    sums = merge_searches(by_words, by_meaning)

    assert sums[58] == 1 / 61 + 1 / 63
    assert sums[207] == 1 / 62
    assert (round(sums[58], 4), round(sums[207], 4)) == (0.0323, 0.0161)
    # Pages 2 and 207 have the same sum, so the lower number comes first.
    assert list(sums) == [58, 1, 2, 207]


def test_one_search_alone_keeps_its_order():
    assert list(merge_searches([9, 3, 5])) == [9, 3, 5]
    assert list(merge_searches([9, 3, 5], [])) == [9, 3, 5]
    assert merge_searches([], []) == {}


def test_the_best_six_pages_are_found(session, vehicle):
    texts = [f"{OIL} Page {number}." for number in range(1, 11)]
    degrees = {number: 90 - number for number in range(1, 11)}
    manual_id = new_manual(session, vehicle, *texts, degrees=degrees)
    question = PreparedQuestion(search_terms=["page 4"], embedding=new_vector(0))

    pages = find_pages(session, manual_id, "en", question)

    # Page 4 is the only one that both searches find.
    assert list(pages) == [4, 10, 9, 8, 7, 6]
    assert pages == {number: texts[number - 1] for number in pages}


def test_without_the_vector_of_the_question_only_words_count(session, vehicle):
    manual_id = new_manual(session, vehicle, OIL, TIRES, degrees={1: 90, 2: 0})
    question = PreparedQuestion(search_terms=["oil"], embedding=None)

    assert find_pages(session, manual_id, "en", question) == {1: OIL}


def test_only_the_pages_of_this_manual_are_searched(session, user, vehicle):
    other_vehicle = save(session, new_vehicle(user))
    new_manual(session, other_vehicle, OIL, OIL, OIL, degrees={1: 0, 2: 0, 3: 0})
    manual_id = new_manual(session, vehicle, RADIO, OIL, degrees={1: 90, 2: 80})
    question = PreparedQuestion(search_terms=["oil"], embedding=new_vector(0))

    assert search_by_words(session, manual_id, "en", ["oil"]) == [2]
    assert search_by_meaning(session, manual_id, new_vector(0)) == [2, 1]
    assert find_pages(session, manual_id, "en", question) == {2: OIL, 1: RADIO}


# The check of the excerpts


PAGE = """\
The driver’s door – “open”
Check the oil level   once a
month, then drive 5 km."""


@pytest.mark.parametrize(
    "excerpt",
    [
        "Check the oil level once a month",
        "Check the oil level   once a\nmonth",
        "Checktheoillevel once a month",
        " Check the oil level\u00a0once a month, ",
        "The driver's door - \"open\"",
        "The driver’s door — „open”",
        # Exactly 10 characters without spaces
        "Check the oi",
        PAGE,
    ],
)
def test_a_valid_excerpt(excerpt):
    excerpts = [Excerpt(page_number=12, excerpt=excerpt)]

    assert keep_valid_excerpts(excerpts, {7: TIRES, 12: PAGE}) == excerpts


@pytest.mark.parametrize(
    ("page_number", "excerpt"),
    [
        (12, "Check the oil level once a week"),
        (12, "check the oil level once a month"),
        (12, "Check the oil level [...] then drive 5 km"),
        (12, "Check the oil level once a month. Check the oil level once a month"),
        # On another page, and on a page that wasn't sent
        (7, "Check the oil level once a month"),
        (13, "Check the oil level once a month"),
        # Less than 10 characters without spaces
        (12, ""),
        (12, " \n "),
        (12, "month"),
        (12, "Check the    "),
        (12, "Check the o"),
    ],
)
def test_an_invalid_excerpt(page_number, excerpt):
    excerpts = [Excerpt(page_number=page_number, excerpt=excerpt)]

    assert keep_valid_excerpts(excerpts, {7: TIRES, 12: PAGE}) == []


def test_only_the_invalid_excerpts_are_left_out():
    texts = ["Check the oil level", "Check the fuel level", "then drive 5 km"]
    first, _, last = excerpts = [Excerpt(page_number=12, excerpt=t) for t in texts]

    assert keep_valid_excerpts(excerpts, {12: PAGE}) == [first, last]


# Asking


class FakeN8n:
    """Stands for the two tools and for the clock. Waiting only changes the time."""

    def __init__(self) -> None:
        self.now = 1_000.0
        self.pauses: list[float] = []
        self.calls: list[tuple] = []
        self.prepared = PreparedQuestion(search_terms=["oil level"], embedding=None)
        self.answer = Answer(
            answer="Once a month.",
            excerpts=[Excerpt(page_number=2, excerpt="Check the oil level once a")],
        )
        # What happens in the next calls, one after the other: the seconds that a call
        # needs, and an error or a function that runs meanwhile.
        self.next_calls: list[tuple[float, Exception | Callable | None]] = []
        self.during_every_call: Callable[[], object] = lambda: None

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.pauses.append(seconds)
        self.now += seconds

    def reply(self, answer, *call):
        self.calls.append(call)
        self.during_every_call()
        seconds, event = self.next_calls.pop(0) if self.next_calls else (1, None)
        self.now += seconds
        if isinstance(event, Exception):
            raise event
        if event:
            event()
        return answer

    def prepare_question(self, question: str, language: str) -> PreparedQuestion:
        return self.reply(self.prepared, "prepare", question, language)

    def answer_question(self, question: str, pages: dict[int, str]) -> Answer:
        return self.reply(self.answer, "answer", question, pages)

    @property
    def names(self) -> list[str]:
        return [name for name, *_ in self.calls]


@pytest.fixture
def n8n(monkeypatch) -> FakeN8n:
    fake = FakeN8n()
    monkeypatch.setattr(settings, "n8n_mcp_url", "http://localhost/mcp/test")
    monkeypatch.setattr(settings, "n8n_mcp_token", "not a real token")
    monkeypatch.setattr(n8n_tools, "time", fake)
    monkeypatch.setattr("app.routers.manual.prepare_question", fake.prepare_question)
    monkeypatch.setattr("app.routers.manual.answer_question", fake.answer_question)
    return fake


@pytest.fixture
def manual(session, vehicle) -> int:
    return new_manual(session, vehicle, TIRES, OIL, RADIO)


def ask(client, vehicle, question="How often do I check the oil?"):
    address = f"/api/vehicles/{vehicle.id}/manual/questions"
    return client.post(address, json={"question": question})


def test_an_answer_has_its_page_and_excerpt(user_client, vehicle, manual, n8n):
    response = ask(user_client, vehicle, "  Koliko često provjeravam ulje? ")

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Once a month.",
        "excerpts": [{"page_number": 2, "excerpt": "Check the oil level once a"}],
    }
    # No page has a vector yet, so this is the search by words alone.
    assert n8n.calls == [
        ("prepare", "Koliko često provjeravam ulje?", "en"),
        ("answer", "Koliko često provjeravam ulje?", {2: OIL}),
    ]
    assert n8n.pauses == []


def test_the_vector_of_the_question_is_used(user_client, session, vehicle, n8n):
    new_manual(session, vehicle, TIRES, OIL, RADIO, degrees={1: 50, 2: 90, 3: 10})
    n8n.prepared = PreparedQuestion(search_terms=[], embedding=new_vector(0))

    assert ask(user_client, vehicle).status_code == 200

    assert list(n8n.calls[1][2]) == [3, 1, 2]


@pytest.mark.parametrize("language", ["en", "bs", "de"])
def test_the_language_of_the_manual_is_used(
    user_client, session, vehicle, n8n, language
):
    texts = {"en": "Checking", "bs": "Provjeriti ulja", "de": "Die Prüfungen"}
    terms = {"en": "checks", "bs": "ulje", "de": "Prüfung"}
    new_manual(session, vehicle, texts[language], language=language)
    n8n.prepared = PreparedQuestion(search_terms=[terms[language]], embedding=None)

    ask(user_client, vehicle)

    assert n8n.calls[0][2] == language
    assert n8n.calls[1][2] == {1: texts[language]}


@pytest.mark.parametrize(
    ("answer", "excerpt"),
    [
        ("", None),
        ("", OIL),
        (" \n", OIL),
        ("Once a week.", None),
        ("Once a week.", "Check the oil level once a week"),
    ],
)
def test_an_answer_without_a_valid_excerpt_is_not_shown(
    user_client, vehicle, manual, n8n, answer, excerpt
):
    excerpts = [Excerpt(page_number=2, excerpt=excerpt)] if excerpt else []
    n8n.answer = Answer(answer=answer, excerpts=excerpts)

    response = ask(user_client, vehicle)

    assert response.status_code == 200
    assert response.json() == NO_ANSWER


def test_without_a_page_gemini_is_not_asked(user_client, vehicle, manual, n8n):
    n8n.prepared = PreparedQuestion(search_terms=["sunroof"], embedding=None)

    assert ask(user_client, vehicle).json() == NO_ANSWER
    assert n8n.names == ["prepare"]


def test_a_manual_that_is_deleted_meanwhile(
    user_client, session, vehicle, manual, n8n
):
    n8n.next_calls = [(1, lambda: session.execute(delete(Manual)))]

    assert ask(user_client, vehicle).json() == NO_ANSWER
    assert n8n.names == ["prepare"]


def test_a_question_is_not_saved(user_client, session, vehicle, manual, n8n):
    rows = all_rows(session)

    assert ask(user_client, vehicle).status_code == 200

    assert all_rows(session) == rows


def test_no_connection_is_open_while_n8n_works(
    user_client, vehicle, manual, n8n, monkeypatch
):
    new_session = database.SessionLocal
    sessions = []
    states = []

    def remember_session():
        sessions.append(new_session())
        return sessions[-1]

    monkeypatch.setattr(database, "SessionLocal", remember_session)
    n8n.during_every_call = lambda: states.append(
        [session.in_transaction() for session in sessions]
    )

    assert ask(user_client, vehicle).status_code == 200

    assert states == [[False], [False]]


@pytest.mark.parametrize("length", [1, 500])
def test_the_longest_and_the_shortest_question(
    user_client, vehicle, manual, n8n, length
):
    assert ask(user_client, vehicle, "a" * length).status_code == 200


@pytest.mark.parametrize("question", ["", "  ", "a" * 501, None, 5, "oil\0"])
def test_an_invalid_question(user_client, vehicle, manual, n8n, question):
    response = ask(user_client, vehicle, question)

    assert response.status_code == 422
    [error] = response.json()["detail"]
    assert error["loc"] == ["body", "question"]
    assert n8n.calls == []


def test_a_question_needs_a_manual(user_client, vehicle, n8n):
    response = ask(user_client, vehicle)

    assert response.status_code == 404
    assert response.json() == {"detail": "Manual not found"}
    assert n8n.calls == []


# When n8n or Gemini fails


@pytest.mark.parametrize("seconds", [0, 10])
@pytest.mark.parametrize("before", [0, 1], ids=["prepare", "answer"])
def test_after_a_quick_failure_the_tool_is_called_again(
    user_client, vehicle, manual, n8n, before, seconds
):
    n8n.next_calls = [(1, None)] * before + [(seconds, ToolFailed())]

    response = ask(user_client, vehicle)

    assert response.status_code == 200
    assert response.json()["answer"] == "Once a month."
    expected = ["prepare", "answer"]
    expected.insert(before, expected[before])
    assert n8n.names == expected
    # The next call has the same inputs.
    assert n8n.calls[before] == n8n.calls[before + 1]
    assert n8n.pauses == [2]


def test_both_tools_are_called_up_to_three_times(user_client, vehicle, manual, n8n):
    failure = (10, ToolFailed())
    n8n.next_calls = [failure, failure, (1, None)] * 2

    assert ask(user_client, vehicle).status_code == 200
    assert n8n.names == ["prepare"] * 3 + ["answer"] * 3
    assert n8n.pauses == [2, 2, 2, 2]


@pytest.mark.parametrize(
    ("events", "calls", "sentence"),
    [
        ([(1, ToolFailed())] * 3, 3, FAILED),
        ([(1, ToolFailed()), (10.1, ToolFailed())], 2, FAILED),
        ([(1, ToolFailed()), (1, LimitReached())], 2, LIMIT),
        ([(1, ToolFailed()), (1, ToolFailed()), (1, LimitReached())], 3, LIMIT),
        ([(10.1, ToolFailed())], 1, FAILED),
        ([(40, ToolFailed("prepare_question: TimeoutError"))], 1, FAILED),
        ([(1, LimitReached())], 1, LIMIT),
    ],
    ids=[
        "three times",
        "then slow",
        "then the limit",
        "at last the limit",
        "slow",
        "timeout",
        "limit",
    ],
)
@pytest.mark.parametrize("before", [0, 1], ids=["prepare", "answer"])
def test_the_user_gets_a_clear_message(
    user_client, vehicle, manual, n8n, before, events, calls, sentence
):
    n8n.next_calls = [(1, None)] * before + events

    response = ask(user_client, vehicle)

    assert response.status_code == 503
    assert response.json() == sentence
    assert len(n8n.calls) == before + calls


def test_the_log_does_not_contain_the_question(
    user_client, vehicle, manual, n8n, caplog
):
    n8n.next_calls = [(40, ToolFailed("prepare_question: TimeoutError"))]

    ask(user_client, vehicle, "Something personal?")

    assert "prepare_question: TimeoutError" in caplog.text
    assert "personal" not in caplog.text


@pytest.mark.parametrize("missing", ["n8n_mcp_url", "n8n_mcp_token"])
def test_without_the_variables_the_message_comes_at_once(
    user_client, vehicle, manual, monkeypatch, missing
):
    monkeypatch.setattr(settings, "n8n_mcp_url", "http://localhost/mcp/test")
    monkeypatch.setattr(settings, "n8n_mcp_token", "not a real token")
    monkeypatch.setattr(settings, missing, "")
    monkeypatch.setattr(n8n_tools, "time", clock := FakeN8n())

    response = ask(user_client, vehicle)

    assert response.status_code == 503
    assert response.json() == FAILED
    assert clock.pauses == []

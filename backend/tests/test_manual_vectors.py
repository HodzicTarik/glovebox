"""The work on the vectors in the background, without n8n and without waiting."""

from collections.abc import Callable
from threading import Event

import pytest
from helpers import all_rows, new_pdf, new_vehicle, save
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from app import manual_vectors, n8n_tools
from app.config import settings
from app.manual_vectors import VectorQueue
from app.models import EMBEDDING_DIMENSIONS, Manual, ManualPage, Vehicle
from app.n8n_tools import LimitReached, ToolFailed

# How long n8n needs for a call in these tests.
SECONDS_PER_CALL = 2


def new_vector(number: int) -> list[float]:
    """Return a vector that is different for every page."""
    return [float(number)] + [0.0] * (EMBEDDING_DIMENSIONS - 1)


class FakeN8n:
    """Stands for n8n and for the clock. Waiting only changes the time."""

    def __init__(self) -> None:
        self.now = 1_000.0
        self.seconds_per_call = SECONDS_PER_CALL
        # The start and the numbers of the pages of every call.
        self.calls: list[tuple[float, list[int]]] = []
        # What happens in the next calls: an error, a function that runs meanwhile,
        # or nothing special. After the last one, everything works.
        self.next_calls: list[Exception | Callable[[], object] | None] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds

    def embed_pages(self, texts: list[str]) -> list[list[float]]:
        numbers = [int(text.split()[1]) for text in texts]
        self.calls.append((self.now - 1_000, numbers))
        self.now += self.seconds_per_call
        event = self.next_calls.pop(0) if self.next_calls else None
        if isinstance(event, Exception):
            raise event
        if event:
            event()
        return [new_vector(number) for number in numbers]

    @property
    def starts(self) -> list[float]:
        return [start for start, _ in self.calls]

    @property
    def pages(self) -> list[list[int]]:
        return [numbers for _, numbers in self.calls]


@pytest.fixture
def n8n(monkeypatch) -> FakeN8n:
    fake = FakeN8n()
    monkeypatch.setattr(settings, "n8n_mcp_url", "http://localhost/mcp/test")
    monkeypatch.setattr(settings, "n8n_mcp_token", "not a real token")
    monkeypatch.setattr(n8n_tools, "embed_pages", fake.embed_pages)
    monkeypatch.setattr(manual_vectors, "time", fake)
    return fake


@pytest.fixture
def queue(monkeypatch) -> VectorQueue:
    """An empty queue. It works only when a test calls work()."""

    class NoThread:
        def __init__(self, **_) -> None:
            pass

        def start(self) -> None:
            pass

    queue = VectorQueue()
    monkeypatch.setattr(manual_vectors, "Thread", NoThread)
    monkeypatch.setattr("app.routers.manual.vector_queue", queue)
    return queue


def address(vehicle: Vehicle) -> str:
    return f"/api/vehicles/{vehicle.id}/manual"


def upload(client, vehicle, first: int, last: int, empty: tuple[int, ...] = ()) -> dict:
    """Upload a manual. Its pages have the numbers from first to last in their text."""
    texts = [
        "" if number in empty else f"Page {number} is about the car. " * 5
        for number in range(first, last + 1)
    ]
    response = client.put(
        address(vehicle),
        files={"file": ("megane.pdf", new_pdf(*texts), "application/pdf")},
        data={"language": "en"},
    )
    assert response.status_code == 200
    return response.json()


def get_state(client, vehicle) -> tuple[int, bool]:
    """Return how many pages are ready, and if the work is running."""
    manual = client.get(address(vehicle)).json()
    return manual["ready_page_count"], manual["is_preparing"]


def prepare(client, vehicle) -> tuple[int, bool]:
    response = client.post(f"{address(vehicle)}/prepare")
    assert response.status_code == 200
    manual = response.json()
    return manual["ready_page_count"], manual["is_preparing"]


def get_vectors(session, vehicle) -> dict[int, int | None]:
    """Return the number in the vector of every page, or None without a vector."""
    rows = session.execute(
        select(ManualPage.page_number, ManualPage.embedding)
        .join(Manual, Manual.id == ManualPage.manual_id)
        .where(Manual.vehicle_id == vehicle.id)
        .order_by(ManualPage.page_number)
    )
    return {
        number: None if vector is None else int(vector[0]) for number, vector in rows
    }


def numbers(first: int, last: int) -> list[int]:
    return list(range(first, last + 1))


# Without errors


def test_an_upload_starts_the_work(user_client, session, vehicle, n8n, queue):
    manual = upload(user_client, vehicle, 1, 3)

    assert (manual["ready_page_count"], manual["is_preparing"]) == (0, True)
    assert get_state(user_client, vehicle) == (0, True)
    assert n8n.calls == []

    queue.work()

    assert get_state(user_client, vehicle) == (3, False)
    assert get_vectors(session, vehicle) == {1: 1, 2: 2, 3: 3}


def test_25_pages_every_20_seconds(user_client, session, vehicle, n8n, queue):
    upload(user_client, vehicle, 1, 60, empty=(2, 30))

    queue.work()

    first = [1, *numbers(3, 26)]
    second = [*numbers(27, 29), *numbers(31, 52)]
    assert n8n.calls == [(0, first), (20, second), (40, numbers(53, 60))]
    assert get_state(user_client, vehicle) == (60, False)
    vectors = get_vectors(session, vehicle)
    assert vectors == {n: None if n in (2, 30) else n for n in numbers(1, 60)}
    # The work ends with the last call and doesn't wait for another one.
    assert n8n.now == 1_000 + 40 + SECONDS_PER_CALL


def test_exactly_25_pages_need_one_call(user_client, vehicle, n8n, queue):
    upload(user_client, vehicle, 1, 25)

    queue.work()

    assert n8n.calls == [(0, numbers(1, 25))]
    assert n8n.now == 1_000 + SECONDS_PER_CALL


def test_a_slow_call_needs_no_extra_pause(user_client, vehicle, n8n, queue):
    n8n.seconds_per_call = 35
    upload(user_client, vehicle, 1, 60)

    queue.work()

    assert n8n.starts == [0, 35, 70]


def test_the_vectors_are_saved_after_each_call(user_client, vehicle, n8n, queue):
    states = []
    n8n.next_calls = [lambda: states.append(get_state(user_client, vehicle))] * 3
    upload(user_client, vehicle, 1, 60)

    queue.work()

    assert states == [(0, True), (25, True), (50, True)]


# A reached limit and other failures


def test_after_a_reached_limit_the_app_waits_a_minute(
    user_client, vehicle, n8n, queue
):
    n8n.next_calls = [None, LimitReached()]
    upload(user_client, vehicle, 1, 60)

    queue.work()

    # The minute starts with the answer.
    again = 20 + SECONDS_PER_CALL + 60
    assert n8n.calls == [
        (0, numbers(1, 25)),
        (20, numbers(26, 50)),
        (again, numbers(26, 50)),
        (again + 20, numbers(51, 60)),
    ]
    assert get_state(user_client, vehicle) == (60, False)


def test_after_another_error_the_app_waits_a_minute(user_client, vehicle, n8n, queue):
    n8n.next_calls = [None, ToolFailed(), ToolFailed()]
    upload(user_client, vehicle, 1, 60)

    queue.work()

    wait = SECONDS_PER_CALL + 60
    assert n8n.calls == [
        (0, numbers(1, 25)),
        (20, numbers(26, 50)),
        (20 + wait, numbers(26, 50)),
        (20 + 2 * wait, numbers(26, 50)),
        (20 + 2 * wait + 20, numbers(51, 60)),
    ]
    assert get_state(user_client, vehicle) == (60, False)


@pytest.mark.parametrize(
    ("error", "tries"),
    [
        (LimitReached(), 5),
        (ToolFailed("embed_pages: TimeoutError"), 3),
        # Something that nobody expects, or a database that doesn't answer.
        (ValueError(), 3),
        (OperationalError("SELECT 1", {}, Exception()), 3),
    ],
    ids=["limit", "failed", "unexpected", "database"],
)
def test_after_several_errors_in_a_row_the_work_stops(
    user_client, vehicle, n8n, queue, error, tries
):
    n8n.next_calls = [None] + [error] * tries
    upload(user_client, vehicle, 1, 60)

    queue.work()

    assert n8n.pages == [numbers(1, 25)] + [numbers(26, 50)] * tries
    assert get_state(user_client, vehicle) == (25, False)

    # "Continue preparing" goes on with the pages that are missing.
    n8n.calls.clear()
    assert prepare(user_client, vehicle) == (25, True)
    assert get_state(user_client, vehicle) == (25, True)
    queue.work()

    assert n8n.pages == [numbers(26, 50), numbers(51, 60)]
    assert get_state(user_client, vehicle) == (60, False)


def test_continuing_does_not_shorten_the_minute(user_client, vehicle, n8n, queue):
    n8n.next_calls = [ToolFailed()] * 3
    upload(user_client, vehicle, 1, 3)
    queue.work()
    last_answer = n8n.now

    prepare(user_client, vehicle)
    queue.work()

    assert n8n.starts[-1] == last_answer - 1_000 + 60


@pytest.mark.parametrize(
    ("error", "allowed"), [(LimitReached(), 4), (ToolFailed(), 2)]
)
def test_a_call_that_works_starts_the_count_again(
    user_client, vehicle, n8n, queue, error, allowed
):
    n8n.next_calls = [*[error] * allowed, None] * 3
    upload(user_client, vehicle, 1, 60)

    queue.work()

    assert len(n8n.calls) == 3 * (allowed + 1)
    assert get_state(user_client, vehicle) == (60, False)


def test_both_kinds_of_errors_are_counted_separately(user_client, vehicle, n8n, queue):
    n8n.next_calls = [
        *[LimitReached(), ToolFailed()] * 2,
        *[LimitReached()] * 2,
        ToolFailed(),
    ]
    upload(user_client, vehicle, 1, 3)

    queue.work()

    assert len(n8n.calls) == 7
    assert get_state(user_client, vehicle) == (0, False)


def test_a_failed_save_is_tried_again(user_client, vehicle, n8n, queue, monkeypatch):
    save_vectors = manual_vectors.save_vectors

    def fail_once(*_):
        monkeypatch.setattr(manual_vectors, "save_vectors", save_vectors)
        raise OperationalError("UPDATE", {}, Exception())

    monkeypatch.setattr(manual_vectors, "save_vectors", fail_once)
    upload(user_client, vehicle, 1, 3)

    queue.work()

    assert n8n.pages == [numbers(1, 3)] * 2
    assert get_state(user_client, vehicle) == (3, False)


def test_the_log_names_only_the_kind_of_an_unexpected_error(
    user_client, vehicle, n8n, queue, caplog
):
    n8n.next_calls = [ValueError("a text from the manual")] * 3
    upload(user_client, vehicle, 1, 3)

    queue.work()

    assert "ValueError" in caplog.text
    assert "a text from the manual" not in caplog.text


# Several manuals


def test_a_second_manual_waits_for_the_first_one(
    user_client, session, user, vehicle, n8n, queue
):
    other_vehicle = save(session, new_vehicle(user))
    states = []
    n8n.next_calls = [lambda: states.append(get_state(user_client, other_vehicle))] * 3
    upload(user_client, vehicle, 1, 30)
    upload(user_client, other_vehicle, 101, 103)

    queue.work()

    assert n8n.calls == [
        (0, numbers(1, 25)),
        (20, numbers(26, 30)),
        (40, numbers(101, 103)),
    ]
    assert states == [(0, True)] * 3
    assert get_state(user_client, vehicle) == (30, False)
    assert get_state(user_client, other_vehicle) == (3, False)
    assert get_vectors(session, other_vehicle) == {1: 101, 2: 102, 3: 103}


def test_the_next_manual_gets_its_turn_after_a_stop(
    user_client, session, user, vehicle, n8n, queue
):
    other_vehicle = save(session, new_vehicle(user))
    n8n.next_calls = [ToolFailed()] * 3
    upload(user_client, vehicle, 1, 3)
    upload(user_client, other_vehicle, 101, 103)

    queue.work()

    assert n8n.pages == [numbers(1, 3)] * 3 + [numbers(101, 103)]
    # The minute after an error also counts for the next manual.
    assert n8n.starts[3] - n8n.starts[2] == SECONDS_PER_CALL + 60
    assert get_state(user_client, vehicle) == (0, False)
    assert get_state(user_client, other_vehicle) == (3, False)


# A manual that changes during the work


def test_a_manual_that_is_replaced_during_a_call(
    user_client, session, vehicle, n8n, queue
):
    n8n.next_calls = [None, lambda: upload(user_client, vehicle, 101, 130)]
    upload(user_client, vehicle, 1, 60)

    queue.work()

    # Nothing is asked for the old manual anymore.
    assert n8n.calls == [
        (0, numbers(1, 25)),
        (20, numbers(26, 50)),
        (40, numbers(101, 125)),
        (60, numbers(126, 130)),
    ]
    assert get_state(user_client, vehicle) == (30, False)
    vectors = get_vectors(session, vehicle)
    assert vectors == {number: number + 100 for number in numbers(1, 30)}


@pytest.mark.parametrize("what", ["manual", "vehicle"])
def test_a_manual_that_is_deleted_during_a_call(
    user_client, session, vehicle, n8n, queue, what
):
    path = address(vehicle) if what == "manual" else f"/api/vehicles/{vehicle.id}"
    n8n.next_calls = [lambda: user_client.delete(path)]
    upload(user_client, vehicle, 1, 60)

    queue.work()

    assert len(n8n.calls) == 1
    assert session.scalars(select(ManualPage.manual_id)).all() == []
    assert queue.get_manual_ids() == set()


def test_a_manual_that_is_deleted_while_it_waits(
    user_client, session, user, vehicle, n8n, queue
):
    other_vehicle = save(session, new_vehicle(user))
    upload(user_client, vehicle, 1, 3)
    upload(user_client, other_vehicle, 101, 103)
    assert user_client.delete(address(vehicle)).status_code == 204

    queue.work()

    # The deleted manual costs no call and no time.
    assert n8n.calls == [(0, numbers(101, 103))]


# "Continue preparing"


def test_prepare_needs_a_manual(user_client, vehicle, n8n, queue):
    response = user_client.post(f"{address(vehicle)}/prepare")

    assert response.status_code == 404
    assert response.json() == {"detail": "Manual not found"}


def test_prepare_changes_nothing_if_all_pages_are_ready(
    user_client, session, vehicle, n8n, queue
):
    upload(user_client, vehicle, 1, 3, empty=(2,))
    queue.work()
    rows = all_rows(session)

    assert prepare(user_client, vehicle) == (3, False)
    assert queue.get_manual_ids() == set()
    assert all_rows(session) == rows


def test_prepare_does_not_add_a_manual_twice(user_client, vehicle, n8n, queue):
    n8n.next_calls = [lambda: prepare(user_client, vehicle)]
    upload(user_client, vehicle, 1, 3)
    assert prepare(user_client, vehicle) == (0, True)

    queue.work()

    assert len(n8n.calls) == 1


# The thread


@pytest.mark.parametrize("missing", ["n8n_mcp_url", "n8n_mcp_token"])
def test_without_the_variables_no_work_starts(
    user_client, vehicle, n8n, queue, monkeypatch, missing
):
    monkeypatch.setattr(settings, missing, "")

    assert upload(user_client, vehicle, 1, 3)["is_preparing"] is False
    assert queue.get_manual_ids() == set()


@pytest.mark.parametrize("missing", ["n8n_mcp_url", "n8n_mcp_token"])
def test_prepare_without_the_variables(
    user_client, session, vehicle, n8n, queue, monkeypatch, missing
):
    upload(user_client, vehicle, 1, 3)
    queue.manual_ids.clear()
    monkeypatch.setattr(settings, missing, "")
    rows = all_rows(session)

    response = user_client.post(f"{address(vehicle)}/prepare")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "We can't prepare the manual right now. Please try again later."
    }
    assert queue.get_manual_ids() == set()
    assert all_rows(session) == rows


def test_a_ready_manual_needs_no_variables(
    user_client, vehicle, n8n, queue, monkeypatch
):
    upload(user_client, vehicle, 1, 3)
    queue.work()
    monkeypatch.setattr(settings, "n8n_mcp_url", "")

    assert prepare(user_client, vehicle) == (3, False)


def test_one_thread_works_on_all_manuals(n8n, monkeypatch):
    queue = VectorQueue()
    done = []
    threads = []
    may_go_on = Event()

    class Thread(manual_vectors.Thread):
        def start(self) -> None:
            threads.append(self)
            super().start()

    def work_on(manual_id: int) -> None:
        assert may_go_on.wait(timeout=5)
        done.append(manual_id)

    monkeypatch.setattr(manual_vectors, "Thread", Thread)
    monkeypatch.setattr(queue, "prepare", work_on)

    assert all(queue.add(manual_id) for manual_id in (1, 2, 1, 3))
    assert queue.get_manual_ids() == {1, 2, 3}
    may_go_on.set()
    threads[0].join(timeout=5)

    assert done == [1, 2, 3]
    assert queue.get_manual_ids() == set()

    # After the queue was empty, a new thread starts.
    queue.add(4)
    threads[1].join(timeout=5)

    assert done == [1, 2, 3, 4]
    # The server doesn't wait for these when it stops.
    assert [thread.daemon for thread in threads] == [True, True]

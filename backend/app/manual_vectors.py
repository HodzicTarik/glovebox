"""Getting the vectors of the pages from n8n, in the background.

Gemini's limit is for all users together. So there is one queue for all manuals, and
only one thread that works on it.
"""

import logging
import time
from threading import Lock, Thread

from sqlalchemy import select, update

from app import database, n8n_tools
from app.manuals import PAGE_IS_READY
from app.models import Manual, ManualPage

PAGES_PER_CALL = 25
# From the start of one call to the start of the next one.
SECONDS_BETWEEN_CALLS = 20
SECONDS_AFTER_AN_ERROR = 60
# Both are counted in a row. After so many reached limits, it is probably the limit of
# the day.
MAX_REACHED_LIMITS = 5
MAX_FAILURES = 3

logger = logging.getLogger(__name__)


def get_next_pages(manual_id: int) -> dict[int, str]:
    """Return the text of the first pages that still need a vector."""
    pages = (
        select(ManualPage.page_number, ManualPage.content)
        .where(ManualPage.manual_id == manual_id, ~PAGE_IS_READY)
        .order_by(ManualPage.page_number)
        .limit(PAGES_PER_CALL)
    )
    with database.SessionLocal() as session:
        return {page.page_number: page.content for page in session.execute(pages)}


def save_vectors(manual_id: int, vectors: dict[int, list[float]]) -> None:
    """Save the vectors, unless the manual was replaced or deleted meanwhile."""
    with database.SessionLocal.begin() as session:
        # A request that deletes the manual has to wait until the vectors are saved.
        manual = select(Manual.id).where(Manual.id == manual_id).with_for_update()
        if session.scalar(manual) is None:
            return
        session.execute(
            update(ManualPage),
            [
                {"manual_id": manual_id, "page_number": number, "embedding": vector}
                for number, vector in vectors.items()
            ],
        )


class VectorQueue:
    """The manuals that wait for their vectors.

    It exists only in memory. After a restart, "prepare" adds a manual again.
    """

    def __init__(self) -> None:
        self.lock = Lock()
        # The first one is the one that is being worked on.
        self.manual_ids: list[int] = []
        # Stays the same from one manual to the next one.
        self.next_call_at = 0.0

    def add(self, manual_id: int) -> bool:
        """Return if the app works on the manual or will do it."""
        if not n8n_tools.is_set_up():
            return False
        with self.lock:
            if manual_id not in self.manual_ids:
                self.manual_ids.append(manual_id)
                if len(self.manual_ids) == 1:
                    # The server doesn't wait for a daemon thread when it stops.
                    Thread(target=self.work, name="vectors", daemon=True).start()
        return True

    def get_manual_ids(self) -> set[int]:
        with self.lock:
            return set(self.manual_ids)

    def work(self) -> None:
        """Work on one manual after the other until the queue is empty."""
        while True:
            self.prepare(self.manual_ids[0])
            with self.lock:
                self.manual_ids.pop(0)
                if not self.manual_ids:
                    return

    def prepare(self, manual_id: int) -> None:
        """Get the missing vectors of one manual, until all are there or it fails."""
        reached_limits = failures = 0
        while reached_limits < MAX_REACHED_LIMITS and failures < MAX_FAILURES:
            time.sleep(max(0, self.next_call_at - time.monotonic()))
            try:
                pages = get_next_pages(manual_id)
                if not pages:
                    return
                self.next_call_at = time.monotonic() + SECONDS_BETWEEN_CALLS
                vectors = n8n_tools.embed_pages(list(pages.values()))
                save_vectors(manual_id, dict(zip(pages, vectors, strict=True)))
                # Without this check, the owner would wait for the next call to see
                # that everything is ready.
                if not get_next_pages(manual_id):
                    return
                reached_limits = failures = 0
            except n8n_tools.LimitReached:
                reached_limits += 1
                reason = "Gemini's limit is reached"
                self.next_call_at = time.monotonic() + SECONDS_AFTER_AN_ERROR
            except Exception as error:
                # Also an error of the database, so the thread always goes on. Only
                # the text of ToolFailed is safe for the log.
                failures += 1
                is_safe = isinstance(error, n8n_tools.ToolFailed)
                reason = str(error) if is_safe else type(error).__name__
                logger.warning("No vectors for manual %s: %s", manual_id, reason)
                self.next_call_at = time.monotonic() + SECONDS_AFTER_AN_ERROR
        logger.warning("Stopped preparing manual %s: %s", manual_id, reason)


vector_queue = VectorQueue()

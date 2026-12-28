"""The three tools of the workflow "Manual questions" in n8n, which calls Gemini.

They are described in specs/2026-12-28-rag/requirements.md. Every function here waits
until n8n has answered.
"""

import asyncio
import json
import logging
import time
from collections.abc import Callable
from typing import Annotated

from mcp import Client
from mcp.client.oauth import BearerAuth
from pydantic import BaseModel, Field, FiniteFloat

from app.config import settings
from app.models import EMBEDDING_DIMENSIONS

MAX_SECONDS_FOR_PAGES = 90
MAX_SECONDS_FOR_A_QUESTION = 40

# A question calls a tool again if it fails within this time. Someone is waiting for the
# answer, so a slow failure gets no other call.
MAX_CALLS = 3
QUICK_FAILURE_SECONDS = 10
SECONDS_BEFORE_NEXT_CALL = 2

# How the prompts in n8n call the languages of MANUAL_LANGUAGES.
LANGUAGE_NAMES = {
    "en": "English",
    "bs": "Bosnian, Croatian or Serbian",
    "de": "German",
}

# n8n starts every connection with a message that the client doesn't know. The client
# ignores it, but writes a warning to the log each time.
logging.getLogger("mcp.client.streamable_http").setLevel(logging.ERROR)

Vector = Annotated[
    list[FiniteFloat],
    Field(min_length=EMBEDDING_DIMENSIONS, max_length=EMBEDDING_DIMENSIONS),
]


class LimitReached(Exception):
    """Gemini's limit is reached."""


class ToolFailed(Exception):
    """A tool gave no answer, or one that can't be read.

    The text is only for the log. It names the kind of the error and never contains
    an address, a token or a text from a manual.
    """


class EmbeddedPages(BaseModel):
    embeddings: list[Vector]


class PreparedQuestion(BaseModel):
    search_terms: list[str]
    # None if Gemini returned the search terms, but not the vector.
    embedding: Vector | None


class Excerpt(BaseModel):
    page_number: int
    excerpt: str


class Answer(BaseModel):
    """Both fields are empty if the pages don't answer the question."""

    answer: str
    excerpts: list[Excerpt]


def is_set_up() -> bool:
    return bool(settings.n8n_mcp_url and settings.n8n_mcp_token)


def connect() -> Client:
    # n8n only knows the older way to start a connection. Without "legacy", the client
    # tries the newer one first, and n8n writes an error to its log.
    return Client(
        settings.n8n_mcp_url, auth=BearerAuth(settings.n8n_mcp_token), mode="legacy"
    )


def call_tool[Form: BaseModel](
    name: str, form: type[Form], max_seconds: float, **inputs
) -> Form:
    """Call a tool and return its answer, or raise LimitReached or ToolFailed."""
    if not is_set_up():
        raise ToolFailed(f"{name}: N8N_MCP_URL or N8N_MCP_TOKEN is empty")

    async def connect_and_call() -> str:
        async with asyncio.timeout(max_seconds), connect() as client:
            result = await client.call_tool(name, inputs)
        return result.content[0].text

    try:
        # n8n puts the answer in a list. It doesn't mark an error as one, so an error
        # is a text like any other, and not always JSON.
        [answer] = json.loads(asyncio.run(connect_and_call()))
        if answer.get("error") == "limit":
            raise LimitReached
        if "error" in answer:
            raise ToolFailed(f"{name}: Gemini failed")
        return form.model_validate(answer)
    except (LimitReached, ToolFailed):
        raise
    except Exception as error:
        while isinstance(error, ExceptionGroup):
            error = error.exceptions[0]
        raise ToolFailed(f"{name}: {type(error).__name__}") from None


def embed_pages(texts: list[str]) -> list[list[float]]:
    """Return one vector for each text, in the same order."""
    answer = call_tool("embed_pages", EmbeddedPages, MAX_SECONDS_FOR_PAGES, texts=texts)
    if len(answer.embeddings) != len(texts):
        raise ToolFailed("embed_pages: wrong number of vectors")
    return answer.embeddings


def prepare_question(question: str, language: str) -> PreparedQuestion:
    """Return search terms in the language of the manual, and the question's vector."""
    return call_tool(
        "prepare_question",
        PreparedQuestion,
        MAX_SECONDS_FOR_A_QUESTION,
        question=question,
        language=LANGUAGE_NAMES[language],
    )


def answer_question(question: str, pages: dict[int, str]) -> Answer:
    """Answer from the text of these pages. The keys are the page numbers."""
    return call_tool(
        "answer_question",
        Answer,
        MAX_SECONDS_FOR_A_QUESTION,
        question=question,
        pages=[
            {"page_number": number, "content": content}
            for number, content in pages.items()
        ],
    )


def try_up_to_three_times[Result](tool: Callable[..., Result], *inputs) -> Result:
    """Call a tool for a question, and again as long as it fails quickly."""
    for _ in range(MAX_CALLS - 1):
        start = time.monotonic()
        try:
            return tool(*inputs)
        except ToolFailed:
            # Without the variables, another call can't work either.
            if time.monotonic() - start > QUICK_FAILURE_SECONDS or not is_set_up():
                raise
        time.sleep(SECONDS_BEFORE_NEXT_CALL)
    return tool(*inputs)

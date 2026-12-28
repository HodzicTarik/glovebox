"""Calling the tools of n8n. The other side is a small MCP server inside the test."""

import asyncio
import json
import socket
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest
from mcp import Client
from mcp.server import MCPServer

from app import n8n_tools
from app.config import settings
from app.models import EMBEDDING_DIMENSIONS, MANUAL_LANGUAGES
from app.n8n_tools import LimitReached, ToolFailed

TOKEN = "only-for-tests-not-a-real-token"
VECTOR = [0.5] * EMBEDDING_DIMENSIONS
ANSWER = {
    "answer": "Once a month.",
    "excerpts": [{"page_number": 12, "excerpt": "Check the oil level once a month."}],
}

# One call for each tool.
CALLS = {
    "embed_pages": lambda: n8n_tools.embed_pages(["Oil", "Tires"]),
    "prepare_question": lambda: n8n_tools.prepare_question("Which oil?", "en"),
    "answer_question": lambda: n8n_tools.answer_question("How often?", {12: "Oil"}),
}
each_tool = pytest.mark.parametrize("call", CALLS.values(), ids=CALLS)


class FakeN8n:
    """Gives every tool the same answer and remembers what it was called with."""

    def __init__(self) -> None:
        self.answer = ""
        self.seconds = 0.0
        self.calls: list[tuple[str, dict]] = []
        self.server = MCPServer("fake")

        # The names and the inputs are the ones of the workflow.
        @self.server.tool()
        async def embed_pages(texts: list) -> str:
            return await self.reply("embed_pages", texts=texts)

        @self.server.tool()
        async def prepare_question(question: str, language: str) -> str:
            return await self.reply(
                "prepare_question", question=question, language=language
            )

        @self.server.tool()
        async def answer_question(question: str, pages: list) -> str:
            return await self.reply("answer_question", question=question, pages=pages)

    async def reply(self, name: str, **inputs) -> str:
        self.calls.append((name, inputs))
        await asyncio.sleep(self.seconds)
        return self.answer


@pytest.fixture
def variables(monkeypatch) -> None:
    monkeypatch.setattr(settings, "n8n_mcp_url", "http://localhost/mcp/test")
    monkeypatch.setattr(settings, "n8n_mcp_token", TOKEN)


@pytest.fixture
def n8n(variables, monkeypatch) -> FakeN8n:
    fake = FakeN8n()
    monkeypatch.setattr(
        n8n_tools, "connect", lambda: Client(fake.server, mode="legacy")
    )
    return fake


# Answers that can be read


def test_embed_pages(n8n):
    vectors = [VECTOR, [0.25] * EMBEDDING_DIMENSIONS]
    n8n.answer = json.dumps([{"embeddings": vectors}])

    assert n8n_tools.embed_pages(["Oil", "Tires"]) == vectors
    assert n8n.calls == [("embed_pages", {"texts": ["Oil", "Tires"]})]


@pytest.mark.parametrize("embedding", [VECTOR, None])
def test_prepare_question(n8n, embedding):
    n8n.answer = json.dumps([{"search_terms": ["engine oil"], "embedding": embedding}])

    prepared = n8n_tools.prepare_question("Koje ulje?", "en")

    assert prepared.search_terms == ["engine oil"]
    assert prepared.embedding == embedding
    inputs = {"question": "Koje ulje?", "language": "English"}
    assert n8n.calls == [("prepare_question", inputs)]


def test_every_language_of_a_manual_has_a_name():
    assert n8n_tools.LANGUAGE_NAMES == {
        "en": "English",
        "bs": "Bosnian, Croatian or Serbian",
        "de": "German",
    }
    assert n8n_tools.LANGUAGE_NAMES.keys() == MANUAL_LANGUAGES.keys()


def test_answer_question(n8n):
    n8n.answer = json.dumps([ANSWER])

    answer = n8n_tools.answer_question("How often?", {12: "Check the oil.", 7: "Tires"})

    assert answer.model_dump() == ANSWER
    # The best page stays the first one.
    pages = [
        {"page_number": 12, "content": "Check the oil."},
        {"page_number": 7, "content": "Tires"},
    ]
    inputs = {"question": "How often?", "pages": pages}
    assert n8n.calls == [("answer_question", inputs)]


def test_a_question_without_an_answer(n8n):
    n8n.answer = json.dumps([{"answer": "", "excerpts": []}])

    answer = n8n_tools.answer_question("How often?", {12: "Tires"})

    assert (answer.answer, answer.excerpts) == ("", [])


# Errors


@each_tool
def test_a_reached_limit_is_not_like_other_errors(n8n, call):
    n8n.answer = '[{"error": "limit"}]'
    with pytest.raises(LimitReached):
        call()

    n8n.answer = '[{"error": "failed"}]'
    with pytest.raises(ToolFailed, match="Gemini failed"):
        call()


@each_tool
@pytest.mark.parametrize(
    "answer",
    [
        "",
        "There was an error: the workflow is not active",
        "[]",
        "[{}]",
        "[{}, {}]",
        "{}",
        "null",
        "[null]",
        '["limit"]',
        '[{"error": "another"}]',
    ],
)
def test_an_answer_that_cannot_be_read_is_a_failure(n8n, call, answer):
    n8n.answer = answer

    with pytest.raises(ToolFailed):
        call()


@pytest.mark.parametrize(
    "embeddings",
    [
        None,
        [],
        [VECTOR],
        [VECTOR] * 3,
        [VECTOR, VECTOR[1:]],
        [VECTOR, [*VECTOR, 0.5]],
        [VECTOR, None],
        [VECTOR, ["oil", *VECTOR[1:]]],
        # PostgreSQL can't save these.
        [VECTOR, [float("nan"), *VECTOR[1:]]],
        [VECTOR, [float("inf"), *VECTOR[1:]]],
    ],
)
def test_two_texts_need_two_whole_vectors(n8n, embeddings):
    n8n.answer = json.dumps([{"embeddings": embeddings}])

    with pytest.raises(ToolFailed):
        n8n_tools.embed_pages(["Oil", "Tires"])


@pytest.mark.parametrize(
    "answer",
    [
        {"search_terms": ["oil"]},
        {"search_terms": None, "embedding": VECTOR},
        {"search_terms": "oil", "embedding": VECTOR},
        {"search_terms": ["oil"], "embedding": VECTOR[1:]},
        {"embedding": VECTOR},
    ],
)
def test_a_prepared_question_needs_both_fields(n8n, answer):
    n8n.answer = json.dumps([answer])

    with pytest.raises(ToolFailed):
        n8n_tools.prepare_question("Which oil?", "en")


@pytest.mark.parametrize(
    "changes",
    [
        {"answer": None},
        {"excerpts": None},
        {"excerpts": ["Check the oil level"]},
        {"excerpts": [{"excerpt": "Check the oil level"}]},
        {"excerpts": [{"page_number": "twelve", "excerpt": "Check the oil level"}]},
        {"excerpts": [{"page_number": 12, "excerpt": None}]},
    ],
)
def test_an_answer_needs_a_page_and_a_text_for_each_excerpt(n8n, changes):
    n8n.answer = json.dumps([ANSWER | changes])

    with pytest.raises(ToolFailed):
        n8n_tools.answer_question("How often?", {12: "Check the oil."})


def test_the_error_does_not_repeat_the_answer(n8n):
    n8n.answer = json.dumps([ANSWER | {"excerpts": [{"excerpt": "a text"}]}])

    with pytest.raises(ToolFailed) as error:
        n8n_tools.answer_question("How often?", {12: "Check the oil."})

    assert str(error.value) == "answer_question: ValidationError"
    # Otherwise the log would show the first error with the whole answer.
    assert error.value.__suppress_context__


def test_the_time_for_each_tool():
    assert n8n_tools.MAX_SECONDS_FOR_PAGES == 90
    assert n8n_tools.MAX_SECONDS_FOR_A_QUESTION == 40


@pytest.mark.parametrize(
    ("name", "constant"),
    [
        ("embed_pages", "MAX_SECONDS_FOR_PAGES"),
        ("prepare_question", "MAX_SECONDS_FOR_A_QUESTION"),
        ("answer_question", "MAX_SECONDS_FOR_A_QUESTION"),
    ],
)
def test_a_slow_answer_is_a_failure(n8n, monkeypatch, name, constant):
    monkeypatch.setattr(n8n_tools, constant, 0.05)
    n8n.seconds = 30
    start = time.monotonic()

    with pytest.raises(ToolFailed, match=f"{name}: TimeoutError"):
        CALLS[name]()
    assert time.monotonic() - start < 2


# The connection


@pytest.fixture
def refusing_server(variables, monkeypatch) -> Iterator[list[str]]:
    """A server that refuses every token like n8n. Returns the tokens it got."""
    tokens = []

    class Refuse(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            tokens.append(self.headers["Authorization"])
            self.send_error(403)

        def log_message(self, *_) -> None:
            pass

    with HTTPServer(("127.0.0.1", 0), Refuse) as server:
        address = f"http://127.0.0.1:{server.server_port}/mcp/test"
        monkeypatch.setattr(settings, "n8n_mcp_url", address)
        Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        yield tokens
        server.shutdown()


@each_tool
def test_the_token_is_sent_and_can_be_refused(refusing_server, call):
    with pytest.raises(ToolFailed) as error:
        call()

    assert refusing_server == [f"Bearer {TOKEN}"]
    assert TOKEN not in str(error.value)
    assert "127.0.0.1" not in str(error.value)


@each_tool
def test_without_n8n_every_tool_fails(variables, monkeypatch, call):
    # Nobody listens on a port that was just free.
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    monkeypatch.setattr(settings, "n8n_mcp_url", f"http://127.0.0.1:{port}/mcp/test")

    with pytest.raises(ToolFailed, match="ConnectError"):
        call()


@each_tool
@pytest.mark.parametrize("missing", ["n8n_mcp_url", "n8n_mcp_token"])
def test_without_the_variables_nothing_is_called(n8n, monkeypatch, call, missing):
    monkeypatch.setattr(settings, missing, "")

    assert not n8n_tools.is_set_up()
    with pytest.raises(ToolFailed, match="is empty"):
        call()
    assert n8n.calls == []


def test_tests_cannot_reach_n8n():
    assert (settings.n8n_mcp_url, settings.n8n_mcp_token) == ("", "")

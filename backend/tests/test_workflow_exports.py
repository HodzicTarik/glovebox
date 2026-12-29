"""The exported n8n workflows, which are public together with this repo.

They must not contain a real email address, a key or test data. What else belongs in
them is in specs/2026-12-25-automation/requirements.md, for the questions about the
manual in specs/2026-12-28-rag/requirements.md, and for waking up the API in
specs/2026-12-29-deployment/requirements.md.
"""

import json
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

FOLDER = Path(__file__).parents[2] / "n8n"
# Hidden files such as .DS_Store are never committed.
FILES = sorted(path for path in FOLDER.glob("*") if not path.name.startswith("."))


@pytest.fixture(params=FILES, ids=lambda path: path.name)
def workflow(request) -> dict:
    """Every exported workflow, one after the other."""
    return json.loads(request.param.read_text())


def find_keys(value) -> Iterator[str]:
    """Return the name of every field, also of the nested ones."""
    if isinstance(value, dict):
        yield from value
        value = list(value.values())
    if isinstance(value, list):
        for each in value:
            yield from find_keys(each)


def find_texts(value) -> Iterator[str]:
    """Return every text, also the nested ones and the names of the fields."""
    if isinstance(value, dict):
        yield from value
        value = list(value.values())
    if isinstance(value, list):
        for each in value:
            yield from find_texts(each)
    elif isinstance(value, str):
        yield value


def test_the_folder_has_workflows():
    # Without a file, all other tests would be skipped.
    assert FILES


def test_only_the_five_allowed_fields_are_exported(workflow):
    # A full export also has the test data, in the field pinData.
    assert workflow.keys() == {"id", "name", "nodes", "connections", "settings"}


def test_the_only_email_address_is_the_example(workflow):
    addresses = {
        address
        for text in find_texts(workflow)
        for address in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text)
    }

    assert addresses <= {"you@example.com"}


def test_the_key_is_not_in_the_file(workflow):
    for node in workflow["nodes"]:
        for credential in node.get("credentials", {}).values():
            assert credential.keys() == {"id", "name"}
        # A header that is typed into a node is exported, a credential isn't.
        names = find_keys(node["parameters"])
        assert [name for name in names if "header" in name.lower()] == []


def test_only_the_api_is_called_and_gemini_only_for_the_manual(workflow):
    if workflow["name"] == "Manual questions":
        allowed = "https://generativelanguage.googleapis.com/"
    else:
        allowed = (
            "http://host.docker.internal:8000/api/n8n/",
            "http://host.docker.internal:8000/api/health",
        )

    for text in find_texts(workflow):
        for address in re.findall(r"https?://\S+", text):
            assert address.startswith(allowed)


def test_schedules_start_at_8_and_make_up_for_missed_runs(workflow):
    for node in workflow["nodes"]:
        if node["type"] != "n8n-nodes-base.scheduleTrigger":
            continue
        assert workflow["settings"]["timezone"] == "Europe/Sarajevo"
        assert node["parameters"]["misfirePolicy"] == "coalesce_owner"
        (interval,) = node["parameters"]["rule"]["interval"]
        assert interval["triggerAtHour"] == 8
        # n8n's editor leaves out the values that are its defaults, here 0 and 1.
        assert interval.get("triggerAtMinute", 0) == 0
        assert interval.get("triggerAtDayOfMonth", 1) == 1


@pytest.mark.parametrize("file", ["morning-reminders.json", "monthly-mileage.json"])
def test_the_api_has_two_minutes_to_wake_up(file):
    workflow = json.loads((FOLDER / file).read_text())
    nodes = {node["name"]: node for node in workflow["nodes"]}

    def next_node(name: str) -> dict:
        ((link,),) = workflow["connections"][name]["main"]
        return nodes[link["node"]]

    (schedule,) = [name for name in nodes if name.endswith("at 8:00")]
    wake_up = next_node(schedule)
    wait = next_node(wake_up["name"])
    first_call = next_node(wait["name"])

    assert wake_up["parameters"]["url"].endswith("/api/health")
    assert "credentials" not in wake_up
    # While the API is asleep, this call fails. The workflow has to go on.
    assert wake_up["onError"] == "continueRegularOutput"
    assert wait["type"] == "n8n-nodes-base.wait"
    assert wait["parameters"] == {"amount": 2, "unit": "minutes"}
    assert "/api/n8n/" in first_call["parameters"]["url"]


def test_the_tools_for_the_manual_need_a_token():
    workflow = json.loads((FOLDER / "manual-questions.json").read_text())
    (trigger,) = [
        node
        for node in workflow["nodes"]
        if node["type"] == "@n8n/n8n-nodes-langchain.mcpTrigger"
    ]

    assert trigger["parameters"]["authentication"] == "bearerAuth"
    assert trigger["credentials"].keys() == {"httpBearerAuth"}


def test_questions_about_the_manual_are_not_saved_in_n8n():
    workflow = json.loads((FOLDER / "manual-questions.json").read_text())

    assert workflow["settings"]["saveDataSuccessExecution"] == "none"

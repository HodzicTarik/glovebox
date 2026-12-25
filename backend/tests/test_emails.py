"""The texts of the emails, without the database.

The texts are in specs/2026-12-25-automation/requirements.md, and the lines about
days and kilometers also in specs/2026-12-24-core-frontend/requirements.md.
"""

import re
from datetime import date
from html import unescape

import pytest

from app.config import settings
from app.emails import (
    Email,
    MileageRequest,
    VehicleReminders,
    describe_left,
    write_mileage_request,
    write_reminder,
    write_reminder_subject,
)
from app.mileage import Entry, VehicleMileage
from app.models import Vehicle
from app.schemas import ItemResponse

ESTIMATED = VehicleMileage(Entry(84_800, date(2026, 12, 19)), 85_000, True)
EXACT = VehicleMileage(Entry(83_920, date(2026, 12, 24)), 83_920, False)
# The last entry is too old, so today's mileage can't be calculated.
TOO_OLD = VehicleMileage(Entry(121_000, date(2026, 10, 15)), None, False)

GOLF = {"make": "Volkswagen", "model": "Golf", "license_plate": "W-12345A"}
YARIS = {"make": "Toyota", "model": "Yaris", "license_plate": "W-67890B"}
PANDA = {"make": "Fiat", "model": "Panda", "license_plate": "W-24680C"}

REMINDER = """\
Glovebox

Here is what needs your attention:

Volkswagen Golf (W-12345A)

Brake fluid: Overdue
30 days overdue, was due 24 Nov 2026

Motorway vignette: Overdue
Expired 10 days ago, on 14 Dec 2026

Cabin filter: Due soon
20 days left, due 13 Jan 2027

Brake pads: Due soon
About 500 km left, due at 85,500 km (estimated)

Registration: Due soon
20 days left, expires 13 Jan 2027

Toyota Yaris (W-67890B)

Brake pads: Due soon
Due at 121,500 km

"Estimated" means that the status is based on a mileage that Glovebox calculated \
from your entries. Enter your mileage to be sure.

Open Glovebox: http://localhost:5173

You get each reminder once when an item becomes due soon and once when it becomes \
overdue."""

MILEAGE_REQUEST = """\
Glovebox

Enter the current mileage, so your reminders stay right:

Toyota Yaris (W-67890B)
Last entry: 121,000 km on 15 Oct 2026

Fiat Panda (W-24680C)
No mileage yet

Open Glovebox: http://localhost:5173

You get this email at most once a month, if a vehicle has no entry from the last \
14 days."""


def new_item(status: str = "due_soon", **changes) -> ItemResponse:
    values = dict.fromkeys(ItemResponse.model_fields) | {
        "id": 1,
        "name": "Brake fluid",
        "kind": "regular",
        "status": status,
        "is_estimated": False,
    }
    return ItemResponse(**values | changes)


def new_group(car: dict, mileage: VehicleMileage, *items) -> VehicleReminders:
    return VehicleReminders(Vehicle(**car), mileage, list(items))


def write_example_reminder() -> Email:
    """Write the email about the two demo cars on 24 December 2026."""
    january = date(2027, 1, 13)
    return write_reminder(
        [
            new_group(
                GOLF,
                ESTIMATED,
                new_item("overdue", days_left=-30, due_date=date(2026, 11, 24)),
                new_item(
                    "overdue",
                    name="Motorway vignette",
                    kind="expiry",
                    days_left=-10,
                    due_date=date(2026, 12, 14),
                ),
                new_item(name="Cabin filter", days_left=20, due_date=january),
                new_item(
                    name="Brake pads",
                    km_left=500,
                    due_mileage=85_500,
                    is_estimated=True,
                ),
                new_item(
                    name="Registration", kind="expiry", days_left=20, due_date=january
                ),
            ),
            new_group(
                YARIS, TOO_OLD, new_item(name="Brake pads", due_mileage=121_500)
            ),
        ]
    )


def write_example_mileage_request() -> Email:
    return write_mileage_request(
        [
            MileageRequest(Vehicle(**YARIS), TOO_OLD.last_entry),
            MileageRequest(Vehicle(**PANDA), None),
        ]
    )


@pytest.fixture(
    params=[write_example_reminder, write_example_mileage_request],
    ids=["reminder", "mileage request"],
)
def example(request) -> Email:
    """Both examples from the spec, one after the other."""
    return request.param()


def plain(text: str) -> str:
    """Replace the space that keeps a number and its km in one line."""
    return text.replace("\u00a0", " ")


def visible_words(html: str) -> list[str]:
    """Return what a reader sees, without the head, word by word."""
    body = html.partition("<body")[2]
    return re.findall(r"[^\s():]+", unescape(re.sub(r"<[^>]*>", " ", f"<{body}")))


@pytest.mark.parametrize(
    ("write", "subject", "text"),
    [
        (write_example_reminder, "2 items overdue, 4 due soon", REMINDER),
        (write_example_mileage_request, "Please enter your mileage", MILEAGE_REQUEST),
    ],
    ids=["reminder", "mileage request"],
)
def test_the_examples_have_exactly_the_text_from_the_spec(
    monkeypatch, write, subject, text
):
    monkeypatch.setattr(settings, "frontend_url", "http://localhost:5173")

    email = write()

    assert email.subject == subject
    assert plain(email.text) == text


def test_the_html_has_the_same_words_as_the_text(example):
    # In the HTML, the address is behind the button.
    text = example.text.replace(settings.frontend_url, "")
    assert visible_words(example.html) == re.findall(r"[^\s():]+", text)


def test_the_button_leads_to_my_vehicles(example):
    links = re.findall(r'<a href="([^"]*)"', example.html)

    assert links == [settings.frontend_url]


@pytest.mark.parametrize(
    ("overdue", "due_soon", "subject"),
    [
        (1, 0, "1 item overdue"),
        (2, 0, "2 items overdue"),
        (0, 1, "1 item due soon"),
        (0, 3, "3 items due soon"),
        (2, 4, "2 items overdue, 4 due soon"),
        (1, 1, "1 item overdue, 1 due soon"),
    ],
)
def test_the_subject_counts_the_items(overdue, due_soon, subject):
    items = [new_item("overdue")] * overdue + [new_item("due_soon")] * due_soon

    assert write_reminder_subject(items) == subject


@pytest.mark.parametrize(
    ("kind", "days_left", "due_date", "line"),
    [
        ("regular", 20, date(2027, 1, 13), "20 days left, due 13 Jan 2027"),
        ("regular", 1, date(2026, 12, 25), "1 day left, due 25 Dec 2026"),
        ("regular", 0, date(2026, 12, 24), "Due today"),
        ("regular", -1, date(2026, 12, 23), "1 day overdue, was due 23 Dec 2026"),
        ("regular", -30, date(2026, 11, 24), "30 days overdue, was due 24 Nov 2026"),
        ("expiry", 20, date(2027, 1, 13), "20 days left, expires 13 Jan 2027"),
        ("expiry", 1, date(2026, 12, 25), "1 day left, expires 25 Dec 2026"),
        ("expiry", 0, date(2026, 12, 24), "Expires today"),
        ("expiry", -1, date(2026, 12, 23), "Expired 1 day ago, on 23 Dec 2026"),
        ("expiry", -10, date(2026, 12, 14), "Expired 10 days ago, on 14 Dec 2026"),
        # The short name has three letters, also in September.
        ("expiry", -99, date(2026, 9, 16), "Expired 99 days ago, on 16 Sep 2026"),
    ],
)
def test_the_line_about_days(kind, days_left, due_date, line):
    item = new_item(kind=kind, days_left=days_left, due_date=due_date)

    assert describe_left(item, EXACT) == [line]


@pytest.mark.parametrize(
    ("mileage", "is_estimated", "km_left", "due_mileage", "line"),
    [
        (EXACT, False, 500, 84_420, "500 km left, due at 84,420 km"),
        (EXACT, False, 0, 83_920, "0 km left, due at 83,920 km"),
        (EXACT, False, -920, 83_000, "920 km overdue, was due at 83,000 km"),
        (
            ESTIMATED,
            True,
            500,
            85_500,
            "About 500 km left, due at 85,500 km (estimated)",
        ),
        (
            ESTIMATED,
            True,
            -2_000,
            83_000,
            "About 2,000 km overdue, was due at 83,000 km (estimated)",
        ),
        # Only the date leads to the status, so it isn't based on the estimate.
        (ESTIMATED, False, 5_000, 90_000, "About 5,000 km left, due at 90,000 km"),
        (TOO_OLD, False, None, 121_500, "Due at 121,500 km"),
        (TOO_OLD, False, None, 121_000, "Due at 121,000 km"),
        (TOO_OLD, False, None, 120_500, "Was due at 120,500 km"),
    ],
)
def test_the_line_about_kilometers(mileage, is_estimated, km_left, due_mileage, line):
    item = new_item(
        km_left=km_left, due_mileage=due_mileage, is_estimated=is_estimated
    )

    assert [plain(each) for each in describe_left(item, mileage)] == [line]


def test_an_item_with_both_intervals_has_both_lines():
    item = new_item(
        "overdue",
        days_left=182,
        due_date=date(2027, 6, 24),
        km_left=-920,
        due_mileage=83_000,
    )

    assert [plain(line) for line in describe_left(item, EXACT)] == [
        "182 days left, due 24 Jun 2027",
        "920 km overdue, was due at 83,000 km",
    ]


@pytest.mark.parametrize("is_estimated", [True, False])
def test_only_an_estimated_status_is_explained(is_estimated):
    item = new_item(km_left=500, due_mileage=85_500, is_estimated=is_estimated)

    email = write_reminder([new_group(GOLF, ESTIMATED, item)])

    assert ('"Estimated" means' in email.text) == is_estimated
    assert ('"Estimated" means' in unescape(email.html)) == is_estimated
    assert ("(estimated)" in email.text) == is_estimated


def test_names_from_the_owner_appear_as_text():
    car = {"make": "<b>A&B</b>", "model": '"C"', "license_plate": "<i>1</i>"}
    item = new_item(name="<script>x</script> & more", days_left=0, due_date=date.max)

    email = write_reminder([new_group(car, EXACT, item)])

    assert '<b>A&B</b> "C" (<i>1</i>)' in email.text
    assert "<script>x</script> & more: Due soon" in email.text
    for tag in ("<b>", "<i>", "<script"):
        assert tag not in email.html
    assert "&lt;b&gt;A&amp;B&lt;/b&gt; &quot;C&quot;" in email.html
    assert "&lt;i&gt;1&lt;/i&gt;" in email.html
    assert "&lt;script&gt;x&lt;/script&gt; &amp; more" in email.html


def test_names_in_the_monthly_email_appear_as_text_too():
    car = {"make": "<b>A&B</b>", "model": '"C"', "license_plate": "<i>1</i>"}

    email = write_mileage_request([MileageRequest(Vehicle(**car), None)])

    assert '<b>A&B</b> "C" (<i>1</i>)\nNo mileage yet' in email.text
    assert "<b>" not in email.html and "<i>" not in email.html
    assert "&lt;b&gt;A&amp;B&lt;/b&gt; &quot;C&quot;" in email.html
    assert "&lt;i&gt;1&lt;/i&gt;" in email.html


def test_the_html_needs_nothing_that_gmail_removes(example):
    for element in ("<style", "<img", "<link", "<script", "class="):
        assert element not in example.html

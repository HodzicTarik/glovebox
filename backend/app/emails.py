"""The emails to owners. n8n only sends them.

The lines about items and entries are the same as in the app, see
frontend/src/items.js and format.js. The look is described in
specs/2026-12-25-automation/requirements.md.
"""

from datetime import date
from html import escape
from typing import NamedTuple

from app.config import settings
from app.mileage import Entry, VehicleMileage
from app.models import Vehicle
from app.schemas import ItemResponse

STATUSES = {
    "overdue": ("Overdue", "#C10007"),
    "due_soon": ("Due soon", "#CA3500"),
}

ESTIMATED = (
    '"Estimated" means that the status is based on a mileage that Glovebox '
    "calculated from your entries. Enter your mileage to be sure."
)


class Email(NamedTuple):
    subject: str
    text: str
    html: str


class VehicleReminders(NamedTuple):
    """The items of one vehicle that the email is about."""

    vehicle: Vehicle
    mileage: VehicleMileage
    items: list[ItemResponse]


class MileageRequest(NamedTuple):
    """A vehicle without a new entry. Its last one is empty if it has none."""

    vehicle: Vehicle
    last_entry: Entry | None


# The lines about an item or an entry


def format_date(day: date) -> str:
    return f"{day.day} {day:%b} {day.year}"


def format_km(km: int) -> str:
    # A space that keeps the number and its unit in the same line.
    return f"{km:,}\u00a0km"


def format_days(days: int) -> str:
    return "1 day" if days == 1 else f"{days} days"


def describe_days(item: ItemResponse) -> str:
    left = item.days_left
    day = format_date(item.due_date)
    if item.kind == "expiry":
        if left > 0:
            return f"{format_days(left)} left, expires {day}"
        if left == 0:
            return "Expires today"
        return f"Expired {format_days(-left)} ago, on {day}"
    if left > 0:
        return f"{format_days(left)} left, due {day}"
    if left == 0:
        return "Due today"
    return f"{format_days(-left)} overdue, was due {day}"


def describe_km(item: ItemResponse, mileage: VehicleMileage) -> str:
    left = item.km_left
    due = format_km(item.due_mileage)
    if left is None:
        # Today's mileage can't be calculated, but the last entry can be past it.
        is_past = mileage.last_entry.mileage > item.due_mileage
        return f"Was due at {due}" if is_past else f"Due at {due}"
    start = "About " if mileage.is_estimated else ""
    end = " (estimated)" if item.is_estimated else ""
    if left < 0:
        return f"{start}{format_km(-left)} overdue, was due at {due}{end}"
    return f"{start}{format_km(left)} left, due at {due}{end}"


def describe_left(item: ItemResponse, mileage: VehicleMileage) -> list[str]:
    """Return the lines about what is left of an item, one for each interval."""
    lines = []
    if item.days_left is not None:
        lines.append(describe_days(item))
    if item.due_mileage is not None:
        lines.append(describe_km(item, mileage))
    return lines


def describe_last_entry(entry: Entry | None) -> str:
    if entry is None:
        return "No mileage yet"
    return f"Last entry: {format_km(entry.mileage)} on {format_date(entry.date)}"


# The parts of the HTML. Mail apps ignore much of modern CSS, so there are tables,
# and every element has its own style. What the owner entered has to be escaped.


def build_note(sentence: str) -> str:
    return f"""
<p style="margin:0 0 20px;font-size:14px;line-height:21px;color:#57534D">\
{escape(sentence)}</p>"""


def build_vehicle(vehicle: Vehicle, content: str) -> str:
    """Return a white area with the name and the license plate at the top."""
    return f"""
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" \
style="margin:0 0 20px;table-layout:fixed;background:#FFFFFF;border-radius:12px">
<tr><td style="padding:16px 16px 4px;word-break:break-word">
<h2 style="margin:0;font-size:18px;line-height:27px;font-weight:bold">\
<span style="margin-right:6px">{escape(vehicle.make)} {escape(vehicle.model)}</span> \
<span style="display:inline-block;padding:0 8px;border:1px solid #1C1917;\
border-radius:4px;font-family:Menlo,Consolas,monospace;font-size:14px;\
line-height:20px">{escape(vehicle.license_plate)}</span></h2>
{content}
</td></tr>
</table>"""


def build_item(item: ItemResponse, lines: list[str], is_first: bool) -> str:
    word, color = STATUSES[item.status]
    border = "" if is_first else "border-top:1px solid #F1ECE4;"
    return f"""
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" \
style="{border}table-layout:fixed">
<tr>
<td valign="top" style="padding:12px 12px 4px 0;word-break:break-word">
<h3 style="margin:0;font-size:16px;line-height:24px;font-weight:bold">\
{escape(item.name)}</h3>
</td>
<td valign="top" width="84" align="right" style="padding:12px 0 4px;\
font-size:14px;line-height:24px;font-weight:bold;white-space:nowrap;color:{color}">\
<span style="display:inline-block;width:8px;height:8px;margin-right:6px;\
border-radius:4px;background:{color}"></span>{word}</td>
</tr>
<tr><td colspan="2" style="padding:0 0 12px;font-size:14px;line-height:21px">\
{"<br>".join(escape(line) for line in lines)}</td></tr>
</table>"""


def build_last_entry(line: str) -> str:
    return f"""
<p style="margin:4px 0 12px;font-size:14px;line-height:21px;color:#57534D">\
{escape(line)}</p>"""


def build_page(
    title: str, first_sentence: str, content: str, last_sentence: str
) -> str:
    """Return the whole email. The button is between the content and the end."""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
</head>
<body style="margin:0;background:#F7F5F1">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" \
style="background:#F7F5F1;color:#1C1917;\
font-family:system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif">
<tr><td align="center" style="background:#FFFFFF;border-bottom:1px solid #EAE4DB">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" \
style="max-width:608px">
<tr><td style="padding:14px 16px">
<h1 style="margin:0;font-size:17px;line-height:24px;font-weight:bold;\
color:#3D2B1F">Glovebox</h1>
</td></tr>
</table>
</td></tr>
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" \
style="max-width:608px;table-layout:fixed">
<tr><td style="padding:24px 16px 16px">
<p style="margin:0 0 16px;font-size:15px;line-height:22px">{escape(first_sentence)}</p>
{content}
<p style="margin:0 0 20px"><a href="{escape(settings.frontend_url)}" \
style="display:inline-block;padding:0 16px;border-radius:8px;background:#3D2B1F;\
color:#FFFFFF;font-size:14px;line-height:44px;font-weight:bold;\
text-decoration:none">Open Glovebox</a></p>
{build_note(last_sentence)}
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>
"""


# The emails


def name_vehicle(vehicle: Vehicle) -> str:
    return f"{vehicle.make} {vehicle.model} ({vehicle.license_plate})"


def write_email(
    subject: str,
    first_sentence: str,
    blocks: list[str],
    areas: list[str],
    last_sentence: str,
) -> Email:
    """Write the text from blocks and the HTML from areas, with the same frame."""
    text = [
        "Glovebox",
        first_sentence,
        *blocks,
        f"Open Glovebox: {settings.frontend_url}",
        last_sentence,
    ]
    return Email(
        subject,
        text="\n\n".join(text),
        html=build_page(subject, first_sentence, "".join(areas), last_sentence),
    )


def write_reminder_subject(items: list[ItemResponse]) -> str:
    """Count the items, for example "2 items overdue, 4 due soon"."""
    parts = []
    for status, (word, _) in STATUSES.items():
        count = sum(item.status == status for item in items)
        if count:
            # Only the first number says what is counted.
            unit = "" if parts else " item" if count == 1 else " items"
            parts.append(f"{count}{unit} {word.lower()}")
    return ", ".join(parts)


def write_reminder(vehicles: list[VehicleReminders]) -> Email:
    """Write the email about items that became due soon or overdue."""
    items = [item for each in vehicles for item in each.items]
    blocks = []
    areas = []
    for vehicle, mileage, vehicle_items in vehicles:
        blocks.append(name_vehicle(vehicle))
        rows = []
        for item in vehicle_items:
            lines = describe_left(item, mileage)
            word, _ = STATUSES[item.status]
            blocks.append("\n".join([f"{item.name}: {word}", *lines]))
            rows.append(build_item(item, lines, is_first=not rows))
        areas.append(build_vehicle(vehicle, "".join(rows)))
    if any(item.is_estimated for item in items):
        blocks.append(ESTIMATED)
        areas.append(build_note(ESTIMATED))
    return write_email(
        write_reminder_subject(items),
        "Here is what needs your attention:",
        blocks,
        areas,
        "You get each reminder once when an item becomes due soon and once when it "
        "becomes overdue.",
    )


def write_mileage_request(requests: list[MileageRequest]) -> Email:
    """Write the monthly email about vehicles without a new entry."""
    blocks = []
    areas = []
    for vehicle, last_entry in requests:
        line = describe_last_entry(last_entry)
        blocks.append(f"{name_vehicle(vehicle)}\n{line}")
        areas.append(build_vehicle(vehicle, build_last_entry(line)))
    return write_email(
        "Please enter your mileage",
        "Enter the current mileage, so your reminders stay right:",
        blocks,
        areas,
        "You get this email at most once a month, if a vehicle has no entry from the "
        "last 14 days.",
    )

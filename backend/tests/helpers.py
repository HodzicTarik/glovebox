from datetime import date
from io import BytesIO

from fastapi.routing import iter_route_contexts
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from sqlalchemy import select

from app.auth import create_token
from app.main import app
from app.models import (
    Base,
    MaintenanceItem,
    OdometerReading,
    Service,
    User,
    Vehicle,
)

DAY = date(2026, 1, 15)

# An id that no row has.
MISSING_ID = 2_000_000_000


def new_user(**changes) -> User:
    values = {"email": "other@example.com", "password_hash": "not a real hash"}
    return User(**values | changes)


def new_vehicle(user: User, **changes) -> Vehicle:
    values = {
        "user_id": user.id,
        "make": "Toyota",
        "model": "Yaris",
        "year": 2015,
        "fuel_type": "petrol",
        "license_plate": "W-67890B",
    }
    return Vehicle(**values | changes)


def new_reading(vehicle: Vehicle, **changes) -> OdometerReading:
    values = {"vehicle_id": vehicle.id, "reading_date": DAY, "mileage": 50_000}
    return OdometerReading(**values | changes)


def new_item(vehicle: Vehicle, **changes) -> MaintenanceItem:
    values = {"vehicle_id": vehicle.id, "name": "Brake fluid", "kind": "regular"}
    return MaintenanceItem(**values | changes)


def new_service(vehicle: Vehicle, **changes) -> Service:
    values = {"vehicle_id": vehicle.id, "service_date": DAY, "mileage": 50_000}
    return Service(**values | changes)


def new_pdf(*texts: str, **encryption) -> bytes:
    """Write a PDF with one page for each text. Emoji are not possible.

    The keyword arguments are those of PdfWriter.encrypt.
    """
    writer = PdfWriter()
    # The PDF needs no real font, because nobody looks at it. The font only says
    # which character each code stands for.
    characters = sorted(set("".join(texts)) - {"\n"})
    codes = "\n".join(f"<{ord(c):04x}> <{ord(c):04x}>" for c in characters)
    character_map = DecodedStreamObject()
    character_map.set_data(
        "1 begincodespacerange\n<0000> <ffff>\nendcodespacerange\n"
        f"{len(characters)} beginbfchar\n{codes}\nendbfchar".encode()
    )
    font = DictionaryObject()
    for name, value in {
        "/Type": "/Font",
        "/Subtype": "/Type0",
        "/BaseFont": "/Test",
        "/Encoding": "/Identity-H",
    }.items():
        font[NameObject(name)] = NameObject(value)
    font[NameObject("/ToUnicode")] = writer._add_object(character_map)
    fonts = DictionaryObject({NameObject("/F1"): writer._add_object(font)})

    for text in texts:
        lines = "\n".join(
            f"<{''.join(f'{ord(c):04x}' for c in line)}> Tj T*"
            for line in text.split("\n")
        )
        content = DecodedStreamObject()
        content.set_data(f"BT /F1 12 Tf 14 TL 50 800 Td\n{lines}\nET".encode())
        page = writer.add_blank_page(width=595, height=842)
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): fonts})
        page[NameObject("/Contents")] = writer._add_object(content)

    if encryption:
        writer.encrypt(**encryption)
    file = BytesIO()
    writer.write(file)
    return file.getvalue()


def login_header(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_token(user.id)}"}


def get_all_routes() -> set[tuple[str, str]]:
    """Return the method and path of every route, also of those not in the docs."""
    return {
        (method, route.path)
        for route in iter_route_contexts(app.routes)
        # A mounted app has no methods.
        for method in route.methods or {"GET"}
        if method != "HEAD"
    }


def save(session, row):
    session.add(row)
    session.flush()
    return row


def ids(session, model) -> set[int]:
    return set(session.scalars(select(model.id)))


def all_rows(session) -> dict[str, list]:
    """Return the content of every table, to see if something changed."""
    return {
        name: sorted(session.execute(select(table)).all(), key=str)
        for name, table in Base.metadata.tables.items()
    }

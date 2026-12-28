from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.auth import OwnVehicle
from app.database import get_session
from app.manuals import MAX_FILE_SIZE, read_pages, save_manual
from app.mileage import lock_vehicle
from app.models import Manual, ManualPage, Vehicle
from app.schemas import ManualLanguage, ManualResponse

router = APIRouter(
    prefix="/vehicles/{vehicle_id}/manual",
    tags=["manual"],
    responses={
        401: {"description": "Not logged in"},
        404: {"description": "The user has no such vehicle"},
    },
)

NOT_FOUND = {404: {"description": "The user has no such vehicle, or it has no manual"}}
TOO_LARGE = {413: {"description": "The file is larger than 50 MB"}}


def to_response(session: Session, vehicle: Vehicle) -> ManualResponse | None:
    is_ready = or_(ManualPage.embedding.is_not(None), ManualPage.content == "")
    # One query, so another upload can't replace the manual in between. A manual
    # always has pages.
    row = session.execute(
        select(
            Manual.file_name,
            Manual.language,
            func.count().label("page_count"),
            func.count().filter(is_ready).label("ready_page_count"),
        )
        .join(ManualPage, ManualPage.manual_id == Manual.id)
        .where(Manual.vehicle_id == vehicle.id)
        .group_by(Manual.id)
    ).one_or_none()
    if row is None:
        return None
    return ManualResponse(**row._mapping, is_preparing=False)


@router.get("")
def get_manual(
    vehicle: OwnVehicle, session: Annotated[Session, Depends(get_session)]
) -> ManualResponse | None:
    return to_response(session, vehicle)


@router.put("", responses=TOO_LARGE)
def upload_manual(
    file: UploadFile,
    language: Annotated[ManualLanguage, Form()],
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> ManualResponse:
    if file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, "The file is larger than 50 MB"
        )
    pages = read_pages(file.file)
    save_manual(session, vehicle, file.filename, language, pages)
    # Right after the commit, another request could delete the manual.
    response = to_response(session, vehicle)
    session.commit()
    return response


@router.delete("", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND)
def delete_manual(
    vehicle: OwnVehicle, session: Annotated[Session, Depends(get_session)]
) -> None:
    lock_vehicle(session, vehicle)
    # The database also deletes the pages.
    deleted = session.execute(delete(Manual).where(Manual.vehicle_id == vehicle.id))
    if deleted.rowcount == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Manual not found")
    session.commit()

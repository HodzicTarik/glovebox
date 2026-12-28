import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile, status
from sqlalchemy import Row, delete, func, select
from sqlalchemy.orm import Session

from app.auth import OwnVehicle
from app.database import get_session
from app.manual_vectors import vector_queue
from app.manuals import (
    MAX_FILE_SIZE,
    PAGE_IS_READY,
    find_pages,
    keep_valid_excerpts,
    read_pages,
    save_manual,
)
from app.mileage import lock_vehicle
from app.models import Manual, ManualPage, Vehicle
from app.n8n_tools import (
    LimitReached,
    ToolFailed,
    answer_question,
    prepare_question,
    try_up_to_three_times,
)
from app.schemas import (
    AnswerResponse,
    ManualLanguage,
    ManualResponse,
    QuestionInput,
)

logger = logging.getLogger(__name__)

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
NOT_SET_UP = {503: {"description": "The address or the token of n8n is missing"}}
NO_ANSWER_NOW = {503: {"description": "The limit is reached, or n8n doesn't respond"}}


def find_manual(session: Session, vehicle: Vehicle) -> Row | None:
    """Return the manual with its number of pages, or None if there is none."""
    # One query, so another upload can't replace the manual in between. A manual
    # always has pages.
    return session.execute(
        select(
            Manual.id,
            Manual.file_name,
            Manual.language,
            func.count().label("page_count"),
            func.count().filter(PAGE_IS_READY).label("ready_page_count"),
        )
        .join(ManualPage, ManualPage.manual_id == Manual.id)
        .where(Manual.vehicle_id == vehicle.id)
        .group_by(Manual.id)
    ).one_or_none()


def to_response(manual: Row, is_preparing: bool) -> ManualResponse:
    return ManualResponse(**manual._mapping, is_preparing=is_preparing)


@router.get("")
def get_manual(
    vehicle: OwnVehicle, session: Annotated[Session, Depends(get_session)]
) -> ManualResponse | None:
    # Read before the pages. Otherwise the last pages could become ready in between,
    # and the answer would look as if the work had stopped without them.
    preparing = vector_queue.get_manual_ids()
    manual = find_manual(session, vehicle)
    return to_response(manual, manual.id in preparing) if manual else None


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
    manual = find_manual(session, vehicle)
    session.commit()
    return to_response(manual, vector_queue.add(manual.id))


@router.post("/prepare", responses=NOT_FOUND | NOT_SET_UP)
def prepare_manual(
    vehicle: OwnVehicle, session: Annotated[Session, Depends(get_session)]
) -> ManualResponse:
    """Continue with the pages that have no vector yet."""
    manual = find_manual(session, vehicle)
    if manual is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Manual not found")
    if manual.ready_page_count == manual.page_count:
        return to_response(manual, is_preparing=False)
    if not vector_queue.add(manual.id):
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "We can't prepare the manual right now. Please try again later.",
        )
    return to_response(manual, is_preparing=True)


def find_answer(
    session: Session, manual_id: int, language: str, question: str
) -> AnswerResponse:
    """Search the manual and let Gemini answer from the pages that were found.

    n8n can take a long time, so no connection to the database is open meanwhile.
    """
    no_answer = AnswerResponse(answer=None, excerpts=[])
    session.close()
    prepared = try_up_to_three_times(prepare_question, question, language)
    pages = find_pages(session, manual_id, language, prepared)
    session.close()
    if not pages:
        return no_answer
    answer = try_up_to_three_times(answer_question, question, pages)
    excerpts = keep_valid_excerpts(answer.excerpts, pages)
    # Without an excerpt, nobody can check the answer. So it isn't shown.
    if not answer.answer.strip() or not excerpts:
        return no_answer
    return AnswerResponse(answer=answer.answer, excerpts=excerpts)


@router.post("/questions", responses=NOT_FOUND | NO_ANSWER_NOW)
def ask_question(
    data: QuestionInput,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> AnswerResponse:
    """Answer a question from the manual. The question isn't saved."""
    manual = find_manual(session, vehicle)
    if manual is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Manual not found")
    try:
        return find_answer(session, manual.id, manual.language, data.question)
    except LimitReached:
        reason = "The limit for questions is reached. Please try again later."
    except ToolFailed as error:
        logger.warning("No answer to a question: %s", error)
        reason = "We can't answer questions right now. Please try again later."
    raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, reason)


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

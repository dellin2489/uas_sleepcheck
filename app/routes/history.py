from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from app.config import get_session, templates
from app.services import history_service
from app.services.browser_identity_service import get_user_id_from_token

router = APIRouter()

COOKIE_NAME = "sleepcheck_token"


@router.get("/history")
def history_page(
    request: Request,
    session: Session = Depends(get_session)
):
    token = request.cookies.get(COOKIE_NAME)

    if not token:
        return RedirectResponse(url="/predict", status_code=303)

    user_id = get_user_id_from_token(token, session)

    if user_id is None:
        response = RedirectResponse(url="/predict", status_code=303)
        response.delete_cookie(COOKIE_NAME)
        return response

    items = history_service.get_all(user_id, session)
    calendar_data = history_service.get_calendar_records(user_id, session)

    return templates.TemplateResponse(
        request,
        "history.html",
        {
            "items": items,
            "calendar_data": calendar_data
        }
    )


@router.post("/history/{prediction_id}/delete")
def delete_history(
    prediction_id: int,
    request: Request,
    session: Session = Depends(get_session)
):
    token = request.cookies.get(COOKIE_NAME)

    if not token:
        return RedirectResponse(url="/predict", status_code=303)

    user_id = get_user_id_from_token(token, session)

    if user_id is None:
        response = RedirectResponse(url="/predict", status_code=303)
        response.delete_cookie(COOKIE_NAME)
        return response

    history_service.delete_prediction(
        session=session,
        prediction_id=prediction_id,
        user_id=user_id
    )

    return RedirectResponse(url="/history", status_code=303)
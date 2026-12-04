from collections import Counter
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select

from app.config import get_session, templates

from app.schemas.user import UserCreate
from app.schemas.daily_sleep_record import DailySleepRecordCreate

from app.services.browser_identity_service import (
    get_user_id_from_token,
    create_browser_identity
)

from app.services.sleep_period_service import (
    get_active_period,
    create_period,
    get_period_records,
    count_period_records
)

from app.services.daily_sleep_service import create_daily_record

from app.services.period_prediction_service import (
    run_period_prediction
)

from app.services.predict_service import get_by_id

from app.models.user import User
from app.models.daily_sleep_record import DailySleepRecord


router = APIRouter()

COOKIE_NAME = "sleepcheck_token"


def get_current_user(request: Request, session: Session):
    token = request.cookies.get(COOKIE_NAME)

    if not token:
        return None

    user_id = get_user_id_from_token(token, session)

    if user_id is None:
        return None

    return session.get(User, user_id)


def get_next_start_date(user_id: int, session: Session) -> date:
    today = datetime.now(ZoneInfo("Asia/Jakarta")).date()
    last_record = session.exec(
        select(DailySleepRecord)
        .where(DailySleepRecord.user_id == user_id)
        .order_by(DailySleepRecord.record_date.desc())
    ).first()

    if last_record and last_record.record_date >= today:
        return last_record.record_date + timedelta(days=1)

    return today


def render_daily_page(
    request,
    user,
    period,
    records,
    errors=None,
    values=None
):
    progress = len(records)

    if progress == 0:
        next_date = period.start_date
    else:
        last_date = max(
            record.record_date for record in records
        )
        next_date = last_date + timedelta(days=1)

    return templates.TemplateResponse(
        request,
        "predict.html",
        {
            "mode": "daily",
            "user": user,
            "period": period,
            "records": records,
            "progress": progress,
            "next_date": next_date,
            "errors": errors or [],
            "values": values or {}
        }
    )


def finish_full_period(user_id: int, session: Session):
    """
    Jika periode masih berstatus in_progress tetapi
    sudah memiliki 7 data, ubah statusnya menjadi completed.
    """
    period = get_active_period(user_id, session)

    if period is None:
        return True

    records = get_period_records(
        period.id,
        user_id,
        session
    )

    if len(records) == 7:
        period.status = "completed"
        session.add(period)
        session.commit()
        return True

    return False


# ==========================================
# HALAMAN INPUT / PREDIKSI
# ==========================================

@router.get("/predict")
def predict_page(
    request: Request,
    session: Session = Depends(get_session)
):
    user = get_current_user(request, session)

    if user is None:
        response = templates.TemplateResponse(
            request,
            "predict.html",
            {
                "mode": "profile",
                "errors": [],
                "values": {}
            }
        )

        if request.cookies.get(COOKIE_NAME):
            response.delete_cookie(COOKIE_NAME)

        return response

    period = get_active_period(user.id, session)

    if period is None:
        start_date = get_next_start_date(user.id, session)

        period = create_period(
            user.id,
            start_date,
            session
        )

    records = get_period_records(
        period.id,
        user.id,
        session
    )

    return render_daily_page(
        request,
        user,
        period,
        records
    )


# ==========================================
# MEMBUAT PROFIL PENGGUNA
# ==========================================

@router.post("/predict/profile")
def create_profile(
    request: Request,
    nama: str = Form(...),
    age: int = Form(...),
    gender: str = Form(...),
    occupation: str = Form(""),
    height_cm: float = Form(...),
    session: Session = Depends(get_session)
):
    values = {
        "nama": nama,
        "age": age,
        "gender": gender,
        "occupation": occupation or None,
        "height_cm": height_cm
    }

    try:
        data = UserCreate(**values)

        user, token = create_browser_identity(
            data.model_dump(),
            session
        )

        today = datetime.now(
            ZoneInfo("Asia/Jakarta")
        ).date()

        create_period(
            user.id,
            today,
            session
        )

    except Exception as e:
        return templates.TemplateResponse(
            request,
            "predict.html",
            {
                "mode": "profile",
                "errors": [str(e)],
                "values": values
            },
            status_code=422
        )

    response = RedirectResponse(
        url="/predict",
        status_code=303
    )

    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=60 * 60 * 24 * 365
    )

    return response


# ==========================================
# EDIT PROFIL UNTUK PERIODE BARU
# ==========================================

@router.get("/predict/new-period")
def new_period_page(
    request: Request,
    session: Session = Depends(get_session)
):
    user = get_current_user(request, session)

    if user is None:
        return RedirectResponse(
            url="/predict",
            status_code=303
        )

    # Periksa apakah periode sebelumnya sudah selesai
    finished = finish_full_period(user.id, session)

    if not finished:
        return RedirectResponse(
            url="/predict",
            status_code=303
        )

    values = {
        "nama": user.nama,
        "age": user.age,
        "gender": user.gender,
        "occupation": user.occupation or "",
        "height_cm": user.height_cm
    }

    return templates.TemplateResponse(
        request,
        "predict.html",
        {
            "mode": "profile_edit",
            "user": user,
            "errors": [],
            "values": values
        }
    )


@router.post("/predict/new-period")
def create_new_period(
    request: Request,
    nama: str = Form(...),
    age: int = Form(...),
    gender: str = Form(...),
    occupation: str = Form(""),
    height_cm: float = Form(...),
    session: Session = Depends(get_session)
):
    user = get_current_user(request, session)

    if user is None:
        return RedirectResponse(
            url="/predict",
            status_code=303
        )

    # Pastikan periode sebelumnya sudah selesai
    finished = finish_full_period(user.id, session)

    if not finished:
        return RedirectResponse(
            url="/predict",
            status_code=303
        )

    values = {
        "nama": nama,
        "age": age,
        "gender": gender,
        "occupation": occupation or None,
        "height_cm": height_cm
    }

    try:
        data = UserCreate(**values)

        # Perbarui profil pengguna yang sama
        user.nama = data.nama
        user.age = data.age
        user.gender = data.gender
        user.occupation = data.occupation
        user.height_cm = data.height_cm

        session.add(user)

        # Simpan perubahan profil dan buat periode baru
        start_date = get_next_start_date(user.id, session)

        create_period(
            user.id,
            start_date,
            session
        )

        session.commit()
        session.refresh(user)

    except Exception as e:
        session.rollback()

        return templates.TemplateResponse(
            request,
            "predict.html",
            {
                "mode": "profile_edit",
                "user": user,
                "errors": [str(e)],
                "values": values
            },
            status_code=422
        )

    return RedirectResponse(
        url="/predict",
        status_code=303
    )


# ==========================================
# INPUT DATA TIDUR HARIAN
# ==========================================

@router.post("/predict/daily")
def create_daily(
    request: Request,
    record_date: date = Form(...),
    weight_kg: float = Form(...),
    sleep_duration: float = Form(...),
    physical_activity: int = Form(...),
    stress_level: int = Form(...),
    heart_rate: int = Form(...),
    daily_steps: int = Form(...),
    systolic: int = Form(...),
    diastolic: int = Form(...),
    session: Session = Depends(get_session)
):
    user = get_current_user(request, session)

    if user is None:
        return RedirectResponse(
            url="/predict",
            status_code=303
        )

    period = get_active_period(user.id, session)

    if period is None:
        return RedirectResponse(
            url="/predict",
            status_code=303
        )

    values = {
        "record_date": record_date,
        "weight_kg": weight_kg,
        "sleep_duration": sleep_duration,
        "physical_activity": physical_activity,
        "stress_level": stress_level,
        "heart_rate": heart_rate,
        "daily_steps": daily_steps,
        "systolic": systolic,
        "diastolic": diastolic
    }

    try:
        data = DailySleepRecordCreate(**values)

        create_daily_record(
            data=data,
            user_id=user.id,
            period_id=period.id,
            session=session
        )

        progress = count_period_records(
            period.id,
            user.id,
            session
        )

        if progress == 7:
            prediction = run_period_prediction(
                user_id=user.id,
                period_id=period.id,
                session=session
            )

            return RedirectResponse(
                url=f"/history/{prediction.id}",
                status_code=303
            )

        return RedirectResponse(
            url="/predict",
            status_code=303
        )

    except Exception as e:
        records = get_period_records(
            period.id,
            user.id,
            session
        )

        return render_daily_page(
            request,
            user,
            period,
            records,
            errors=[str(e)],
            values=values
        )


# ==========================================
# COBA ULANG PREDIKSI
# ==========================================

@router.post("/predict/retry")
def retry_prediction(
    request: Request,
    session: Session = Depends(get_session)
):
    user = get_current_user(request, session)

    if user is None:
        return RedirectResponse(
            url="/predict",
            status_code=303
        )

    period = get_active_period(user.id, session)

    if period is None:
        return RedirectResponse(
            url="/predict",
            status_code=303
        )

    records = get_period_records(
        period.id,
        user.id,
        session
    )

    try:
        if len(records) != 7:
            raise ValueError(
                "Data tidur harus lengkap selama 7 hari."
            )

        prediction = run_period_prediction(
            user_id=user.id,
            period_id=period.id,
            session=session
        )

        return RedirectResponse(
            url=f"/history/{prediction.id}",
            status_code=303
        )

    except Exception as e:
        return render_daily_page(
            request,
            user,
            period,
            records,
            errors=[str(e)]
        )


# ==========================================
# HASIL PREDIKSI DAN RATA-RATA DATA
# ==========================================

@router.get("/history/{prediction_id}")
def prediction_result(
    request: Request,
    prediction_id: int,
    session: Session = Depends(get_session)
):
    user = get_current_user(request, session)

    if user is None:
        return RedirectResponse(
            url="/predict",
            status_code=303
        )

    item = get_by_id(
        prediction_id,
        user.id,
        session
    )

    if item is None:
        return templates.TemplateResponse(
            request,
            "result.html",
            {
                "item": None,
                "error": "Data prediksi tidak ditemukan."
            },
            status_code=404
        )

    records = []

    if item.period_id is not None:
        records = get_period_records(
            item.period_id,
            user.id,
            session
        )

    averages = None

    if records:
        total = len(records)

        def average(field):
            return sum(
                getattr(record, field)
                for record in records
            ) / total

        averages = {
            "weight_kg": round(average("weight_kg"), 1),
            "bmi": round(average("bmi"), 2),
            "bmi_category": Counter(
                record.bmi_category for record in records
            ).most_common(1)[0][0],
            "sleep_duration": round(average("sleep_duration"), 1),
            "physical_activity": round(average("physical_activity")),
            "stress_level": round(average("stress_level"), 1),
            "heart_rate": round(average("heart_rate")),
            "daily_steps": round(average("daily_steps")),
            "systolic": round(average("systolic")),
            "diastolic": round(average("diastolic"))
        }

    return templates.TemplateResponse(
        request,
        "result.html",
        {
            "item": item,
            "error": None,
            "averages": averages
        }
    )
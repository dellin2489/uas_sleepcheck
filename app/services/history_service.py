from sqlmodel import Session, select, delete

from app.models.prediction import Prediction
from app.models.daily_sleep_record import DailySleepRecord
from app.models.sleep_period import SleepPeriod


def get_all(user_id: int, session: Session):
    """Ambil riwayat hanya milik pengguna tertentu."""

    statement = (
        select(Prediction)
        .where(Prediction.user_id == user_id)
        .order_by(Prediction.created_at.desc())
    )

    return session.exec(statement).all()


def delete_prediction(
    session: Session,
    prediction_id: int,
    user_id: int
) -> bool:
    """Hapus prediksi beserta catatan harian dan periodenya jika milik pengguna."""

    statement = select(Prediction).where(
        Prediction.id == prediction_id,
        Prediction.user_id == user_id
    )

    item = session.exec(statement).first()

    if item is None:
        return False

    period_id = item.period_id

    try:
        # 1. Hapus hasil prediksi terlebih dahulu
        session.delete(item)

        if period_id is not None:
            # 2. Hapus seluruh catatan harian pada periode tersebut
            session.exec(
                delete(DailySleepRecord).where(
                    DailySleepRecord.period_id == period_id,
                    DailySleepRecord.user_id == user_id
                )
            )

            # 3. Hapus periodenya
            session.exec(
                delete(SleepPeriod).where(
                    SleepPeriod.id == period_id,
                    SleepPeriod.user_id == user_id
                )
            )

        session.commit()

    except Exception:
        session.rollback()
        raise

    return True


def get_prediction_detail(
    prediction_id: int,
    user_id: int,
    session: Session
):
    """Ambil detail prediksi milik pengguna."""

    statement = select(Prediction).where(
        Prediction.id == prediction_id,
        Prediction.user_id == user_id
    )

    return session.exec(statement).first()


def get_calendar_records(user_id: int, session: Session) -> dict:
    """Ambil semua catatan harian tidur untuk ditampilkan di kalender."""

    statement = (
        select(DailySleepRecord)
        .where(DailySleepRecord.user_id == user_id)
        .order_by(DailySleepRecord.record_date)
    )
    records = session.exec(statement).all()

    calendar_data = {}
    for rec in records:
        date_str = rec.record_date.isoformat()  # Format: "YYYY-MM-DD"
        calendar_data[date_str] = {
            "weight_kg": rec.weight_kg,
            "bmi_category": rec.bmi_category,
            "sleep_duration": rec.sleep_duration,
            "physical_activity": rec.physical_activity,
            "stress_level": rec.stress_level,
            "heart_rate": rec.heart_rate,
            "daily_steps": rec.daily_steps,
            "systolic": rec.systolic,
            "diastolic": rec.diastolic,
        }

    return calendar_data
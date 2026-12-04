from datetime import timedelta

from sqlmodel import Session, select

from app.models.sleep_period import SleepPeriod
from app.models.daily_sleep_record import DailySleepRecord


def get_active_period(user_id: int, session: Session):
    statement = (
        select(SleepPeriod)
        .where(
            SleepPeriod.user_id == user_id,
            SleepPeriod.status == "in_progress"
        )
        .order_by(SleepPeriod.created_at.desc())
    )

    return session.exec(statement).first()


def create_period(
    user_id: int,
    start_date,
    session: Session
):
    # Periksa apakah pengguna masih memiliki periode aktif
    active_period = get_active_period(user_id, session)

    if active_period is not None:
        return active_period

    # Buat periode baru selama 7 hari
    period = SleepPeriod(
        user_id=user_id,
        start_date=start_date,
        end_date=start_date + timedelta(days=6),
        status="in_progress"
    )

    try:
        session.add(period)
        session.commit()
        session.refresh(period)

    except Exception:
        session.rollback()
        raise

    return period


def get_period_records(
    period_id: int,
    user_id: int,
    session: Session
):
    statement = (
        select(DailySleepRecord)
        .where(
            DailySleepRecord.period_id == period_id,
            DailySleepRecord.user_id == user_id
        )
        .order_by(DailySleepRecord.record_date)
    )

    return session.exec(statement).all()


def count_period_records(
    period_id: int,
    user_id: int,
    session: Session
):
    return len(
        get_period_records(
            period_id,
            user_id,
            session
        )
    )

from datetime import timedelta

from sqlmodel import Session, select

from app.models.user import User
from app.models.daily_sleep_record import DailySleepRecord
from app.models.sleep_period import SleepPeriod


def calculate_bmi(weight_kg: float, height_cm: float):
    height_m = height_cm / 100
    bmi = weight_kg / (height_m ** 2)

    if bmi < 25:
        category = "Normal"
    elif bmi < 30:
        category = "Overweight"
    else:
        category = "Obese"

    return round(bmi, 2), category


def create_daily_record(
    data,
    user_id: int,
    period_id: int,
    session: Session
):
    # Pastikan periode milik pengguna dan masih aktif
    period = session.exec(
        select(SleepPeriod).where(
            SleepPeriod.id == period_id,
            SleepPeriod.user_id == user_id,
            SleepPeriod.status == "in_progress"
        )
    ).first()

    if period is None:
        raise ValueError("Periode tidur tidak ditemukan.")

    # Ambil profil pengguna
    user = session.get(User, user_id)

    if user is None:
        raise ValueError("Profil pengguna tidak ditemukan.")

    # Pastikan tanggal berada dalam periode 7 hari
    if not period.start_date <= data.record_date <= period.end_date:
        raise ValueError("Tanggal berada di luar periode 7 hari.")

    # Ambil data yang sudah diisi pada periode aktif
    existing_records = session.exec(
        select(DailySleepRecord).where(
            DailySleepRecord.user_id == user_id,
            DailySleepRecord.period_id == period_id
        ).order_by(DailySleepRecord.record_date)
    ).all()

    # Maksimal satu data per hari dalam satu periode
    if any(
        record.record_date == data.record_date
        for record in existing_records
    ):
        raise ValueError(
            "Tanggal ini sudah terisi. Silakan pilih tanggal lain."
        )

    # Pastikan pengisian dilakukan berurutan
    if not existing_records:
        expected_date = period.start_date
    else:
        last_date = max(
            record.record_date for record in existing_records
        )
        expected_date = last_date + timedelta(days=1)

    if data.record_date != expected_date:
        raise ValueError(
            f"Silakan isi data untuk tanggal {expected_date} terlebih dahulu."
        )

    # Hitung BMI berdasarkan berat dan tinggi profil
    bmi, bmi_category = calculate_bmi(
        data.weight_kg,
        user.height_cm
    )

    # Buat data tidur harian
    record = DailySleepRecord(
        user_id=user_id,
        period_id=period_id,
        record_date=data.record_date,
        weight_kg=data.weight_kg,
        bmi=bmi,
        bmi_category=bmi_category,
        sleep_duration=data.sleep_duration,
        physical_activity=data.physical_activity,
        stress_level=data.stress_level,
        heart_rate=data.heart_rate,
        daily_steps=data.daily_steps,
        systolic=data.systolic,
        diastolic=data.diastolic
    )

    try:
        session.add(record)
        session.commit()
        session.refresh(record)

    except Exception:
        session.rollback()
        raise

    return record


def get_daily_records(
    user_id: int,
    period_id: int,
    session: Session
):
    statement = (
        select(DailySleepRecord)
        .where(
            DailySleepRecord.user_id == user_id,
            DailySleepRecord.period_id == period_id
        )
        .order_by(DailySleepRecord.record_date)
    )

    return session.exec(statement).all()

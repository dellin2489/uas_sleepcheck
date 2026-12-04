from collections import Counter
from datetime import timedelta

from sqlmodel import Session, select

from app.model_ai.predictor import predict
from app.models.user import User
from app.models.sleep_period import SleepPeriod
from app.models.daily_sleep_record import DailySleepRecord
from app.models.prediction import Prediction


def run_period_prediction(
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

    # Cegah prediksi ganda
    existing_prediction = session.exec(
        select(Prediction).where(
            Prediction.user_id == user_id,
            Prediction.period_id == period_id
        )
    ).first()

    if existing_prediction is not None:
        raise ValueError(
            "Prediksi untuk periode ini sudah pernah dibuat."
        )

    # Ambil profil pengguna
    user = session.get(User, user_id)

    if user is None:
        raise ValueError("Profil pengguna tidak ditemukan.")

    # Ambil data tidur berdasarkan periode dan pengguna
    records = session.exec(
        select(DailySleepRecord).where(
            DailySleepRecord.user_id == user_id,
            DailySleepRecord.period_id == period_id
        ).order_by(DailySleepRecord.record_date)
    ).all()

    # Pastikan terdapat 7 data
    if len(records) != 7:
        raise ValueError(
            "Data tidur harus terkumpul selama 7 hari."
        )

    # Pastikan setiap tanggal lengkap dari hari pertama sampai ketujuh
    expected_dates = {
        period.start_date + timedelta(days=i)
        for i in range(7)
    }

    actual_dates = {
        record.record_date for record in records
    }

    if actual_dates != expected_dates:
        raise ValueError(
            "Data tanggal tidur belum lengkap."
        )

    # Hitung rata-rata data numerik
    def average(field):
        return sum(
            getattr(record, field) for record in records
        ) / 7

    # Ambil kategori BMI yang paling sering muncul
    bmi_category = Counter(
        record.bmi_category for record in records
    ).most_common(1)[0][0]

    # Siapkan input sesuai format predictor.py
    input_data = {
        "Age": user.age,
        "Gender": user.gender,
        "BMI Category": bmi_category,
        "Sleep Duration": round(
            average("sleep_duration"), 1
        ),
        "Physical Activity Level": round(
            average("physical_activity")
        ),
        "Stress Level": round(
            average("stress_level")
        ),
        "Heart Rate": round(
            average("heart_rate")
        ),
        "Daily Steps": round(
            average("daily_steps")
        ),
        "Systolic": round(
            average("systolic")
        ),
        "Diastolic": round(
            average("diastolic")
        ),
    }

    # Jalankan model KNN
    result = predict(input_data)

    # Simpan hasil prediksi
    prediction = Prediction(
        user_id=user_id,
        period_id=period_id,
        start_date=period.start_date,
        end_date=period.end_date,
        knn_label=result["prediksi"],
        knn_proba=result["proba"]
    )

    # Tandai periode selesai
    period.status = "completed"

    try:
        session.add(prediction)
        session.add(period)
        session.commit()
        session.refresh(prediction)

    except Exception:
        session.rollback()
        raise

    return prediction

from sqlmodel import Session, select

from app.models.prediction import Prediction


def get_by_id(
    prediction_id: int,
    user_id: int,
    session: Session
):
    """Ambil hasil prediksi hanya milik pengguna tertentu."""

    statement = select(Prediction).where(
        Prediction.id == prediction_id,
        Prediction.user_id == user_id
    )

    return session.exec(statement).first()

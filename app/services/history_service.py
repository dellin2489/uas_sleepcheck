from sqlmodel import Session, select

from app.models.prediction import Prediction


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
    """Hapus prediksi jika benar-benar milik pengguna."""

    statement = select(Prediction).where(
        Prediction.id == prediction_id,
        Prediction.user_id == user_id
    )

    item = session.exec(statement).first()

    if item is None:
        return False

    try:
        session.delete(item)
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

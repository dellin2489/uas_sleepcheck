import secrets
import hashlib

from sqlmodel import Session, select

from app.models.user import User
from app.models.browser_identity import BrowserIdentity


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def get_user_id_from_token(token: str, session: Session):
    token_hash = hash_token(token)

    statement = select(BrowserIdentity).where(
        BrowserIdentity.token_hash == token_hash
    )

    identity = session.exec(statement).first()

    if identity:
        return identity.user_id

    return None


def create_browser_identity(user_data: dict, session: Session):
    token = secrets.token_urlsafe(32)

    try:
        user = User(**user_data)
        session.add(user)
        session.flush()

        identity = BrowserIdentity(
            user_id=user.id,
            token_hash=hash_token(token)
        )

        session.add(identity)
        session.commit()
        session.refresh(user)

        return user, token

    except Exception:
        session.rollback()
        raise

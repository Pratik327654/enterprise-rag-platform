from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.security.models import User
from app.security.password import hash_password, verify_password


def register_user(
    db: Session,
    username: str,
    email: str,
    password: str
) -> User:
    """Register a new user."""

    username = username.strip()
    email = email.strip().lower()

    # Check duplicate username or email
    existing_user = db.scalar(
        select(User).where(
            or_(
                User.username == username,
                User.email == email
            )
        )
    )

    if existing_user:
        raise ValueError("Username or email already registered")

    # Hash password before storing
    hashed_password = hash_password(password)

    new_user = User(
        username=username,
        email=email,
        hashed_password=hashed_password,
        role="user"
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise ValueError("Username or email already registered")

    return new_user


def authenticate_user(
    db: Session,
    username_or_email: str,
    password: str
) -> User | None:
    """Authenticate user using username/email and password."""

    identifier = username_or_email.strip()

    user = db.scalar(
        select(User).where(
            or_(
                User.username == identifier,
                User.email == identifier.lower()
            )
        )
    )

    if not user:
        return None

    if not verify_password(password, user.hashed_password):
        return None

    if not user.is_active:
        return None

    return user
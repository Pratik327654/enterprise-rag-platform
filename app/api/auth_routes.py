from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.schemas import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
)
from app.security.database import get_db
from app.security.auth import register_user, authenticate_user
from app.security.token import create_access_token
from app.security.dependencies import require_role
from app.security.models import User
from app.security.audit import log_audit

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db),
):
    try:
        user = register_user(
            db=db,
            username=request.username,
            email=request.email,
            password=request.password,
        )
        return user

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error



@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    user = authenticate_user(
        db=db,
        username_or_email=request.username_or_email,
        password=request.password,
    )

    if not user:
        log_audit(
            db=db,
            user_id=None,
            action="LOGIN",
            resource="AUTHENTICATION",
            status="FAILURE",
            details="Invalid login credentials.",
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    log_audit(
        db=db,
        user_id=user.id,
        action="LOGIN",
        resource="AUTHENTICATION",
        status="SUCCESS",
        details="User logged in successfully.",
    )

    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "role": user.role,
        }
    )

    return TokenResponse(access_token=access_token)


@router.get("/admin-test")
def admin_test(
    current_user: User = Depends(require_role("admin")),
):
    return {
        "message": "Admin access granted",
        "username": current_user.username,
        "role": current_user.role,
    }
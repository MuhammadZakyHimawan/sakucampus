from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models import User
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest
from app.schemas.settings import ChangePasswordRequest
from app.schemas.user import UserOut
from app.services import security_log_service
from app.services.auth_service import (
    authenticate_user,
    build_auth_response,
    build_user_out,
    register_user,
)
from app.services.errors import EmailAlreadyRegisteredError, InvalidCredentialsError
from app.services.settings_service import change_user_password

router = APIRouter(prefix="/auth", tags=["auth"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: DbSession) -> AuthResponse:
    try:
        user = register_user(db, payload)
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email sudah terdaftar",
        ) from exc

    return build_auth_response(db, user)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, db: DbSession) -> AuthResponse:
    target_email = payload.email.strip().lower()
    user = authenticate_user(db, target_email, payload.password)
    if user is None:
        security_log_service.record_event(
            db,
            event="login_failed",
            request=request,
            target_email=target_email,
            failure_reason="invalid_credentials",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email atau password salah",
            headers={"WWW-Authenticate": "Bearer"},
        )

    security_log_service.record_event(
        db,
        event="login_success",
        request=request,
        actor_user_id=user.id,
        actor_email=user.email,
        target_email=target_email,
    )
    return build_auth_response(db, user)


@router.get("/me", response_model=UserOut)
def me(current_user: CurrentUser, db: DbSession) -> UserOut:
    return build_user_out(db, current_user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(current_user: CurrentUser, request: Request, db: DbSession) -> Response:
    security_log_service.record_event(
        db,
        event="logout",
        request=request,
        actor_user_id=current_user.id,
        actor_email=current_user.email,
        target_email=current_user.email,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: ChangePasswordRequest,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    try:
        change_user_password(db, current_user, payload)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)

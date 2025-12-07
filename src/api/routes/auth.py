"""
Authentication API endpoints.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_session
from src.modules.authentication import AuthService

router = APIRouter()


class LoginRequest(BaseModel):
    """Login request schema."""

    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    """Login response schema."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict


class RefreshRequest(BaseModel):
    """Token refresh request."""

    refresh_token: str


class RegisterRequest(BaseModel):
    """User registration request."""

    email: EmailStr
    password: str
    first_name: str
    last_name: str


@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    x_forwarded_for: Annotated[str | None, Header()] = None,
    user_agent: Annotated[str | None, Header()] = None,
) -> dict:
    """
    Authenticate user and return access tokens.

    Returns JWT access and refresh tokens for authenticated users.
    """
    auth_service = AuthService(session)

    user, tokens = await auth_service.login(
        email=request.email,
        password=request.password,
        ip_address=x_forwarded_for,
        user_agent=user_agent,
    )

    return {
        "access_token": tokens.access_token,
        "refresh_token": tokens.refresh_token,
        "token_type": tokens.token_type,
        "expires_in": tokens.expires_in,
        "user": {
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role.value,
            "brand_id": user.brand_id,
        },
    }


@router.post("/refresh", response_model=LoginResponse)
async def refresh_tokens(
    request: RefreshRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """
    Refresh access token using refresh token.
    """
    auth_service = AuthService(session)

    user, tokens = await auth_service.refresh_tokens(request.refresh_token)

    return {
        "access_token": tokens.access_token,
        "refresh_token": tokens.refresh_token,
        "token_type": tokens.token_type,
        "expires_in": tokens.expires_in,
        "user": {
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role.value,
            "brand_id": user.brand_id,
        },
    }


@router.post("/register", status_code=201)
async def register(
    request: RegisterRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """
    Register a new user account.

    Note: In production, this would typically be invitation-only
    for luxury brand staff.
    """
    auth_service = AuthService(session)

    user = await auth_service.register_user(
        email=request.email,
        password=request.password,
        first_name=request.first_name,
        last_name=request.last_name,
    )

    return {
        "id": user.id,
        "email": user.email,
        "status": user.status.value,
        "message": "Registration successful. Please check your email to verify your account.",
    }


@router.post("/logout")
async def logout(
    session: Annotated[AsyncSession, Depends(get_session)],
    authorization: Annotated[str | None, Header()] = None,
) -> dict:
    """
    Logout user and invalidate session.
    """
    # In production, would extract user_id from token and invalidate
    return {"message": "Successfully logged out"}

"""
User Authentication & Session Management Router.
"""

import hashlib
import os
import secrets
import uuid
from typing import Any, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Header, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.models import User

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


# ---------------------------------------------------------------------------
# Password Utility
# ---------------------------------------------------------------------------
def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Hash password using PBKDF2 with SHA-256."""
    if not salt:
        salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000
    )
    return f"{salt}${key.hex()}"


def verify_password(stored_password_hash: str, password_attempt: str) -> bool:
    """Verify password attempt against stored PBKDF2 hash string."""
    if not stored_password_hash or "$" not in stored_password_hash:
        return False
    salt, key_hex = stored_password_hash.split("$", 1)
    recalculated = hashlib.pbkdf2_hmac(
        "sha256", password_attempt.encode("utf-8"), salt.encode("utf-8"), 100000
    )
    return secrets.compare_digest(recalculated.hex(), key_hex)


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=250)
    email: str = Field(..., min_length=5, max_length=250)
    password: str = Field(..., min_length=6, max_length=100)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=250)
    password: str = Field(..., min_length=6, max_length=100)


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    created_at: datetime

    class Config:
        from_attributes = True


class AuthTokenResponse(BaseModel):
    message: str
    token: str
    user: UserResponse


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest, db: AsyncSession = Depends(get_db)
) -> dict[str, Any]:
    """Register a new engineer user account."""
    existing_stmt = select(User).where(User.email == payload.email.lower())
    res = await db.execute(existing_stmt)
    if res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"An engineer with email '{payload.email}' already exists.",
        )

    pwd_hash = hash_password(payload.password)
    user = User(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        password_hash=pwd_hash,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    # Generate persistent token for session
    token = f"bearer_{user.id}_{secrets.token_hex(8)}"

    return {
        "message": "User registered successfully.",
        "token": token,
        "user": {
            "id": str(user.id),
            "name": user.name,
            "email": user.email,
            "created_at": user.created_at,
        },
    }


@router.post("/login", response_model=AuthTokenResponse)
async def login(
    payload: LoginRequest, db: AsyncSession = Depends(get_db)
) -> dict[str, Any]:
    """Sign in an existing engineer user."""
    stmt = select(User).where(User.email == payload.email.lower().strip())
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    if not user or not user.password_hash or not verify_password(user.password_hash, payload.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = f"bearer_{user.id}_{secrets.token_hex(8)}"

    return {
        "message": "Sign in successful.",
        "token": token,
        "user": {
            "id": str(user.id),
            "name": user.name,
            "email": user.email,
            "created_at": user.created_at,
        },
    }


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    x_user_email: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Get active engineer profile by email header."""
    if not x_user_email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-User-Email header for authentication.",
        )

    stmt = select(User).where(User.email == x_user_email.lower().strip())
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Authenticated user profile not found.",
        )

    return UserResponse(
        id=str(user.id),
        name=user.name,
        email=user.email,
        created_at=user.created_at,
    )


@router.get("/users", response_model=list[UserResponse])
async def list_registered_users(
    db: AsyncSession = Depends(get_db),
) -> list[UserResponse]:
    """List all registered engineer user profiles."""
    stmt = select(User).order_by(User.created_at.desc())
    res = await db.execute(stmt)
    users = res.scalars().all()
    return [
        UserResponse(
            id=str(u.id),
            name=u.name,
            email=u.email,
            created_at=u.created_at,
        )
        for u in users
    ]

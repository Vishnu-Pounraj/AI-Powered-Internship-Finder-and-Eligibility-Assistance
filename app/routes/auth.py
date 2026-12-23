from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError

from app.core.dependencies import get_current_user
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.database.connection import get_db
from app.schemas.users import UserLogin, UserRegistration, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterResponse(BaseModel):
    message: str
    user_id: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_user(data: UserRegistration, db=Depends(get_db)):
    email = data.email.strip().lower()
    password_hash = await run_in_threadpool(hash_password, data.password)

    user = {
        "_id": str(uuid4()),
        "name": data.name.strip(),
        "email": email,
        "password": password_hash,
        "role": "student",
        "is_active": True,
        "created_at": datetime.now(timezone.utc),
    }

    try:
        await db.users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    return RegisterResponse(message="Registration successful", user_id=user["_id"])


@router.post("/login", response_model=TokenResponse)
async def login_user(data: UserLogin, db=Depends(get_db)):
    email = data.email.strip().lower()
    user = await db.users.find_one({"email": email})

    password_ok = False
    if user:
        password_ok = await run_in_threadpool(
            verify_password, data.password, user["password"]
        )

    if not user or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.get("is_active") is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )

    token = create_access_token(
        user_id=user["_id"],
        extra_claims={"role": user.get("role", "student")},
    )
    return TokenResponse(access_token=token, token_type="bearer")


@router.get("/me", response_model=UserResponse)
async def get_me(user: dict = Depends(get_current_user)):
    return UserResponse(
        id=user["_id"],
        name=user["name"],
        email=user["email"],
        role=user.get("role", "student"),
        is_active=user.get("is_active", True),
    )

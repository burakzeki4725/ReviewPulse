"""Server-side user administration and encrypted Gemini credential rotation."""

import argparse
import os

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import database
from .auth import current_user
from .locks import project_lock
from .models import AppSetting, User
from .schemas import UserOut
from .settings import GEMINI_KEY, settings_cipher

router = APIRouter(prefix="/api/admin")


class AccountState(BaseModel):
    active: bool


class GeminiKeyUpdate(BaseModel):
    key: SecretStr = Field(min_length=1, max_length=512)


def administrator(user: User = Depends(current_user)):
    if not user.is_admin:
        raise HTTPException(403, "Administrator required")
    return user


@router.get(
    "/users", response_model=list[UserOut], dependencies=[Depends(administrator)]
)
def list_users(db: Session = Depends(database.get_db), offset: int = 0):
    if offset < 0:
        raise HTTPException(422, "Use a nonnegative offset")
    return db.scalars(select(User).order_by(User.id).offset(offset).limit(100)).all()


@router.patch("/users/{user_id}", response_model=UserOut)
def set_account_state(
    user_id: int, body: AccountState, admin: User = Depends(administrator)
):
    if not body.active and user_id == admin.id:
        raise HTTPException(409, "Ask another administrator to deactivate your account")
    with project_lock(-2, wait=True), database.get_session_local().begin() as db:
        account = db.get(User, user_id)
        if not account:
            raise HTTPException(404, "User not found")
        account.active = body.active
        return account


@router.get("/gemini-key", dependencies=[Depends(administrator)])
def key_status(response: Response, db: Session = Depends(database.get_db)):
    response.headers["Cache-Control"] = "no-store"
    source = (
        "database"
        if db.get(AppSetting, GEMINI_KEY)
        else "environment"
        if os.getenv("GEMINI_API_KEY")
        else None
    )
    return {"configured": source is not None, "source": source}


@router.put("/gemini-key", status_code=204, dependencies=[Depends(administrator)])
def set_key(body: GeminiKeyUpdate):
    value = body.key.get_secret_value().strip()
    if not value:
        raise HTTPException(422, "Enter a nonempty Gemini key")
    try:
        encrypted = settings_cipher().encrypt(value.encode()).decode()
    except RuntimeError as error:
        raise HTTPException(503, str(error)) from None
    with project_lock(-2, wait=True), database.get_session_local().begin() as db:
        db.merge(AppSetting(key=GEMINI_KEY, value=encrypted))
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


def main():
    parser = argparse.ArgumentParser(
        description="Grant Administrator to an existing active account"
    )
    parser.add_argument("email")
    args = parser.parse_args()
    with project_lock(-2, wait=True), database.get_session_local().begin() as db:
        user = db.scalar(
            select(User).filter_by(email=args.email.strip().lower(), active=True)
        )
        if not user:
            parser.error("No active user with that email")
        user.is_admin = True


if __name__ == "__main__":
    main()

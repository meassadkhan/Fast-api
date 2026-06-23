import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from social_media_api.database import database, user_table
from social_media_api.models.user import User, UserIn
from social_media_api.security import (
    authenticate_user,
    create_access_token,
    get_password_hash,
    getUser,
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/register", status_code=201)
async def register(user: UserIn):

    print("1 - checking user")

    if await getUser(email=user.email):
        raise HTTPException(
            status_code=400,
            detail="A user with that email already exists",
        )

    print("2 - hashing password")

    hashed_password = get_password_hash(user.password)

    print("3 - hash created")

    query = user_table.insert().values(
        email=user.email,
        password=hashed_password,
    )

    print("4 - executing insert")

    result = await database.execute(query)

    print("5 - insert completed")

    return {"detail": "User Created"}


@router.post("/token")
async def login(data: UserIn):
    user = await authenticate_user(data.email, data.password)
    access_token = create_access_token(user.email)

    return {"access_token": access_token, "token_type": "bearer"}

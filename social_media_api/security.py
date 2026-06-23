import datetime
import logging
from typing import Annotated, Literal

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import ExpiredSignatureError, JWTError, jwt
from passlib.context import CryptContext

from social_media_api.database import database, user_table

logger = logging.getLogger(__name__)


SECRET_KEY = (
    "ada6d7ad8andn8anaadnjandj2a3djad23j232adjl323adlj3a3hdl44ad44a4ldaldladaljd"
)
ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["bcrypt"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def create_credentials_exceptions(message: str):
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=message,
        headers={"WWW-Authenticate": "Bearer"},
    )


def access_token_expire_minute() -> int:
    return 30


def confirmation_token_expire_minute() -> int:
    return 1440


def create_access_token(email: str):
    logger.debug("creating jwt token", extra={"email": email})

    expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(
        minutes=access_token_expire_minute()
    )
    jwt_data = {"sub": email, "exp": expire, "type": "access"}
    encoded_jwt = jwt.encode(jwt_data, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def create_confirmation_token(email: str):
    logger.debug("creating confirmation jwt token", extra={"email": email})

    expire = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(
        minutes=confirmation_token_expire_minute()
    )
    jwt_data = {"sub": email, "exp": expire, "type": "confirmation"}
    encoded_jwt = jwt.encode(jwt_data, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def get_subject_for_token_type(
    token: str, type: Literal["access", "confirmation"]
) -> str:

    try:
        pay_load = jwt.decode(token=token, key=SECRET_KEY, algorithms=[ALGORITHM])
    except ExpiredSignatureError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e
    except JWTError as e:
        raise create_credentials_exceptions("Invalid token") from e

    email = pay_load.get("sub")
    if email is None:
        raise create_credentials_exceptions("token missing 'sub'")

    token_type = pay_load.get("type")

    if token_type is None or token_type != type:
        raise create_credentials_exceptions("token type is incorrect")

    return email


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def verify_password_hash(plain_pass: str, hashed_pass: str) -> bool:
    return pwd_context.verify(plain_pass, hashed_pass)


async def getUser(email: str):
    logger.debug("Fetching user email from database", extra={"email": email})

    query = user_table.select().where(user_table.c.email == email)
    result = await database.fetch_one(query)

    if result:
        return result


async def authenticate_user(email: str, password: str):
    logger.debug("Authenticate user", extra={"email": email})

    user = await getUser(email=email)
    if not user:
        raise create_credentials_exceptions("user not exist")
    if not verify_password_hash(password, user.password):
        raise create_credentials_exceptions("Password is incorrect")

    return user


async def get_user_by_token(token: Annotated[str, Depends(oauth2_scheme)]):

    email = get_subject_for_token_type(token=token, type="access")

    user = await getUser(email)

    if user is None:
        raise create_credentials_exceptions("User does not exist")
    return user

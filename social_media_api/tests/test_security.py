import pytest
from jose import jwt

from social_media_api import security


@pytest.mark.anyio
async def test_expire_token_time_30():
    assert security.access_token_expire_minute() == 30


@pytest.mark.anyio
async def test_expire_confirmation_token_time():
    assert security.confirmation_token_expire_minute() == 1440


@pytest.mark.anyio
async def test_create_access_token():
    token = security.create_access_token("123")

    assert {"sub": "123", "type": "access"}.items() <= jwt.decode(
        token=token, key=security.SECRET_KEY, algorithms=[security.ALGORITHM]
    ).items()


@pytest.mark.anyio
async def test_create_confirmation_token():
    token = security.create_confirmation_token("123")

    assert {"sub": "123", "type": "confirmation"}.items() <= jwt.decode(
        token=token, key=security.SECRET_KEY, algorithms=[security.ALGORITHM]
    ).items()


@pytest.mark.anyio
async def test_get_user(register_user: dict):
    user = await security.getUser(register_user["email"])
    assert user.email == register_user["email"]


@pytest.mark.anyio
async def test_get_user_not_found():
    user = await security.getUser("test@example.com")
    assert user is None


@pytest.mark.anyio
async def test_authenticate_user(register_user: dict):
    user = await security.authenticate_user(
        register_user["email"], register_user["password"]
    )
    assert user.email == register_user["email"]


@pytest.mark.anyio
async def test_authenticate_user_not_found():
    with pytest.raises(security.HTTPException):
        await security.authenticate_user("test@example.net", 1234)


@pytest.mark.anyio
async def test_authenticate_user_wrong_password(register_user: dict):
    with pytest.raises(security.HTTPException):
        await security.authenticate_user(register_user["email"], "wrong password")


@pytest.mark.anyio
async def test_get_current_user(register_user: dict):
    token = security.create_access_token(email=register_user["email"])

    user = await security.get_user_by_token(token=token)

    assert user.email == register_user["email"]


@pytest.mark.anyio
async def test_get_user_with_invalid_token():
    with pytest.raises(security.HTTPException):
        await security.get_user_by_token("invalid token")


@pytest.mark.anyio
async def test_get_user_with_invalid_token_type(register_user: dict):
    token = security.create_confirmation_token(register_user["email"])

    with pytest.raises(security.HTTPException):
        await security.get_user_by_token(token)


def test_get_subject_for_token_type_valid_confirmation():
    email = "abc@example.com"
    payload = security.create_confirmation_token(email)
    assert email == security.get_subject_for_token_type(payload, "confirmation")


def test_get_subject_for_token_type_valid_access():
    email = "abc@example.com"
    payload = security.create_access_token(email)

    assert email == security.get_subject_for_token_type(payload, "access")


def test_get_subject_for_token_type_expired(mocker):
    mocker.patch(
        "social_media_api.security.access_token_expire_minute", return_value=-1
    )
    email = "abc@example.com"

    token = security.create_access_token(email=email)

    with pytest.raises(security.HTTPException) as exc_info:
        security.get_subject_for_token_type(token, "access")

    assert "Token has expired" == exc_info.value.detail


def test_get_subject_for_token_type_invalid_token():
    token = "Invalid Token"

    with pytest.raises(security.HTTPException) as exc_info:
        security.get_subject_for_token_type(token, "access")

    assert "Invalid token" == exc_info.value.detail


def test_get_subject_for_token_type_wrong_type():

    email = "123@example.com"
    token = security.create_access_token(email=email)

    with pytest.raises(security.HTTPException) as exc_info:
        security.get_subject_for_token_type(token, type="confirmation")

    assert "token type is incorrect" == exc_info.value.detail

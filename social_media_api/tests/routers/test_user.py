import pytest
from httpx import AsyncClient

from social_media_api import security


async def create_user(async_client: AsyncClient, email: str, password: str):
    return await async_client.post(
        "/register", json={"email": email, "password": password}
    )


@pytest.mark.anyio
async def test_password_hash():
    password = "password"
    assert security.verify_password_hash(password, security.get_password_hash(password))


@pytest.mark.anyio
async def test_register_user(async_client: AsyncClient):
    response = await create_user(
        async_client=async_client, email="test@example.net", password="1234"
    )
    assert response.status_code == 201
    assert "User Created" in response.json()["detail"]


@pytest.mark.anyio
async def test_register_user_already_exist(
    async_client: AsyncClient, register_user: dict
):
    response = await create_user(
        async_client, register_user["email"], register_user["password"]
    )
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


@pytest.mark.anyio
async def test_login_user_not_exist(async_client: AsyncClient):
    response = await async_client.post(
        "/token", json={"email": "test@example.net", "password": "1234"}
    )
    assert response.status_code == 401


@pytest.mark.anyio
async def test_login_user(async_client: AsyncClient, register_user: dict):
    response = await async_client.post(
        "/token",
        json={"email": register_user["email"], "password": register_user["password"]},
    )
    assert response.status_code == 200

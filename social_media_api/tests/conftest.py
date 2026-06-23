import os
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

os.environ["ENV_STATE"] = "test"

from social_media_api.database import comment_table, database, post_table, user_table
from social_media_api.main import app


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture()
def client() -> Generator:
    yield TestClient(app)


@pytest_asyncio.fixture(autouse=True)
async def db() -> AsyncGenerator:
    await database.connect()

    await database.execute(comment_table.delete())
    await database.execute(post_table.delete())
    await database.execute(user_table.delete())

    yield
    await database.disconnect()


@pytest_asyncio.fixture()
async def async_client(client) -> AsyncGenerator:

    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url=str(client.base_url)) as ac:
        yield ac


@pytest_asyncio.fixture()
async def register_user(async_client: AsyncClient) -> dict:
    user_details = {"email": "test@example.com", "password": "1234"}
    await async_client.post("/register", json=user_details)

    query = user_table.select().where(user_table.c.email == user_details["email"])
    user = await database.fetch_one(query)

    user_details["id"] = user.id

    return user_details

@pytest_asyncio.fixture()
async def logged_in_token(async_client: AsyncClient, register_user:dict) -> str:
    response = await async_client.post("/token", json=register_user)
    return response.json()["access_token"]


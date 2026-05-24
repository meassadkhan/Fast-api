import pytest
from httpx import AsyncClient


async def create_post(body: str, async_client: AsyncClient) -> dict:
    response = await async_client.post("/post", json={"body": body})
    return response.json()


async def create_comment(body: str, async_client, created_post: dict):
    response = await async_client.post(
        "/comment", json={"body": body, "post_id": created_post["id"]}
    )
    return response.json()


@pytest.fixture
async def created_comment(async_client: AsyncClient, created_post: dict):
    return await create_comment(
        body="test comment", async_client=async_client, created_post=created_post
    )


@pytest.fixture()
async def created_post(async_client: AsyncClient):
    return await create_post(body="Test Post Body", async_client=async_client)


@pytest.mark.anyio
async def test_create_post(async_client: AsyncClient):

    body = "test body"

    response = await async_client.post("/post", json={"body": body})

    assert response.status_code == 201
    assert {"body": body, "id": 0}.items() <= response.json().items()


@pytest.mark.anyio
async def test_create_post_with_missing_body(async_client: AsyncClient):

    response = await async_client.post("/post", json={})

    assert response.status_code == 422


@pytest.mark.anyio
async def test_get_all_posts(async_client: AsyncClient, created_post: dict):
    response = await async_client.get("/post")

    assert response.status_code == 200
    assert response.json() == [created_post]


@pytest.mark.anyio
async def test_create_comment(async_client: AsyncClient, created_post: dict):

    comment = {"body": "test comment", "post_id": created_post["id"]}

    response = await async_client.post("/comment", json=comment)

    assert response.status_code == 200

    assert {
        "body": "test comment",
        "post_id": 0,
        "id": 0,
    }.items() <= response.json().items()


@pytest.mark.anyio
async def test_get_comment_on_post(
    async_client: AsyncClient, created_post: dict, created_comment: dict
):
    response = await async_client.get(f"/post/{created_post['id']}/comment")

    assert response.status_code == 200

    assert response.json() == [created_comment]


@pytest.mark.anyio
async def test_get_comment_on_post_empty(async_client: AsyncClient, created_post: dict):
    response = await async_client.get(f"/post/{created_post['id']}/comment")

    assert response.status_code == 200

    assert response.json() == []


@pytest.mark.anyio
async def test_get_post_with_comments(
    async_client: AsyncClient, created_post: dict, created_comment: dict
):
    response = await async_client.get(f"/post/{created_post['id']}")

    assert response.status_code == 200

    assert response.json() == {
        "post": created_post,
        "comments": [created_comment],
    }


@pytest.mark.anyio
async def test_get_missing_post_with_comments(
    async_client: AsyncClient, created_post: dict, created_comment: dict
):
    response = await async_client.get("/post/2")
    assert response.status_code == 404

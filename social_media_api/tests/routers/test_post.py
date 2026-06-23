import pytest
from httpx import AsyncClient

from social_media_api import security


async def create_post(
    body: str, async_client: AsyncClient, logged_in_token: str
) -> dict:
    response = await async_client.post(
        "/post",
        json={"body": body},
        headers={"Authorization": f"Bearer {logged_in_token}"},
    )
    return response.json()


async def create_comment(
    body: str, async_client, created_post: dict, logged_in_token: str
) -> str:
    response = await async_client.post(
        "/comment",
        json={"body": body, "post_id": created_post["id"]},
        headers={"Authorization": f"Bearer {logged_in_token}"},
    )
    return response.json()


async def like_post(
    post_id: int, async_client: AsyncClient, logged_in_token: str
) -> dict:
    response = await async_client.post(
        "/like",
        json={"post_id": post_id},
        headers={"Authorization": f"Bearer {logged_in_token}"},
    )

    return response.json()


@pytest.fixture
async def created_comment(
    async_client: AsyncClient, created_post: dict, logged_in_token: str
):
    return await create_comment(
        body="test comment",
        async_client=async_client,
        created_post=created_post,
        logged_in_token=logged_in_token,
    )


@pytest.fixture()
async def created_post(async_client: AsyncClient, logged_in_token: str):
    return await create_post(
        body="Test Post Body",
        async_client=async_client,
        logged_in_token=logged_in_token,
    )


@pytest.mark.anyio
async def test_create_post(
    async_client: AsyncClient, register_user: dict, logged_in_token: str
):

    body = "test body"

    response = await async_client.post(
        "/post",
        json={"body": body},
        headers={"Authorization": f"Bearer {logged_in_token}"},
    )
    data = response.json()

    assert response.status_code == 201
    assert data["body"] == body
    assert data["user_id"] == register_user["id"]


@pytest.mark.anyio
async def test_create_post_with_expired_token(
    async_client: AsyncClient, register_user: dict, mocker
):

    mocker.patch(
        "social_media_api.security.access_token_expire_minute", return_value=-1
    )

    token = security.create_access_token(register_user["email"])
    response = await async_client.post(
        "/post",
        json={"body": "test body"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert "Token has expired" in response.json()["detail"]


@pytest.mark.anyio
async def test_create_post_with_missing_body(
    async_client: AsyncClient, logged_in_token: str
):

    response = await async_client.post(
        "/post", json={}, headers={"Authorization": f"Bearer {logged_in_token}"}
    )

    assert response.status_code == 422


@pytest.mark.anyio
async def test_get_all_posts(
    async_client: AsyncClient, created_post: dict, logged_in_token: str
):
    response = await async_client.get("/post")

    assert response.status_code == 200

    print([create_post])
    print(response.json())
    assert response.json() == [created_post]


@pytest.mark.anyio
@pytest.mark.parametrize("sorting, expected_order", [("new", [2, 1]), ("old", [1, 2])])
async def test_get_all_post_sorting(
    async_client: AsyncClient,
    logged_in_token: str,
    sorting: str,
    expected_order: list[int],
):

    await create_post("Test post 1", async_client, logged_in_token)
    await create_post("Test post 2", async_client, logged_in_token)

    response = await async_client.get("/post", params={"sorting": sorting})
    assert response.status_code == 200

    data = response.json()
    post_ids = [post["id"] for post in data]
    assert post_ids == expected_order


@pytest.mark.anyio
async def test_get_all_post_sort_likes(
    async_client: AsyncClient,
    logged_in_token: str,
):

    await create_post("Test post 1", async_client, logged_in_token)
    await create_post("Test post 2", async_client, logged_in_token)

    like = await like_post(
        1, async_client=async_client, logged_in_token=logged_in_token
    )

    response = await async_client.get("/post", params={"sorting": "most_likes"})
    assert response.status_code == 200

    data = response.json()
    post_ids = [post["id"] for post in data]

    assert post_ids == [1,2]

@pytest.mark.anyio
async def test_get_all_posts_sorting_wrong(
    async_client: AsyncClient,
):
    response = await async_client.get("/post", params={"sorting": "wrong"})

    assert response.status_code == 422


@pytest.mark.anyio
async def test_create_comment(
    async_client: AsyncClient,
    created_post: dict,
    logged_in_token: str,
    register_user: dict,
):

    comment = {"body": "test comment", "post_id": created_post["id"]}

    response = await async_client.post(
        "/comment", json=comment, headers={"Authorization": f"Bearer {logged_in_token}"}
    )

    data = response.json()

    assert response.status_code == 200

    assert data["body"] == "test comment"
    assert data["user_id"] == register_user["id"]


@pytest.mark.anyio
async def test_get_comment_on_post(
    async_client: AsyncClient,
    created_post: dict,
    created_comment: dict,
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
    async_client: AsyncClient,
    created_post: dict,
    created_comment: dict,
):
    response = await async_client.get(f"/post/{created_post['id']}")

    assert response.status_code == 200

    assert response.json() == {
        "post": {**created_post, "likes": 0},
        "comments": [created_comment],
    }


@pytest.mark.anyio
async def test_like_post(
    created_post: dict, async_client: AsyncClient, logged_in_token: str
):
    response = await async_client.post(
        "/like",
        json={"post_id": created_post["id"]},
        headers={"Authorization": f"Bearer {logged_in_token}"},
    )

    assert response.status_code == 201

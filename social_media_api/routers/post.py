import logging
from enum import Enum
from typing import Annotated

import sqlalchemy
from fastapi import APIRouter, Depends, HTTPException, Request

from social_media_api.database import comment_table, database, like_table, post_table
from social_media_api.models.post import (
    Comment,
    Commentin,
    PostLike,
    PostLikeIn,
    UserPost,
    UserPostIn,
    UserPostWithComments,
    UserPostWithLikes,
)
from social_media_api.models.user import User
from social_media_api.security import get_user_by_token, oauth2_scheme

router = APIRouter()
logger = logging.getLogger(__name__)


class PostSorting(str, Enum):
    new = "new"
    old = "old"
    most_liked = "most_likes"


select_post_and_like = (
    sqlalchemy.select(post_table, sqlalchemy.func.count(like_table.c.id).label("likes"))
    .select_from(post_table.outerjoin(like_table))
    .group_by(post_table.c.id)
)


async def find_post(post_id: int):
    query = post_table.select().where(post_table.c.id == post_id)
    return await database.fetch_one(query)


@router.post("/post", response_model=UserPostWithLikes, status_code=201)
async def create_post(
    post: UserPostIn, current_user: Annotated[User, Depends(get_user_by_token)]
):

    logger.info("Creating posts")
    data = {**post.model_dump(), "user_id": current_user.id}
    query = post_table.insert().values(data)
    logger.debug(query)
    last_record_id = await database.execute(query)
    return {**data, "id": last_record_id, "likes": 0}


@router.get("/post", response_model=list[UserPostWithLikes])
async def get_all_posts(sorting: PostSorting = PostSorting.new):
    logger.info("getting all posts")

    match sorting:
        case PostSorting.new:
            query = select_post_and_like.order_by(post_table.c.id.desc())
        case PostSorting.old:
            query = select_post_and_like.order_by(post_table.c.id.asc())
        case PostSorting.most_liked:
            query = select_post_and_like.order_by(sqlalchemy.desc("likes"))

    logger.debug(query)

    return await database.fetch_all(query)


@router.post("/comment", response_model=Comment)
async def create_comment(
    comment: Commentin, current_user: Annotated[User, Depends(get_user_by_token)]
):

    post = await find_post(comment.post_id)
    if not post:
        raise HTTPException(status_code=404, detail="post not found")

    data = {**comment.model_dump(), "user_id": current_user.id}

    insert_query = comment_table.insert().values(data)
    last_record_id = await database.execute(insert_query)
    return {**data, "id": last_record_id}


@router.get("/all_comment")
async def get_all_comments():
    query = comment_table.select()
    return list(await database.fetch_all(query))


@router.get("/post/{post_id}/comment", response_model=list[Comment])
async def get_comment_on_post(post_id: int):
    logger.info("getting comment on posts")
    query = comment_table.select().where(comment_table.c.post_id == post_id)
    logger.error("getting comment ")
    return await database.fetch_all(query)


@router.get("/post/{post_id}", response_model=UserPostWithComments)
async def get_post_with_comments(post_id: int):
    logger.info("getting post with comments")

    query = select_post_and_like.where(post_table.c.id == post_id)

    logger.debug(query)

    post = await database.fetch_one(query=query)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    return {"post": post, "comments": await get_comment_on_post(post_id=post_id)}


@router.post("/like", response_model=PostLike, status_code=201)
async def like_post(
    like: PostLikeIn, current_user: Annotated[User, Depends(get_user_by_token)]
):
    logger.info("Post liking")

    post = find_post(like.post_id)
    if not post:
        raise HTTPException(status_code=401, detail="Post not found")

    current_user_id = current_user.id

    data = {**like.model_dump(), "user_id": current_user_id}
    query = like_table.insert().values(data)

    logger.debug(query)

    last_record_id = await database.execute(query=query)
    return {**data, "id": last_record_id}

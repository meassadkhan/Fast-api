from pydantic import BaseModel, ConfigDict


class UserPostIn(BaseModel):
    body: str


class UserPost(UserPostIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int

class UserPostWithLikes(UserPost):
    likes: int


class Commentin(BaseModel):
    body: str
    post_id: int


class Comment(Commentin):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int


class UserPostWithComments(BaseModel):
    post: UserPostWithLikes
    comments: list[Comment]


class PostLikeIn(BaseModel):
    post_id: int

class PostLike(PostLikeIn):
    id: int
    user_id: int


# {
#     "post" : {"id": 0, "body": "My body"},
#       "comments": [{"id": 0, "post_id" = 2,"body": "My comment" }],
# }

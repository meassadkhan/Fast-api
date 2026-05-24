from pydantic import BaseModel


class UserPostIn(BaseModel):
    body: str


class UserPost(UserPostIn):
    id: int


class Commentin(BaseModel):
    body: str
    post_id: int


class Comment(Commentin):
    id: int


class UserPostWithComments(BaseModel):
    post: UserPost
    comments: list[Comment]


# {
#     "post" : {"id": 0, "body": "My body"},
#       "comments": [{"id": 0, "post_id" = 2,"body": "My comment" }],
# }

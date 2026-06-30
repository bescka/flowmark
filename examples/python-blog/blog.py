from __future__ import annotations

from dataclasses import dataclass

from flowmark import flow, step


@dataclass(frozen=True)
class Post:
    post_id: str
    title: str
    body: str
    author_email: str
    published: bool = False


POSTS = {
    "draft-1": Post(
        post_id="draft-1",
        title="Executable flows",
        body="Mark the code path that matters.",
        author_email="writer@example.com",
    ),
}

SENT_EMAILS: list[str] = []


def load_draft_post(post_id: str) -> Post:
    return POSTS[post_id]


def check_post_is_publishable(post: Post) -> Post:
    if not post.title.strip():
        raise ValueError("Post needs a title before publishing")

    if not post.body.strip():
        raise ValueError("Post needs a body before publishing")

    return post


def publish_post(post: Post) -> Post:
    return Post(
        post_id=post.post_id,
        title=post.title,
        body=post.body,
        author_email=post.author_email,
        published=True,
    )


def notify_author(post: Post) -> str:
    message = f"{post.author_email}: published {post.title}"
    SENT_EMAILS.append(message)
    return message


@flow("publish blog post", level="core", tags=["content"])
def publish_blog_post(post_id: str) -> str:
    post = step("loads draft post", load_draft_post, level="support")(post_id)
    checked = step("checks post is publishable", check_post_is_publishable, level="core")(post)
    published = step("publishes post", publish_post, level="core")(checked)
    return step("notifies author", notify_author, level="support")(published)

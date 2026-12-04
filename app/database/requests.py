import os
from dotenv import load_dotenv
from typing import Any, Optional
from sqlalchemy import select, func, or_, and_

from app.database.models import Post, User
from app.database.models import async_session


load_dotenv()


async def set_post(channel_id: int, post_id: int, media_group_id: Optional[str]) -> Any:
    conditions = [and_(Post.channel_id == channel_id, Post.post_id == post_id)]
    if media_group_id is not None:
        conditions.append(Post.media_group_id == media_group_id)

    query = select(Post).where(or_(*conditions))
    async with async_session() as session:
        result = await session.execute(query)
        post = result.scalar()
        if post is not None:
            return None
        obj_post = Post(
            channel_id=channel_id,
            post_id=post_id,
            media_group_id=media_group_id
        )
        session.add(obj_post)
        await session.commit()


async def get_or_set_user(user_id: int) -> User:
    query = select(User).where(User.user_id == user_id).limit(1)
    async with async_session() as session:
        result = await session.execute(query)
        user = result.scalar()
        if user is not None:
            return user
        user_status = 100 if user_id == int(os.getenv('ADMIN_ID', 0)) else 1
        user_obj = User(
            user_id=user_id,
            status=user_status,
            respect=50,
            bananas=100
        )
        session.add(user_obj)
        await session.commit()
        await session.refresh(user_obj)
        return user_obj


async def update_user(user: User) -> None:
    if user.status != 100:
        if user.respect < 0 or user.bananas < -10:
            user.status = 0
        elif user.respect < 101:
            user.status = 1
        elif user.respect < 201:
            user.status = 2
        elif user.respect < 501:
            user.status = 3
        elif user.status < 1001:
            user.status = 4
        elif user.status > 1000:
            user.status = 5
    async with async_session() as session:
        await session.merge(user)
        await session.commit()


async def get_random_post() -> Post | None:
    query = select(Post).order_by(func.random()).limit(1)
    async with async_session() as session:
        result = await session.execute(query)
        return result.scalar()


async def is_post_exist(post_id: int) -> bool:
    query = select(Post.id).where(Post.post_id == post_id).limit(1)
    async with async_session() as session:
        result = await session.execute(query)
        return result.scalar() is not None


async def has_channel_posts(channel_id: int) -> bool:
    query = select(Post.id).where(Post.channel_id == channel_id).limit(1)
    async with async_session() as session:
        result = await session.execute(query)
        return result.scalar() is not None
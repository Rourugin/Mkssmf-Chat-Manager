import os
import asyncio
from dotenv import load_dotenv
from typing import Any, Optional
from collections import defaultdict
from sqlalchemy import select, func, or_, and_, delete

import app.utils.constants as consts
from app.database.models import async_session
from app.database.models import Post, User, ChessGame, Creditor


load_dotenv()
_join_locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)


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
        user_status = 100 if user_id == consts.ADMIN_ID else 1
        user_obj = User(
            user_id=user_id,
            chat_member=False,
            status=user_status,
            respect=50,
            bananas=100,
            available_letters=consts.DEFAULT_AVAILABLE_LETTERS
        )
        session.add(user_obj)
        await session.commit()
        await session.refresh(user_obj)
        return user_obj


async def get_all_users() -> list[User]:
    query = select(User)
    async with async_session() as session:
        result = await session.execute(query)
        return list(result.scalars().all())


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
        elif user.respect < 1001:
            user.status = 4
        elif user.respect >= 1001:
            user.status = 5
    user.respect = consts.clamp_int64(user.respect)
    user.bananas = consts.clamp_int64(user.bananas)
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


async def get_active_chess_game(user_id: int) -> ChessGame | None:
    query = select(ChessGame).where(and_(or_(ChessGame.creator_id == user_id, ChessGame.white_tg_id == user_id, ChessGame.black_tg_id == user_id), ChessGame.is_active == True)).limit(1)
    async with async_session() as session:
        result = await session.execute(query)
        return result.scalar()


async def create_chess_game(game_id: str, chat_id: int, creator_id: int, game_url: str) -> ChessGame:
    async with async_session() as session:
        obj_game = ChessGame(
            game_id=game_id,
            chat_id=chat_id,
            creator_id=creator_id,
            game_url=game_url,
            is_active=True
        )
        session.add(obj_game)
        await session.commit()
        await session.refresh(obj_game)
        return obj_game


async def get_chess_game(game_id: str) -> ChessGame | None:
    query = select(ChessGame).where(ChessGame.game_id == game_id).limit(1)
    async with async_session() as session:
        result = await session.execute(query)
        return result.scalar()


async def get_all_active_chess_games() -> list[ChessGame]:
    query = select(ChessGame).where(ChessGame.is_active == True)
    async with async_session() as session:
        result = await session.execute(query)
        return list(result.scalars().all())


async def join_chess_game(game_id: str, user_id: int) -> tuple[str, str | None, bool]:
    async with _join_locks[game_id]:
        async with async_session() as session:
            query = select(ChessGame).where(and_(ChessGame.game_id == game_id, ChessGame.is_active == True)).limit(1)
            result = await session.execute(query)
            game = result.scalar()
            if not game:
                return "not_found", None, False

            if game.white_tg_id == user_id:
                is_full = game.white_tg_id is not None and game.black_tg_id is not None
                return "already_in", "white", is_full

            if game.black_tg_id == user_id:
                is_full = game.white_tg_id is not None and game.black_tg_id is not None
                return "already_in", "black", is_full

            if game.white_tg_id is None:
                game.white_tg_id = user_id
                await session.commit()
                is_full = game.black_tg_id is not None
                return "joined", "white", is_full

            if game.black_tg_id is None:
                game.black_tg_id = user_id
                await session.commit()
                is_full = game.white_tg_id is not None
                return "joined", "black", is_full

        return "full", None, True


async def finish_chess_game(game_id: str) -> None:
    query = select(ChessGame).where(ChessGame.game_id == game_id)
    async with async_session() as session:
        result = await session.execute(query)
        game = result.scalar()
        if game:
            game.is_active = False
            await session.commit()


def _clamp(value: int, min_value: int, max_value: int) -> int:
    return max(min_value, min(max_value, value))


async def change_rep(user_id: int, value: int) -> None:
    user = await get_or_set_user(user_id)
    delta = _clamp(value, -100, 100)
    user.respect += delta
    await update_user(user)


async def change_bananas(user_id: int, value: int) -> None:
    user = await get_or_set_user(user_id)
    delta = _clamp(value, -10000, 10000)
    user.bananas = consts.clamp_int64(user.bananas + delta)
    await update_user(user)


async def get_or_create_credit(user_id: int, credit: int = 0, percent: int = 0, debt_free_term: int = 0) -> Creditor:
    query = select(Creditor).where(Creditor.user_id == user_id).limit(1)
    async with async_session() as session:
        result = await session.execute(query)
        creditor = result.scalar()
        if creditor is not None:
            return creditor
        creditor_obj = Creditor(
            user_id=user_id,
            debt=credit,
            percent=percent,
            debt_free_term=debt_free_term
        )
        session.add(creditor_obj)
        await session.commit()
        await session.refresh(creditor_obj)
        return creditor_obj


async def is_creditor(user_id: int) -> bool:
    query = select(Creditor).where(Creditor.user_id == user_id)
    async with async_session() as session:
        result = await session.execute(query)
        creditor = result.scalar()
        if creditor is not None:
            return True
        return False


async def update_credits(creditor: Creditor) -> None:
    async with async_session() as session:
        if creditor.debt <= 0:
            await session.execute(delete(Creditor).where(Creditor.id == creditor.id))
        elif creditor.debt > 0:
            creditor.debt = consts.clamp_int64(creditor.debt)
            await session.merge(creditor)
        await session.commit()


async def ensure_credit_bank(initial_debt: int = consts.BANK_INITIAL_DEBT) -> None:
    query = select(Creditor).where(Creditor.user_id == 0)
    async with async_session() as session:
        result = await session.execute(query)
        bank = result.scalar()
        if bank is not None:
            return
        bank_obj = Creditor(
            user_id=consts.BANK_USER_ID,
            debt=initial_debt,
            percent=0,
            debt_free_term=0
        )
        session.add(bank_obj)
        await session.commit()


async def get_or_change_bank(get: bool, bananas: int = 0) -> Creditor | None:
    query = select(Creditor).where(Creditor.user_id == 0)
    async with async_session() as session:
        result = await session.execute(query)
        bank = result.scalar()
        if get:
            return bank
        elif not get:
            bank.debt = consts.clamp_int64(bank.debt + bananas)
            session.add(bank)
            await session.commit()
            return

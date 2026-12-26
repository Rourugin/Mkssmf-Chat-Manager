import os
from dotenv import load_dotenv
from typing import Annotated, Optional
from sqlalchemy import BigInteger, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine


load_dotenv()
engine = create_async_engine(url=os.getenv('SQLALCHEMY_URL'))
async_session = async_sessionmaker(engine, expire_on_commit=False)


intpk = Annotated[int, mapped_column(primary_key=True)]
intun = Annotated[int, mapped_column(unique=True)]
strun = Annotated[Optional[str], mapped_column(unique=True)]

class Base(AsyncAttrs, DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'users'

    id: Mapped[intpk]
    user_id: Mapped[intun]
    chat_member: Mapped[bool]
    status: Mapped[int]
    respect: Mapped[int]
    bananas: Mapped[int]
    available_letters: Mapped[str]

class Post(Base):
    __tablename__ = 'posts'

    id: Mapped[intpk]
    channel_id: Mapped[int] = mapped_column(BigInteger)
    post_id: Mapped[int]
    media_group_id: Mapped[strun]

    __table_args__ = (
        UniqueConstraint('channel_id', 'post_id', name='uq_channel_post'),
    )


class ChessGame(Base):
    __tablename__ = 'chess_games'

    id: Mapped[intpk]
    game_id: Mapped[strun]
    chat_id: Mapped[int] = mapped_column(BigInteger)
    creator_id: Mapped[int] = mapped_column(BigInteger)
    game_url: Mapped[str]
    white_tg_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    black_tg_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    is_active: Mapped[bool] = mapped_column(default=True)


class Creditor(Base):
    __tablename__ = 'creditors'

    id: Mapped[intpk]
    user_id: Mapped[intun] = mapped_column(BigInteger)
    debt: Mapped[int]
    percent: Mapped[int]
    debt_free_term: Mapped[int]


async def async_main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
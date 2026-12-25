import os
import logging
import asyncio
import aiohttp
from typing import Any
from aiogram import Bot
from dotenv import load_dotenv

import app.database.requests as rq


load_dotenv()
LICHESS_TOKEN = os.getenv("LICHESS_TOKEN", "")

STATUS_REASON = {
    "checkmate": "мат",
    "resign": "сдача",
    "stalemate": "пат",
    "draw": "ничья по договорённости",
    "outoftime": "закончилось время",
    "cheat": "обнаружен читерство",
    "noStart": "игрок не сделал первый ход",
    "aborted": "партия отменена",
    "variantEnd": "конец варианта",
}


async def _auth_headers(extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = dict(extra or {})
    if LICHESS_TOKEN:
        headers["Authorization"] = f"Bearer {LICHESS_TOKEN}"
    return headers


async def create_open_game() -> tuple[str, str] | None:
    url = "https://lichess.org/api/challenge/open"
    payload = {
        "rated": "false",
        "color": "random",
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=payload, headers=await _auth_headers()) as resp:
                if resp.status not in (200, 201):
                    error_text = await resp.text()
                    logging.error(f"Lichess error {resp.status}: {error_text}")
                    return  None
                data = await resp.json()
    except Exception as e:
        logging.error(f"Ошибка при создании открытой партии на Lichess: {e}")
        return None

    game_id = data.get("id") or data.get("challenge", {}).get("id")
    game_url = data.get("url") or data.get("challenge", {}).get("url")
    if not game_id or not game_url:
        return None
    
    return game_id, game_url


async def fetch_game_status(game_id: str) -> dict[str, Any] | None:
    url = f"https://lichess.org/game/export/{game_id}"
    headers = await _auth_headers({"Accept": "application/json"})

    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as resp:
            if resp.status == 404:
                return None
            if resp.status != 200:
                print(f"Не удалось получить статус партии {game_id}: HTTP {resp.status}")
                return None
            return await resp.json()


def build_color_url(game_url: str, color: str) -> str:
    sep = "&" if "?" in game_url else "?"
    return f"{game_url}{sep}color={color}"


def _format_player_mention(tg_id: int | None, fallback_name: str) -> str:
    if tg_id is None:
        return fallback_name
    safe_name = fallback_name.replace("<", "&lt;").replace(">", "&gt;")
    return f"<a href='tg://user?id={tg_id}'>{safe_name}</a>"


async def give_resp(winner_id: int, loser_id: int) -> None:
    winner = await rq.get_or_set_user(winner_id)
    loser = await rq.get_or_set_user(loser_id)

    winner.respect += 50
    winner.bananas += 5000
    loser.respect -= 25
    loser.bananas -= 2500

    await rq.update_user(winner)
    await rq.update_user(loser)


async def format_game_finish_message(data: dict[str, Any], game_url: str) -> str:
    status = data.get("status", "")
    reason = STATUS_REASON.get(status, status or "неизвестно")

    if status in ("aborted", "noStart"):
        return (
            f"Партия <a href='{game_url}'>#{data.get('id', '')}</a> "
            f"отменена (<i>{reason}</i>)."
        )

    chess_game = await rq.get_chess_game(data.get("id", ""))
    players = data.get("players", {})
    white_name = players.get("white", {}).get("user", {}).get("name", "Anonimous (white)")
    black_name = players.get("black", {}).get("user", {}).get("name", "Anonimous (black)")

    white_tg_id = chess_game.white_tg_id if chess_game else None
    black_tg_id = chess_game.black_tg_id if chess_game else None

    white_mention = _format_player_mention(white_tg_id, white_name)
    black_mention = _format_player_mention(black_tg_id, black_name)
    winner = data.get("winner")

    if winner == "white":
        result_text = f"Победили <b>белые</b> ({white_mention}) против {black_mention}!"
        if white_tg_id is not None and black_tg_id is not None:
            await give_resp(chess_game.white_tg_id, chess_game.black_tg_id)
    elif winner == "black":
        result_text = f"Победили <b>чёрные</b> ({black_mention}) против {white_mention}!"
        if white_tg_id is not None and black_tg_id is not None:
            await give_resp(chess_game.black_tg_id, chess_game.white_tg_id)
    else:
        result_text = f"Партия между {white_mention} и {black_mention} завершилась вничью!"

    return (
        f"<b>Шахматная партия завершена!</b>\n\n"
        f"{result_text}\n"
        f"Причина: <i>{reason}</i>\n"
        f"<a href='{game_url}'>Посмотреть партию</a>"
    )


async def poll_finished_games(games: list[Any]) -> list[tuple[Any, str]]:
    finished: list[tuple[Any, str]] = []

    for game in games:
        data = await fetch_game_status(game.game_id)
        if not data:
            continue
        
        status = data.get("status")
        if status in ("created", "started"):
            continue

        finished.append((game, await format_game_finish_message(data, game.game_url)))
        await asyncio.sleep(0.5)

    return finished


async def watch_chess_games(bot: Bot, interval: int = 15) -> None:
    while True:
        try:
            active_games = await rq.get_all_active_chess_games()
            if active_games:
                finished = await poll_finished_games(active_games)
                for game, text in finished:
                    try:
                        await bot.send_message(chat_id=game.chat_id, text=text, parse_mode="HTML", disable_web_page_preview=True)
                    except Exception as e:
                        logging.error(f"Не удалось отправить результат партии {game.game_id}: {e}")
                    await rq.finish_chess_game(game.game_id)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logging.error(f"Ошибка в watch_chess_games: {e}")
        
        await asyncio.sleep(interval)

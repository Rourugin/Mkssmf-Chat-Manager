import json
import hmac
import hashlib
from pathlib import Path
from urllib.parse import parse_qsl
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Header, HTTPException

import app.utils.shop as sh
import app.database.requests as rq
import app.utils.constants as consts


app = FastAPI()
INDEX_PATH = Path(__file__).parent / "index.html"
SCRIPTS_DIR = Path(__file__).parent / "scripts"
SHOP_PATH = Path(__file__).parent / "shop.html"

app.mount("/scripts", StaticFiles(directory=SCRIPTS_DIR), name="scripts")


def verify_init_data(init_data: str) -> dict:
    if not init_data or not consts.BOT_TOKEN:
        raise HTTPException(status_code=401, detail="Missing initData or bot token")

    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        raise HTTPException(status_code=401, detail="No hash in initData")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(b"WebAppData", consts.BOT_TOKEN.encode(), hashlib.sha256).digest()
    calculated_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        raise HTTPException(status_code=401, detail="Invalid initData signature")
    
    user_raw = parsed.get("user")
    if not user_raw:
        raise HTTPException(status_code=401, detail="No user data in initData")

    return json.loads(user_raw)


@app.get("/")
async def index():
    return FileResponse(INDEX_PATH)


@app.get("/api/me")
async def get_me(x_telegram_init_data: str = Header(default="")):
    tg_user = verify_init_data(x_telegram_init_data)
    user = await rq.get_or_set_user(tg_user["id"])
    creditor = await rq.get_or_create_credit(user.user_id) if await rq.is_creditor(user.user_id) else None
    
    return {
        "id": user.id,
        "user_id": user.user_id,
        "bananas": user.bananas,
        "respect": user.respect,
        "status": user.status,
        "available_letters": user.available_letters,
        "has_debt": True if creditor is not None else False,
        "debt": creditor.debt if creditor is not None else 0,
        "percent": creditor.percent if creditor is not None else 0,
        "debt_free_term": creditor.debt_free_term if creditor is not None else 0,
    }


@app.get("/shop")
async def shop_page():
    return FileResponse(SHOP_PATH)

import json
import logging
import os
from typing import Dict, List
import redis.asyncio as redis
from pydantic import BaseModel

from shared.service_template import create_app

logger = logging.getLogger("cartservice")
app = create_app("cartservice")

REDIS_HOST = os.getenv("REDIS_HOST", "redis-cart")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

# In-memory fallback if Redis is unreachable
_fallback_cache: Dict[str, List[dict]] = {}
_redis_client = None


def get_redis():
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            decode_responses=True,
            socket_connect_timeout=2,
        )
    return _redis_client


class CartItem(BaseModel):
    product_id: str
    quantity: int = 1


class AddItemRequest(BaseModel):
    user_id: str
    item: CartItem


class Cart(BaseModel):
    user_id: str
    items: List[CartItem]


@app.post("/cart/items", response_model=Cart)
async def add_item(req: AddItemRequest):
    user_id = req.user_id
    item = req.item
    r = get_redis()
    try:
        raw = await r.get(f"cart:{user_id}")
        items = json.loads(raw) if raw else []
    except Exception as e:
        logger.warning(f"Redis unavailable, falling back to in-memory: {e}")
        items = _fallback_cache.get(user_id, [])

    # Update or append
    found = False
    for existing in items:
        if existing["product_id"] == item.product_id:
            existing["quantity"] += item.quantity
            found = True
            break
    if not found:
        items.append({"product_id": item.product_id, "quantity": item.quantity})

    try:
        await r.set(f"cart:{user_id}", json.dumps(items))
    except Exception:
        _fallback_cache[user_id] = items

    return Cart(user_id=user_id, items=[CartItem(**it) for it in items])


@app.get("/cart/{user_id}", response_model=Cart)
async def get_cart(user_id: str):
    r = get_redis()
    try:
        raw = await r.get(f"cart:{user_id}")
        items = json.loads(raw) if raw else []
    except Exception as e:
        logger.warning(f"Redis unavailable, falling back to in-memory: {e}")
        items = _fallback_cache.get(user_id, [])

    return Cart(user_id=user_id, items=[CartItem(**it) for it in items])


@app.delete("/cart/{user_id}")
async def empty_cart(user_id: str):
    r = get_redis()
    try:
        await r.delete(f"cart:{user_id}")
    except Exception:
        _fallback_cache.pop(user_id, None)
    return {"status": "cleared", "user_id": user_id}

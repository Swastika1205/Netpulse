import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.config import settings
from app.queue import EVENTS
from app.security import decode_access_token
import redis.asyncio as redis

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    token = websocket.query_params.get("token")
    try:
        decode_access_token(token or "")
    except ValueError:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    r = redis.from_url(settings.redis_url, decode_responses=True)
    pubsub = r.pubsub()
    await pubsub.subscribe(EVENTS)
    try:
        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1)
            if message and message.get("data"):
                await websocket.send_text(json.dumps(json.loads(message["data"])))
            await asyncio.sleep(0.1)
    except WebSocketDisconnect:
        pass
    finally:
        await pubsub.unsubscribe(EVENTS)
        await pubsub.aclose()
        await r.aclose()

import json
import redis.asyncio as redis
from app.config import settings

QUEUE = "netpulse:checks"
RESULTS = "netpulse:results"
EVENTS = "netpulse:events"


def client():
    return redis.from_url(settings.redis_url, decode_responses=True)


async def enqueue(job: dict) -> None:
    r = client()
    try:
        await r.lpush(QUEUE, json.dumps(job))
    finally:
        await r.aclose()


async def reserve_once(key: str, ttl: int = 120) -> bool:
    r = client()
    try:
        return bool(await r.set(f"netpulse:reservation:{key}", "1", nx=True, ex=ttl))
    finally:
        await r.aclose()


async def release_reservation(key: str) -> None:
    r = client()
    try:
        await r.delete(f"netpulse:reservation:{key}")
    finally:
        await r.aclose()


async def publish_event(event: dict) -> None:
    r = client()
    try:
        await r.publish(EVENTS, json.dumps(event))
        await r.lpush(RESULTS, json.dumps(event))
        await r.ltrim(RESULTS, 0, 499)
    finally:
        await r.aclose()

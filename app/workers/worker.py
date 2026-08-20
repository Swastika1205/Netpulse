import asyncio
import json
import redis.asyncio as redis
from app.config import settings
from app.db.database import SessionLocal, init_db
from app.monitoring.probe import probe
from app.services.check_processor import process_check

QUEUE = "netpulse:checks"


async def run_worker():
    await init_db()
    r = redis.from_url(settings.redis_url, decode_responses=True)
    try:
        while True:
            item = await r.brpop(QUEUE, timeout=5)
            if not item:
                continue
            _, raw = item
            job = json.loads(raw)
            try:
                result = await probe(job["url"], job.get("expected_status", 200))
                async with SessionLocal() as session:
                    await process_check(session, job, result)
            except Exception:
                # Reservation TTL is the final safety net if a worker crashes mid-job.
                continue
    finally:
        await r.aclose()


if __name__ == "__main__":
    asyncio.run(run_worker())

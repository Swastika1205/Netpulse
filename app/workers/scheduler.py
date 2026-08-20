import asyncio
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from app.config import settings
from app.db.database import SessionLocal, init_db
from app.db.models import Service
from app.queue import enqueue, reserve_once


async def run_scheduler():
    await init_db()
    while True:
        now = datetime.now(timezone.utc)
        async with SessionLocal() as session:
            services = (await session.scalars(select(Service).where(Service.next_check_at <= now))).all()
            for service in services:
                if await reserve_once(str(service.id)):
                    await enqueue({"service_id": service.id, "url": service.url, "expected_status": service.expected_status})
                    service.next_check_at = now + timedelta(seconds=service.interval_seconds)
            await session.commit()
        await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(run_scheduler())

from datetime import datetime, timezone
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.db.models import Check, Incident, Service
from app.incidents import IncidentStatus
from app.queue import publish_event, release_reservation


async def process_check(session: AsyncSession, job: dict, result: dict) -> None:
    service_id = int(job["service_id"])
    service = await session.get(Service, service_id)
    if not service:
        await release_reservation(str(service_id))
        return
    now = datetime.now(timezone.utc)
    check = Check(service_id=service_id, success=bool(result["success"]), status_code=result.get("status_code"),
                  latency_ms=result.get("latency_ms"), error=result.get("error"), checked_at=now)
    session.add(check)
    service.last_checked_at = now
    service.next_check_at = now
    if result["success"]:
        service.status = "UP"
    else:
        service.status = "DOWN"
    active = await session.scalar(select(Incident).where(Incident.service_id == service_id, Incident.status == IncidentStatus.OPEN).order_by(desc(Incident.opened_at)))
    if result["success"]:
        if active:
            active.status = IncidentStatus.RESOLVED
            active.resolved_at = now
            active.consecutive_failures = 0
    else:
        if active:
            active.consecutive_failures += 1
        else:
            # Track pre-open failures in a lightweight resolved row until threshold is reached.
            prior = await session.scalar(select(Incident).where(Incident.service_id == service_id).order_by(desc(Incident.opened_at)))
            failures = (prior.consecutive_failures if prior and prior.status == IncidentStatus.RESOLVED else 0) + 1
            if failures >= settings.incident_failure_threshold:
                active = Incident(service_id=service_id, status=IncidentStatus.OPEN, consecutive_failures=failures, opened_at=now)
                session.add(active)
            elif prior and prior.status == IncidentStatus.RESOLVED:
                prior.consecutive_failures = failures
            else:
                session.add(Incident(service_id=service_id, status=IncidentStatus.RESOLVED, consecutive_failures=failures, opened_at=now))
    await session.commit()
    await release_reservation(str(service_id))
    await publish_event({"type": "service_update", "service_id": service_id, "status": service.status,
                         "success": result["success"], "latency_ms": result.get("latency_ms"),
                         "checked_at": now.isoformat()})

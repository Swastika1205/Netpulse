from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import current_user, require_roles
from app.config import settings
from app.db.database import get_session
from app.db.models import Check, Incident, Service, User
from app.queue import enqueue, reserve_once
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api")


class RegisterPayload(BaseModel):
    email: str
    password: str = Field(min_length=8)


class LoginPayload(RegisterPayload):
    pass


class ServiceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    url: HttpUrl
    expected_status: int = Field(default=200, ge=100, le=599)
    interval_seconds: int = Field(default=30, ge=10, le=86400)


def service_json(s: Service) -> dict:
    return {"id": s.id, "name": s.name, "url": s.url, "expected_status": s.expected_status,
            "interval_seconds": s.interval_seconds, "status": s.status,
            "last_checked_at": s.last_checked_at.isoformat() if s.last_checked_at else None,
            "next_check_at": s.next_check_at.isoformat() if s.next_check_at else None,
            "created_at": s.created_at.isoformat()}


@router.post("/auth/register", status_code=201)
async def register(payload: RegisterPayload, session: AsyncSession = Depends(get_session)):
    email = payload.email.lower().strip()
    if await session.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(email=email, password_hash=hash_password(payload.password), role="admin")
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return {"access_token": create_access_token(str(user.id), user.role), "token_type": "bearer", "role": user.role}


@router.post("/auth/login")
async def login(payload: LoginPayload, session: AsyncSession = Depends(get_session)):
    user = await session.scalar(select(User).where(User.email == payload.email.lower().strip()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")
    return {"access_token": create_access_token(str(user.id), user.role), "token_type": "bearer", "role": user.role}


@router.get("/me")
async def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email, "role": user.role}


@router.get("/services")
async def list_services(_: User = Depends(current_user), session: AsyncSession = Depends(get_session)):
    services = (await session.scalars(select(Service).order_by(Service.id))).all()
    return [service_json(s) for s in services]


@router.post("/services", status_code=201)
async def create_service(payload: ServiceCreate, _: User = Depends(require_roles("admin", "operator")), session: AsyncSession = Depends(get_session)):
    now = datetime.now(timezone.utc)
    item = Service(name=payload.name, url=str(payload.url), expected_status=payload.expected_status,
                   interval_seconds=payload.interval_seconds, next_check_at=now)
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return service_json(item)


@router.post("/services/{service_id}/check")
async def trigger_check(service_id: int, _: User = Depends(require_roles("admin", "operator")), session: AsyncSession = Depends(get_session)):
    service = await session.get(Service, service_id)
    if not service:
        raise HTTPException(404, "Service not found")
    if not await reserve_once(str(service_id)):
        return {"queued": False, "reason": "duplicate_or_in_flight"}
    await enqueue({"service_id": service.id, "url": service.url, "expected_status": service.expected_status})
    return {"queued": True}


@router.get("/services/{service_id}/checks")
async def checks(service_id: int, _: User = Depends(current_user), session: AsyncSession = Depends(get_session)):
    rows = (await session.scalars(select(Check).where(Check.service_id == service_id).order_by(desc(Check.checked_at)).limit(50))).all()
    return [{"id": c.id, "success": c.success, "status_code": c.status_code, "latency_ms": c.latency_ms,
             "error": c.error, "checked_at": c.checked_at.isoformat()} for c in rows]


@router.get("/services/{service_id}/incidents")
async def incidents(service_id: int, _: User = Depends(current_user), session: AsyncSession = Depends(get_session)):
    rows = (await session.scalars(select(Incident).where(Incident.service_id == service_id).order_by(desc(Incident.opened_at)).limit(50))).all()
    return [{"id": i.id, "status": i.status, "consecutive_failures": i.consecutive_failures,
             "opened_at": i.opened_at.isoformat(), "resolved_at": i.resolved_at.isoformat() if i.resolved_at else None} for i in rows]


@router.delete("/services/{service_id}", status_code=204)
async def delete_service(service_id: int, _: User = Depends(require_roles("admin")), session: AsyncSession = Depends(get_session)):
    service = await session.get(Service, service_id)
    if not service:
        raise HTTPException(404, "Service not found")
    await session.delete(service)
    await session.commit()

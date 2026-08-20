from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import Counter, Gauge, generate_latest
from app.api.routes import router
from app.api.ws import router as ws_router
from app.db.database import init_db

REQUESTS = Counter("netpulse_api_requests_total", "Total API requests")
ACTIVE_INCIDENTS = Gauge("netpulse_active_incidents", "Currently open incidents")


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    yield


app = FastAPI(title="NetPulse", version="3.0.0", description="Distributed API monitoring platform", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(router)
app.include_router(ws_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "netpulse"}


@app.get("/ready")
def ready():
    return {"status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type="text/plain; version=0.0.4")

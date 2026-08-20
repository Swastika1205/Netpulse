# NetPulse 🚀

**Distributed API Monitoring, Incident Detection & Observability Platform**

NetPulse is a production-style monitoring platform built around asynchronous job execution, durable PostgreSQL state, Redis coordination, horizontally scalable workers, SSRF-safe HTTP probing, incident state management, JWT/RBAC, Prometheus metrics, and a real-time React dashboard.

## Architecture

```mermaid
flowchart LR
  C[React Dashboard] --> API[FastAPI API]
  API --> AUTH[JWT + RBAC]
  API --> PG[(PostgreSQL)]
  API --> R[Redis Queue + PubSub]
  SCH[Scheduler] --> PG
  SCH --> R
  R --> W1[Worker 1]
  R --> W2[Worker N]
  W1 --> P[SSRF-safe HTTP Probe]
  W2 --> P
  P --> CP[Check Processor]
  CP --> PG
  CP --> I[Incident State Machine]
  CP --> R
  R --> WS[WebSocket Events]
  WS --> C
  API --> M[Prometheus Metrics]
```

## What was upgraded

- **Durable persistence:** services, checks, incidents, users and scheduling state live in PostgreSQL via SQLAlchemy 2.
- **Real scheduler:** polls due services, atomically advances `next_check_at`, and enqueues jobs.
- **End-to-end worker pipeline:** Redis queue → SSRF-safe probe → PostgreSQL check → service state → incident state → Redis/WebSocket event.
- **Concurrency control:** Redis reservations prevent duplicate/in-flight checks; workers release reservations on completion and TTL provides crash recovery.
- **Authentication & RBAC:** JWT login/register with `admin`, `operator`, and `viewer` roles. Mutating operations require appropriate roles.
- **Incident lifecycle:** repeated failures open incidents; successful checks resolve active incidents.
- **Check history:** recent latency, status code and errors are persisted and exposed through API endpoints.
- **Real-time dashboard:** React/TypeScript UI consumes WebSocket events and supports manual checks.
- **Security:** HTTP(S)-only monitoring, DNS resolution checks, private/link-local/loopback protection, bounded timeouts, no automatic redirects, and response-size limits.
- **Observability:** Prometheus-compatible metrics endpoint and health/readiness endpoints.
- **Containerized stack:** API, scheduler, horizontally scalable workers, PostgreSQL, Redis and Nginx-served frontend.
- **Testing/CI:** pytest, coverage, Ruff and mypy are included.

## API

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/me`
- `GET /api/services`
- `POST /api/services`
- `POST /api/services/{id}/check`
- `GET /api/services/{id}/checks`
- `GET /api/services/{id}/incidents`
- `DELETE /api/services/{id}`
- `WS /ws?token=<jwt>`
- `GET /metrics`

## Running

```bash
cp .env.example .env
docker compose up --build
```

- Dashboard: `http://localhost:3000`
- API docs: `http://localhost:8000/docs`
- Metrics: `http://localhost:8000/metrics`

The first account registered becomes an `admin` account for the portfolio/demo environment.

## Testing

```bash
pip install -e ".[dev]"
ruff check .
mypy app
pytest --cov=app --cov-report=term-missing
```

## Design Decisions

### PostgreSQL for durable state
In-memory service dictionaries were removed. PostgreSQL now stores service configuration, scheduling timestamps, check history and incident lifecycle state so API restarts do not erase monitoring state.

### Redis for distributed coordination
Redis provides a lightweight queue, short-lived reservations and Pub/Sub events. Workers can be replicated without turning the API into a network-probe bottleneck.

### Scheduler vs worker
The scheduler decides **what is due**. Workers decide **how to execute the network check**. This separation allows worker count to scale independently.

### Idempotency and failure recovery
A service reservation is acquired before enqueueing a job. The worker releases it after processing. If a worker dies, the reservation expires automatically, preventing a permanently stuck service.

### Incident state
A service is marked DOWN on failed checks. Two consecutive failures open an incident by default; a successful check resolves the active incident. Check rows retain the evidence used to make those transitions.

### Security
Monitoring URLs are untrusted input. DNS resolution is performed before the request and private, loopback, link-local and special-purpose networks are rejected. Requests have strict timeouts, do not follow redirects, and enforce response-size limits.

## Scaling

Run more workers to increase probe throughput:

```bash
docker compose up --scale worker=4
```

For larger production environments, Redis Streams/Kafka, Kubernetes, distributed leases, Alembic migrations, OpenTelemetry tracing, dedicated secret management, and multi-region workers would be natural next steps.

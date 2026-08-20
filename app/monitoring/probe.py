import httpx
from app.config import settings
from app.security_ssrf import validate_target


async def probe(url: str, expected_status: int = 200) -> dict:
    validate_target(url)
    timeout = httpx.Timeout(settings.check_timeout_seconds)
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False,
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10)) as client:
            response = await client.get(url)
        body_size = len(response.content)
        latency = round(response.elapsed.total_seconds() * 1000, 2)
        if body_size > settings.max_response_bytes:
            return {"success": False, "status_code": response.status_code, "latency_ms": latency, "error": "response_too_large"}
        return {"success": response.status_code == expected_status, "status_code": response.status_code,
                "latency_ms": latency, "error": None if response.status_code == expected_status else "unexpected_status"}
    except Exception as exc:
        return {"success": False, "status_code": None, "latency_ms": None, "error": type(exc).__name__}

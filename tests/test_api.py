from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def register():
    r = client.post("/api/auth/register", json={"email":"test@example.com","password":"password123"})
    if r.status_code == 409:
        r = client.post("/api/auth/login", json={"email":"test@example.com","password":"password123"})
    return r


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_auth_and_service():
    token = register().json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    r = client.post("/api/services", headers=headers, json={"name":"Example","url":"https://example.com"})
    assert r.status_code == 201
    assert r.json()["url"] == "https://example.com"
    assert client.get("/api/services", headers=headers).status_code == 200


def test_missing_service():
    token = register().json()["access_token"]
    assert client.delete("/api/services/999999", headers={"Authorization": f"Bearer {token}"}).status_code == 404

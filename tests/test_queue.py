import pytest
from app.queue import reserve_once, release_reservation

@pytest.mark.asyncio
async def test_reservation_is_single_use(monkeypatch):
    class FakeRedis:
        def __init__(self): self.data=set()
        async def set(self,key,value,nx=True,ex=120):
            if key in self.data:return None
            self.data.add(key);return True
        async def delete(self,key): self.data.discard(key)
        async def aclose(self): pass
    fake=FakeRedis()
    monkeypatch.setattr("app.queue.client", lambda: fake)
    assert await reserve_once("x") is True
    assert await reserve_once("x") is False
    await release_reservation("x")
    assert await reserve_once("x") is True

import pytest
from app.monitoring.probe import probe

@pytest.mark.asyncio
async def test_unreachable_probe():
    result=await probe("http://127.0.0.1:1")
    assert result["success"] is False

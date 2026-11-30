"""基本 API 测试（ASGI，不占端口）。需可用的 MySQL/.env。"""
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from main import app


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert "status" in body["data"]
    assert "version" in body["data"]


@pytest.mark.asyncio
async def test_news_latest(client: AsyncClient):
    resp = await client.get("/api/news/latest")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert "items" in body["data"]


@pytest.mark.asyncio
async def test_news_paged(client: AsyncClient):
    resp = await client.get("/api/news", params={"page": 1, "page_size": 5})
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["page"] == 1


@pytest.mark.asyncio
async def test_news_dates(client: AsyncClient):
    resp = await client.get("/api/news/dates")
    assert resp.status_code == 200
    assert resp.json()["code"] == 0


@pytest.mark.asyncio
async def test_events_list(client: AsyncClient):
    resp = await client.get("/api/events", params={"page": 1, "page_size": 5})
    assert resp.status_code == 200
    assert resp.json()["code"] == 0


@pytest.mark.asyncio
async def test_invalid_date_returns_business_error(client: AsyncClient):
    """非法日期返回业务错误码 400，而不是 500。"""
    resp = await client.get("/api/events", params={"date": "dates"})
    assert resp.status_code == 200
    assert resp.json()["code"] == 400

    resp = await client.get("/api/news", params={"date": "2026-13-01"})
    assert resp.status_code == 200
    assert resp.json()["code"] == 400

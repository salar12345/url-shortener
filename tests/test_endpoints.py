import pytest
from httpx import AsyncClient
from httpx._transports.asgi import ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlmodel import SQLModel

from app.main import app
from app.db.session import get_session

DATABASE_URL = "sqlite+aiosqlite:///:memory:"
engine_test = create_async_engine(DATABASE_URL, connect_args={"check_same_thread": False}, echo=False)
AsyncSessionLocal = async_sessionmaker(engine_test, expire_on_commit=False)

# Override dependency
async def override_get_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session

app.dependency_overrides[get_session] = override_get_session

# -----------------------------
# FIXTURE TO CREATE TABLES
# -----------------------------
@pytest.fixture(scope="module", autouse=True)
async def prepare_database():
    async with engine_test.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield
    async with engine_test.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)

# -----------------------------
# ASGI CLIENT FIXTURE
# -----------------------------
@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

# -----------------------------
# TESTS
# -----------------------------
@pytest.mark.anyio
async def test_create_short_url(client: AsyncClient):
    response = await client.post("/shorten", params={"original_url": "https://example.com"})
    assert response.status_code == 200
    data = response.json()
    assert "short_url" in data   # <--- match the actual response key
    assert data["original_url"] == "https://example.com"

@pytest.mark.anyio
async def test_redirect_to_url(client: AsyncClient):
    response = await client.post("/shorten", params={"original_url": "https://example.com"})
    short_url = response.json()["short_url"]

    # Redirect test
    response = await client.get(f"/{short_url}", follow_redirects=False)
    assert response.status_code == 301
    assert response.headers["location"] == "https://example.com"

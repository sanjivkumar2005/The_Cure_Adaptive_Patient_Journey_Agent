"""
pytest fixtures for THE CURE backend tests.

Uses an in-memory SQLite database (via aiosqlite) so tests run without
a live PostgreSQL / Supabase instance.
"""

import os
import pytest
import pytest_asyncio
from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock

# Point to SQLite before any app import loads the config-driven engine
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("JWT_SECRET", "test_secret_key_for_pytest_only_minimum_32_chars")
os.environ.setdefault("JWT_ALGORITHM", "HS256")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
os.environ.setdefault("UPLOAD_DIR", "tests/uploads_tmp")
os.environ.setdefault("MAX_FILE_SIZE_MB", "10")
os.environ.setdefault("TESSERACT_CMD", "tesseract")
os.environ.setdefault("GROQ_API_KEY", "")
os.environ.setdefault("SUPABASE_URL", "http://localhost:54321")
os.environ.setdefault("SUPABASE_ANON_KEY", "")

from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.main import app
from app.database import get_db
from app.security.jwt import create_access_token

# ---------------------------------------------------------------------------
# In-memory SQLite engine – shared across the whole test session
# ---------------------------------------------------------------------------

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def create_tables():
    """Create all tables once for the test session."""
    async with test_engine.begin() as conn:
        # SQLite doesn't support JSONB or ARRAY — patch them first
        from sqlalchemy.dialects import sqlite
        from sqlalchemy import event

        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture()
async def db_session():
    """Yield a fresh AsyncSession backed by the in-memory SQLite DB."""
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture()
async def async_client(db_session: AsyncSession):
    """Return an AsyncClient wired to the FastAPI app with the test DB."""
    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client
    app.dependency_overrides.pop(get_db, None)


def _make_token(user_id: str, role: str) -> str:
    return create_access_token(
        {"sub": user_id, "role": role}, expires_delta=timedelta(hours=1)
    )


@pytest.fixture()
def auth_headers():
    """
    Factory fixture: auth_headers("patient") → {"Authorization": "Bearer <token>"}
    Uses a fixed fake UUID so tests can reference it predictably.
    """
    ids = {
        "patient": "00000000-0000-0000-0000-000000000001",
        "doctor": "00000000-0000-0000-0000-000000000002",
        "hospital_staff": "00000000-0000-0000-0000-000000000003",
        "insurance_staff": "00000000-0000-0000-0000-000000000004",
        "admin": "00000000-0000-0000-0000-000000000005",
    }

    def _headers(role: str) -> dict:
        uid = ids.get(role, "00000000-0000-0000-0000-000000000099")
        token = _make_token(uid, role)
        return {"Authorization": f"Bearer {token}"}

    return _headers


@pytest.fixture()
def mock_llm(monkeypatch):
    """Patch the LLM factory so agent tests don't need a real Groq key."""
    mock = MagicMock()
    mock.invoke = AsyncMock(return_value=MagicMock(content="mocked response"))
    try:
        monkeypatch.setattr("app.agents.llm.get_llm", lambda: mock)
    except (AttributeError, ModuleNotFoundError):
        pass  # agent module not yet present
    return mock

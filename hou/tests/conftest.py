import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.config import ModelConfig, Settings, get_settings
from app.database import configure, get_db, init_db, make_engine, make_session_factory
from app.main import create_app


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    from app import auth

    auth._RATE_BUCKET.clear()
    yield


@pytest.fixture
def settings():
    return Settings(
        llm_base_url="http://fake/v1",
        llm_api_key="sk-test",
        llm_models=[
            ModelConfig(id="chat", name="对话"),
            ModelConfig(id="reasoner", name="思考", reasoning=True),
        ],
        auth_username="admin",
        auth_password="pw123",
        jwt_secret="test-secret-0123456789abcdef0123456789abcdef",
        _env_file=None,
    )


@pytest_asyncio.fixture
async def engine():
    eng = make_engine("sqlite+aiosqlite://")
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def session_factory(engine):
    await init_db(engine)
    return make_session_factory(engine)


@pytest_asyncio.fixture
async def client(engine, settings, session_factory):
    configure(engine)
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings

    async def override_get_db():
        async with session_factory() as s:
            yield s

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture
def fake_upstream(monkeypatch):
    from tests.fakes import install_fake

    def _install(chunks=(), raise_exc=None, stream_exc=None):
        return install_fake(monkeypatch, chunks, raise_exc, stream_exc)

    return _install


@pytest_asyncio.fixture
async def auth_headers(client):
    r = await client.post(
        "/api/auth/login", json={"username": "admin", "password": "pw123"}
    )
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}
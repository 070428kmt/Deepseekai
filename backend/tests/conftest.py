import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.config import ModelConfig, Settings, get_settings
from app.database import configure, get_db, init_db, make_engine, make_session_factory
from app.main import create_app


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
        jwt_secret="test-secret",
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
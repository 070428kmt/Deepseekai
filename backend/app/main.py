from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.database import configure, init_db, make_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    engine = make_engine(settings.db_url)
    configure(engine)
    await init_db(engine)
    app.state.engine = engine
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    return FastAPI(title="AI 聊天助手", lifespan=lifespan)


app = create_app()
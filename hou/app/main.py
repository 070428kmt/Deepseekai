from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.database import configure, init_db, make_engine
from app.routers import auth as auth_router
from app.routers import chat as chat_router
from app.routers import conversations as conversations_router
from app.routers import models as models_router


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
    app = FastAPI(title="AI 聊天助手", lifespan=lifespan)
    app.include_router(auth_router.router)
    app.include_router(models_router.router)
    app.include_router(conversations_router.router)
    app.include_router(chat_router.router)
    return app


app = create_app()
from sqlalchemy import select

from app.config import Settings
from app.database import init_db, make_session_factory
from app.models import Conversation, Message


async def test_tables_created_and_fk_cascade(settings, engine):
    await init_db(engine)
    factory = make_session_factory(engine)
    async with factory() as s:
        c = Conversation(title="你好🤖", model="chat")
        s.add(c)
        await s.flush()
        s.add(Message(conversation_id=c.id, role="user", content="问题😀"))
        await s.commit()
        cid = c.id
    async with factory() as s:
        await s.delete(await s.get(Conversation, cid))
        await s.commit()
        assert (await s.execute(select(Message))).scalars().all() == []


def test_db_url_contains_utf8mb4(settings):
    assert settings.db_url.startswith("mysql+aiomysql://")
    assert "charset=utf8mb4" in settings.db_url


def test_llm_models_parsed_from_json(monkeypatch):
    monkeypatch.setenv(
        "LLM_MODELS",
        '[{"id":"m","name":"M","reasoning":true,"extra_body":{"enable_thinking":true}}]',
    )
    s = Settings(
        llm_base_url="x",
        llm_api_key="k",
        auth_username="u",
        auth_password="p",
        jwt_secret="s",
        _env_file=None,
    )
    assert s.llm_models[0].reasoning is True
    assert s.llm_models[0].extra_body == {"enable_thinking": True}
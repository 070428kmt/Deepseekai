import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.models import Conversation, Message
from app.services.chat_stream import regenerate_event_stream
from tests.fakes import FakeChunk, FakeDelta
from tests.test_chat import _events


async def _make_conversation(session_factory, assistant_status="done"):
    async with session_factory() as s:
        c = Conversation(title="t", model="chat")
        s.add(c)
        await s.flush()
        s.add(Message(conversation_id=c.id, role="user", content="q"))
        s.add(
            Message(
                conversation_id=c.id,
                role="assistant",
                content="旧回答",
                model="chat",
                status=assistant_status,
            )
        )
        await s.commit()
        return c.id


async def test_regenerate_replaces_last_assistant(settings, session_factory, fake_upstream):
    cid = await _make_conversation(session_factory)
    fake_upstream(chunks=[FakeChunk(FakeDelta(content="新回答"))])
    ev = _events(
        [f async for f in regenerate_event_stream(cid, "chat", settings, session_factory)]
    )
    assert ev[0][0] == "meta"
    assert ev[-1][0] == "done"
    async with session_factory() as s:
        user_id = (
            await s.execute(
                select(Message.id).where(
                    Message.conversation_id == cid, Message.role == "user"
                )
            )
        ).scalars().one()
        assert ev[0][1]["user_message_id"] == user_id
        rows = (
            await s.execute(
                select(Message).where(
                    Message.conversation_id == cid, Message.role == "assistant"
                )
            )
        ).scalars().all()
        assert len(rows) == 1
        assert rows[0].content == "新回答"
        assert rows[0].status == "done"


async def test_regenerate_no_user_messages_422(settings, session_factory):
    async with session_factory() as s:
        c = Conversation(title="t", model="chat")
        s.add(c)
        await s.commit()
        cid = c.id
    with pytest.raises(HTTPException) as ei:
        _ = [
            f
            async for f in regenerate_event_stream(cid, "chat", settings, session_factory)
        ]
    assert ei.value.status_code == 422


async def test_regenerate_unknown_conversation_404(client, auth_headers):
    r = await client.post(
        "/api/conversations/99999/regenerate",
        json={"model": "chat"},
        headers=auth_headers,
    )
    assert r.status_code == 404


async def test_regenerate_invalid_model_422(client, auth_headers, session_factory):
    cid = await _make_conversation(session_factory)
    r = await client.post(
        f"/api/conversations/{cid}/regenerate",
        json={"model": "nope"},
        headers=auth_headers,
    )
    assert r.status_code == 422


async def test_regenerate_after_stopped(settings, session_factory, fake_upstream):
    cid = await _make_conversation(session_factory, assistant_status="stopped")
    fake_upstream(chunks=[FakeChunk(FakeDelta(content="补全的回答"))])
    ev = _events(
        [f async for f in regenerate_event_stream(cid, "chat", settings, session_factory)]
    )
    assert ev[-1][0] == "done"
    async with session_factory() as s:
        rows = (
            await s.execute(
                select(Message).where(
                    Message.conversation_id == cid, Message.role == "assistant"
                )
            )
        ).scalars().all()
        assert len(rows) == 1
        assert rows[0].content == "补全的回答"
        assert rows[0].status == "done"
from datetime import datetime, timedelta

from sqlalchemy import select

from app.models import Conversation, Message


async def _make_conv(session_factory, title="会话", model="chat", updated_at=None):
    async with session_factory() as s:
        c = Conversation(title=title, model=model)
        if updated_at is not None:
            c.updated_at = updated_at
        s.add(c)
        await s.commit()
        return c.id


async def test_list_ordered_by_updated_desc(client, auth_headers, session_factory):
    now = datetime.now()
    old = await _make_conv(session_factory, "旧", updated_at=now - timedelta(hours=1))
    new = await _make_conv(session_factory, "新", updated_at=now)
    r = await client.get("/api/conversations", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert [c["id"] for c in body] == [new, old]
    assert set(body[0]) == {"id", "title", "model", "created_at", "updated_at"}


async def test_rename_ok_and_404(client, auth_headers, session_factory):
    cid = await _make_conv(session_factory)
    r = await client.patch(
        f"/api/conversations/{cid}", json={"title": "新标题"}, headers=auth_headers
    )
    assert r.status_code == 200
    assert r.json()["title"] == "新标题"
    r = await client.patch(
        "/api/conversations/99999", json={"title": "x"}, headers=auth_headers
    )
    assert r.status_code == 404


async def test_rename_whitespace_422(client, auth_headers, session_factory):
    cid = await _make_conv(session_factory)
    r = await client.patch(
        f"/api/conversations/{cid}", json={"title": "   "}, headers=auth_headers
    )
    assert r.status_code == 422


async def test_rename_256_chars_422(client, auth_headers, session_factory):
    cid = await _make_conv(session_factory)
    r = await client.patch(
        f"/api/conversations/{cid}", json={"title": "a" * 256}, headers=auth_headers
    )
    assert r.status_code == 422


async def test_delete_cascades(client, auth_headers, session_factory):
    cid = await _make_conv(session_factory)
    async with session_factory() as s:
        s.add(Message(conversation_id=cid, role="user", content="q"))
        s.add(Message(conversation_id=cid, role="assistant", content="a"))
        await s.commit()
    r = await client.delete(f"/api/conversations/{cid}", headers=auth_headers)
    assert r.status_code == 204
    async with session_factory() as s:
        rows = (
            await s.execute(select(Message).where(Message.conversation_id == cid))
        ).scalars().all()
        assert rows == []
    r = await client.delete(f"/api/conversations/{cid}", headers=auth_headers)
    assert r.status_code == 404


async def test_messages_asc_and_emoji_roundtrip(client, auth_headers, session_factory):
    cid = await _make_conv(session_factory)
    async with session_factory() as s:
        s.add(Message(conversation_id=cid, role="user", content="问题😀"))
        s.add(
            Message(
                conversation_id=cid,
                role="assistant",
                content="回答😀🎉",
                reasoning="思考🤔",
                model="reasoner",
                status="done",
            )
        )
        await s.commit()
    r = await client.get(f"/api/conversations/{cid}/messages", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert [m["role"] for m in body] == ["user", "assistant"]
    assert body[0]["id"] < body[1]["id"]
    assert body[0]["content"] == "问题😀"
    assert body[1]["content"] == "回答😀🎉"
    assert body[1]["reasoning"] == "思考🤔"
    assert body[1]["model"] == "reasoner"
    assert body[1]["status"] == "done"
    assert body[0]["reasoning"] is None


async def test_unknown_conversation_404(client, auth_headers):
    r = await client.get("/api/conversations/99999/messages", headers=auth_headers)
    assert r.status_code == 404


async def test_conversations_require_auth(client):
    assert (await client.get("/api/conversations")).status_code == 401
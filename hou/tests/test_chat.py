import json

from app.models import Conversation, Message
from app.schemas import ChatRequest
from app.services.chat_stream import ACTIVE_CONVERSATIONS, chat_event_stream
from tests.fakes import FakeChunk, FakeDelta


def _events(frames):
    out = []
    for f in frames:
        lines = f.strip().split("\n")
        event = lines[0].removeprefix("event: ")
        data = json.loads(lines[1].removeprefix("data: "))
        out.append((event, data))
    return out


async def _drain(payload, settings, session_factory):
    return _events([f async for f in chat_event_stream(payload, settings, session_factory)])


async def test_new_conversation_meta_and_title(settings, session_factory, fake_upstream):
    fake_upstream(chunks=[FakeChunk(FakeDelta(content="答"))])
    payload = ChatRequest(
        conversation_id=None, model="chat", content="  帮我写一个快速排序算法并解释复杂度  "
    )
    ev = await _drain(payload, settings, session_factory)
    assert ev[0][0] == "meta"
    cid = ev[0][1]["conversation_id"]
    assert ev[0][1]["user_message_id"] and ev[0][1]["assistant_message_id"]
    async with session_factory() as s:
        conv = await s.get(Conversation, cid)
        assert conv.title == "帮我写一个快速排序算法并解释复杂度"[:20]


async def test_event_order_and_persistence(settings, session_factory, fake_upstream):
    fake_upstream(
        chunks=[
            FakeChunk(FakeDelta(extra={"reasoning_content": "想1"})),
            FakeChunk(FakeDelta(extra={"reasoning_content": "想2"})),
            FakeChunk(FakeDelta(content="答1")),
            FakeChunk(FakeDelta(content="答2")),
        ]
    )
    payload = ChatRequest(conversation_id=None, model="reasoner", content="问题")
    ev = await _drain(payload, settings, session_factory)
    assert [e for e, _ in ev] == [
        "meta", "reasoning", "reasoning", "content", "content", "done"
    ]
    assert ev[-1][1] == {"finish_reason": "stop"}
    asst_id = ev[0][1]["assistant_message_id"]
    async with session_factory() as s:
        m = await s.get(Message, asst_id)
        assert m.content == "答1答2"
        assert m.reasoning == "想1想2"
        assert m.status == "done"
        assert m.model == "reasoner"


async def test_invalid_model_422(client, auth_headers):
    r = await client.post(
        "/api/chat",
        json={"conversation_id": None, "model": "nope", "content": "hi"},
        headers=auth_headers,
    )
    assert r.status_code == 422


async def test_empty_content_422(client, auth_headers):
    r = await client.post(
        "/api/chat",
        json={"conversation_id": None, "model": "chat", "content": "   "},
        headers=auth_headers,
    )
    assert r.status_code == 422


async def test_chat_requires_auth(client):
    r = await client.post(
        "/api/chat", json={"conversation_id": None, "model": "chat", "content": "hi"}
    )
    assert r.status_code == 401


async def test_upstream_error_partial_saved(settings, session_factory, fake_upstream):
    fake_upstream(
        chunks=[FakeChunk(FakeDelta(content="部分"))], stream_exc=RuntimeError("boom")
    )
    payload = ChatRequest(conversation_id=None, model="chat", content="问题")
    ev = await _drain(payload, settings, session_factory)
    assert ev[-1][0] == "error"
    asst_id = ev[0][1]["assistant_message_id"]
    async with session_factory() as s:
        m = await s.get(Message, asst_id)
        assert m.status == "error"
        assert m.content == "部分"


async def test_aclose_saves_stopped_and_closes_upstream(
    settings, session_factory, fake_upstream
):
    fake = fake_upstream(
        chunks=[
            FakeChunk(FakeDelta(content="a")),
            FakeChunk(FakeDelta(content="b")),
            FakeChunk(FakeDelta(content="c")),
        ]
    )
    payload = ChatRequest(conversation_id=None, model="chat", content="问题")
    gen = chat_event_stream(payload, settings, session_factory)
    meta = json.loads((await gen.__anext__()).strip().split("\n")[1].removeprefix("data: "))
    await gen.__anext__()  # content a
    await gen.__anext__()  # content b
    await gen.aclose()
    assert fake.chat.completions.stream.closed
    async with session_factory() as s:
        m = await s.get(Message, meta["assistant_message_id"])
        assert m.status == "stopped"
        assert m.content == "ab"
    assert meta["conversation_id"] not in ACTIVE_CONVERSATIONS


async def test_active_conversation_409(client, auth_headers, session_factory):
    async with session_factory() as s:
        c = Conversation(title="t", model="chat")
        s.add(c)
        await s.commit()
        cid = c.id
    ACTIVE_CONVERSATIONS.add(cid)
    try:
        r = await client.post(
            "/api/chat",
            json={"conversation_id": cid, "model": "chat", "content": "hi"},
            headers=auth_headers,
        )
        assert r.status_code == 409
    finally:
        ACTIVE_CONVERSATIONS.discard(cid)


async def test_context_capped_at_50(settings, session_factory, fake_upstream):
    async with session_factory() as s:
        c = Conversation(title="t", model="chat")
        s.add(c)
        await s.flush()
        for i in range(60):
            s.add(
                Message(
                    conversation_id=c.id,
                    role="user" if i % 2 == 0 else "assistant",
                    content=f"m{i}",
                    reasoning="不该出现在上下文" if i % 2 else None,
                )
            )
        await s.commit()
        cid = c.id
    fake = fake_upstream(chunks=[FakeChunk(FakeDelta(content="答"))])
    payload = ChatRequest(conversation_id=cid, model="chat", content="新问题")
    await _drain(payload, settings, session_factory)
    msgs = fake.chat.completions.calls[0]["messages"]
    assert len(msgs) == 50
    assert all(set(m) == {"role", "content"} for m in msgs)
    assert msgs[-1] == {"role": "user", "content": "新问题"}
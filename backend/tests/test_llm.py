import pytest

from app.config import ModelConfig
from app.services.llm import extract_reasoning, stream_llm
from tests.fakes import FakeChunk, FakeDelta, install_fake


async def _collect(gen):
    return [ev async for ev in gen]


async def test_content_only(settings, monkeypatch):
    fake = install_fake(
        monkeypatch,
        chunks=[FakeChunk(FakeDelta(content="你")), FakeChunk(FakeDelta(content="好"))],
    )
    events = await _collect(
        stream_llm([{"role": "user", "content": "hi"}], ModelConfig(id="chat", name="对话"), settings)
    )
    assert events == [
        {"type": "content", "delta": "你"},
        {"type": "content", "delta": "好"},
    ]
    call = fake.chat.completions.calls[0]
    assert call["model"] == "chat"
    assert call["stream"] is True
    assert "extra_body" not in call
    assert fake.chat.completions.stream.closed


@pytest.mark.parametrize("field", ["reasoning_content", "reasoning", "thinking"])
async def test_reasoning_field_variants(settings, monkeypatch, field):
    install_fake(
        monkeypatch,
        chunks=[
            FakeChunk(FakeDelta(extra={field: "想"})),
            FakeChunk(FakeDelta(content="答")),
        ],
    )
    events = await _collect(
        stream_llm([], ModelConfig(id="reasoner", name="思考", reasoning=True), settings)
    )
    assert events == [
        {"type": "reasoning", "delta": "想"},
        {"type": "content", "delta": "答"},
    ]


async def test_explicit_reasoning_field(settings, monkeypatch):
    install_fake(
        monkeypatch,
        chunks=[FakeChunk(FakeDelta(extra={"reasoning_content": "忽略", "thinking": "想"}))],
    )
    cfg = ModelConfig(id="m", name="M", reasoning=True, reasoning_field="thinking")
    events = await _collect(stream_llm([], cfg, settings))
    assert events == [{"type": "reasoning", "delta": "想"}]


async def test_empty_chunks_skipped(settings, monkeypatch):
    install_fake(
        monkeypatch,
        chunks=[
            FakeChunk(choices=[]),
            FakeChunk(delta=None),
            FakeChunk(FakeDelta(content="")),
            FakeChunk(FakeDelta(content="有效")),
            FakeChunk(FakeDelta()),
        ],
    )
    events = await _collect(stream_llm([], ModelConfig(id="chat", name="c"), settings))
    assert events == [{"type": "content", "delta": "有效"}]


async def test_extra_body_forwarded(settings, monkeypatch):
    fake = install_fake(monkeypatch, chunks=[FakeChunk(FakeDelta(content="x"))])
    cfg = ModelConfig(id="m", name="M", extra_body={"enable_thinking": True})
    await _collect(stream_llm([], cfg, settings))
    assert fake.chat.completions.calls[0]["extra_body"] == {"enable_thinking": True}


async def test_aclose_closes_upstream(settings, monkeypatch):
    fake = install_fake(
        monkeypatch,
        chunks=[FakeChunk(FakeDelta(content="a")), FakeChunk(FakeDelta(content="b"))],
    )
    gen = stream_llm([], ModelConfig(id="chat", name="c"), settings)
    assert await gen.__anext__() == {"type": "content", "delta": "a"}
    await gen.aclose()
    assert fake.chat.completions.stream.closed


def test_extract_reasoning_none():
    assert extract_reasoning(FakeDelta(), None) is None
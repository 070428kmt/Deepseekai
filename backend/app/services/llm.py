from collections.abc import AsyncIterator
from typing import Any

from openai import AsyncOpenAI

from app.config import ModelConfig, Settings

_REASONING_FIELDS = ("reasoning_content", "reasoning", "thinking")


def make_client(settings: Settings) -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        timeout=settings.llm_timeout,
    )


def extract_reasoning(delta: Any, field: str | None) -> str | None:
    candidates = (field,) if field else _REASONING_FIELDS
    extra = getattr(delta, "model_extra", None) or {}
    for name in candidates:
        v = getattr(delta, name, None)
        if not (isinstance(v, str) and v):
            v = extra.get(name)
        if isinstance(v, str) and v:
            return v
    return None


async def stream_llm(
    messages: list[dict[str, str]],
    model_cfg: ModelConfig,
    settings: Settings,
) -> AsyncIterator[dict[str, str]]:
    kwargs: dict[str, Any] = dict(model=model_cfg.id, messages=messages, stream=True)
    if model_cfg.extra_body:
        kwargs["extra_body"] = model_cfg.extra_body
    stream = await make_client(settings).chat.completions.create(**kwargs)
    try:
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta is None:
                continue
            reasoning = extract_reasoning(delta, model_cfg.reasoning_field)
            if reasoning:
                yield {"type": "reasoning", "delta": reasoning}
            content = getattr(delta, "content", None)
            if content:
                yield {"type": "content", "delta": content}
    finally:
        await stream.close()
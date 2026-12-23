import json
from collections.abc import AsyncIterator
from contextlib import aclosing
from datetime import datetime

from fastapi import HTTPException
from openai import AuthenticationError, PermissionDeniedError
from sqlalchemy import select

from app.config import Settings
from app.models import Conversation, Message
from app.schemas import ChatRequest
from app.services.llm import stream_llm

ACTIVE_CONVERSATIONS: set[int] = set()
_CONTEXT_LIMIT = 50


def sse_frame(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _run_stream(
    conversation_id: int,
    user_message_id: int,
    model: str,
    settings: Settings,
    session_factory,
) -> AsyncIterator[str]:
    async with session_factory() as db:
        assistant = Message(
            conversation_id=conversation_id,
            role="assistant",
            content="",
            model=model,
        )
        db.add(assistant)
        await db.commit()
        asst_id = assistant.id

    ACTIVE_CONVERSATIONS.add(conversation_id)
    reasoning_parts: list[str] = []
    content_parts: list[str] = []
    completed = False
    errored = False
    try:
        yield sse_frame(
            "meta",
            {
                "conversation_id": conversation_id,
                "user_message_id": user_message_id,
                "assistant_message_id": asst_id,
            },
        )
        async with session_factory() as db:
            rows = (
                await db.execute(
                    select(Message)
                    .where(
                        Message.conversation_id == conversation_id,
                        Message.id != asst_id,
                        Message.content != "",
                    )
                    .order_by(Message.id.desc())
                    .limit(_CONTEXT_LIMIT)
                )
            ).scalars().all()
        messages = [{"role": m.role, "content": m.content} for m in reversed(rows)]
        model_cfg = next(m for m in settings.llm_models if m.id == model)
        async with aclosing(stream_llm(messages, model_cfg, settings)) as upstream:
            async for ev in upstream:
                if ev["type"] == "reasoning":
                    reasoning_parts.append(ev["delta"])
                else:
                    content_parts.append(ev["delta"])
                yield sse_frame(ev["type"], {"delta": ev["delta"]})
        completed = True
        yield sse_frame("done", {"finish_reason": "stop"})
    except (AuthenticationError, PermissionDeniedError):
        errored = True
        yield sse_frame("error", {"message": "模型服务鉴权失败，请检查后端配置"})
    except Exception:
        errored = True
        yield sse_frame("error", {"message": "模型服务调用失败，请稍后重试"})
    finally:
        status = "done" if completed else ("error" if errored else "stopped")
        async with session_factory() as db:
            asst = await db.get(Message, asst_id)
            asst.content = "".join(content_parts)
            asst.reasoning = "".join(reasoning_parts) or None
            asst.status = status
            conv = await db.get(Conversation, conversation_id)
            conv.model = model
            conv.updated_at = datetime.now()
            await db.commit()
        ACTIVE_CONVERSATIONS.discard(conversation_id)


async def chat_event_stream(
    payload: ChatRequest, settings: Settings, session_factory
) -> AsyncIterator[str]:
    async with session_factory() as db:
        if payload.conversation_id is None:
            conv = Conversation(
                title=payload.content.strip()[:20], model=payload.model
            )
            db.add(conv)
            await db.flush()
        else:
            conv = await db.get(Conversation, payload.conversation_id)
            if conv is None:
                yield sse_frame("error", {"message": "会话不存在"})
                return
        user_msg = Message(
            conversation_id=conv.id, role="user", content=payload.content
        )
        db.add(user_msg)
        await db.commit()
        conv_id, user_id = conv.id, user_msg.id

    async with aclosing(
        _run_stream(conv_id, user_id, payload.model, settings, session_factory)
    ) as inner:
        async for frame in inner:
            yield frame


async def regenerate_event_stream(
    conversation_id: int, model: str, settings: Settings, session_factory
) -> AsyncIterator[str]:
    async with session_factory() as db:
        conv = await db.get(Conversation, conversation_id)
        if conv is None:
            raise HTTPException(status_code=404, detail="会话不存在")
        last = (
            await db.execute(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.id.desc())
                .limit(1)
            )
        ).scalars().first()
        if last is not None and last.role == "assistant":
            await db.delete(last)
        last_user = (
            await db.execute(
                select(Message)
                .where(
                    Message.conversation_id == conversation_id,
                    Message.role == "user",
                )
                .order_by(Message.id.desc())
                .limit(1)
            )
        ).scalars().first()
        if last_user is None:
            raise HTTPException(status_code=422, detail="会话没有可重新生成的提问")
        await db.commit()
        user_id = last_user.id

    async with aclosing(
        _run_stream(conversation_id, user_id, model, settings, session_factory)
    ) as inner:
        async for frame in inner:
            yield frame
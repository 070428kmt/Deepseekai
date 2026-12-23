import json
from collections.abc import AsyncIterator
from datetime import datetime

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
        assistant = Message(
            conversation_id=conv.id,
            role="assistant",
            content="",
            model=payload.model,
        )
        db.add(assistant)
        await db.commit()
        conv_id, user_id, asst_id = conv.id, user_msg.id, assistant.id

    ACTIVE_CONVERSATIONS.add(conv_id)
    reasoning_parts: list[str] = []
    content_parts: list[str] = []
    completed = False
    errored = False
    try:
        yield sse_frame(
            "meta",
            {
                "conversation_id": conv_id,
                "user_message_id": user_id,
                "assistant_message_id": asst_id,
            },
        )
        async with session_factory() as db:
            rows = (
                await db.execute(
                    select(Message)
                    .where(
                        Message.conversation_id == conv_id,
                        Message.id != asst_id,
                        Message.content != "",
                    )
                    .order_by(Message.id.desc())
                    .limit(_CONTEXT_LIMIT)
                )
            ).scalars().all()
        messages = [{"role": m.role, "content": m.content} for m in reversed(rows)]
        model_cfg = next(m for m in settings.llm_models if m.id == payload.model)
        async for ev in stream_llm(messages, model_cfg, settings):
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
            conv = await db.get(Conversation, conv_id)
            conv.model = payload.model
            conv.updated_at = datetime.now()
            await db.commit()
        ACTIVE_CONVERSATIONS.discard(conv_id)
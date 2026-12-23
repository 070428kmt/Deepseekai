from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.auth import get_current_user
from app.config import Settings, get_settings
from app.database import get_session_factory
from app.schemas import ChatRequest
from app.services.chat_stream import ACTIVE_CONVERSATIONS, chat_event_stream

router = APIRouter(prefix="/api", tags=["chat"], dependencies=[Depends(get_current_user)])


@router.post("/chat")
async def chat(body: ChatRequest, settings: Settings = Depends(get_settings)):
    if not body.content.strip() or len(body.content) > 32000:
        raise HTTPException(status_code=422, detail="消息不能为空且不超过 32000 字符")
    if body.model not in {m.id for m in settings.llm_models}:
        raise HTTPException(status_code=422, detail="模型不在配置列表中")
    if (
        body.conversation_id is not None
        and body.conversation_id in ACTIVE_CONVERSATIONS
    ):
        raise HTTPException(status_code=409, detail="该会话正在生成中")
    return StreamingResponse(
        chat_event_stream(body, settings, get_session_factory()),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
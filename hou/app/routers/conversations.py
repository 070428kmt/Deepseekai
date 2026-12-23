from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.database import get_db
from app.models import Conversation, Message
from app.schemas import ConversationOut, MessageOut, RenameRequest

router = APIRouter(
    prefix="/api/conversations",
    tags=["conversations"],
    dependencies=[Depends(get_current_user)],
)


async def _get_conv_or_404(db: AsyncSession, conversation_id: int) -> Conversation:
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    return conv


@router.get("", response_model=list[ConversationOut])
async def list_conversations(db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(Conversation).order_by(
                Conversation.updated_at.desc(), Conversation.id.desc()
            )
        )
    ).scalars().all()
    return rows


@router.patch("/{conversation_id}", response_model=ConversationOut)
async def rename_conversation(
    conversation_id: int,
    body: RenameRequest,
    db: AsyncSession = Depends(get_db),
):
    conv = await _get_conv_or_404(db, conversation_id)
    conv.title = body.title
    await db.commit()
    await db.refresh(conv)
    return conv


@router.delete("/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: int, db: AsyncSession = Depends(get_db)
):
    conv = await _get_conv_or_404(db, conversation_id)
    await db.delete(conv)
    await db.commit()
    return Response(status_code=204)


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
async def list_messages(conversation_id: int, db: AsyncSession = Depends(get_db)):
    await _get_conv_or_404(db, conversation_id)
    rows = (
        await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id.asc())
        )
    ).scalars().all()
    return rows
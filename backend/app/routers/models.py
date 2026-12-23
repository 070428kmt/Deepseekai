from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.config import Settings, get_settings
from app.schemas import ModelOut

router = APIRouter(prefix="/api", tags=["models"], dependencies=[Depends(get_current_user)])


@router.get("/models", response_model=list[ModelOut])
async def list_models(settings: Settings = Depends(get_settings)):
    return [
        ModelOut(id=m.id, name=m.name, reasoning=m.reasoning)
        for m in settings.llm_models
    ]
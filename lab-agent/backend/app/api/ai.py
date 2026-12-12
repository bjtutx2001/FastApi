from fastapi import APIRouter, Depends
from app.common.response import Response
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.ai import ChatRequest, ChatMessage
from app.services import ai_service

router = APIRouter(prefix='/ai',tags=['AI相关接口'])

@router.post("/chat",dependencies=[Depends(get_current_user)])
def chat(data: ChatRequest):
    content = ai_service.chat(data)
    return Response.success(data=ChatMessage(role="assistant", content=content))
from fastapi import APIRouter

from app.service.rag_service import RagService


router = APIRouter(prefix="/rag", tags=["rag"])


# Состояние RAG для индикатора на странице: {"state": "ready" | "off" | "unavailable", "detail": "..."}
@router.get("/status")
async def status():
    return await RagService().status()

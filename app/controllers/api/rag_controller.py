from fastapi import APIRouter, Depends

from app.service.rag_service import RagService
from app.service.settings_service import SettingsService, get_settings_service


router = APIRouter(prefix="/rag", tags=["rag"])


@router.get("/status")
async def status(service: SettingsService = Depends(get_settings_service)):
    profile = service.get_active_profile()
    rag = RagService(enabled=profile.use_rag)

    # base_error: почему RAG нельзя включить (null, если можно), известно и при выключенном RAG
    return {**await rag.status(), "base_error": rag.base_error()}

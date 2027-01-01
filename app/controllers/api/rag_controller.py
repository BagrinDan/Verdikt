from fastapi import APIRouter, Depends

from app.service.rag_service import RagService
from app.service.settings_service import SettingsService, get_settings_service


router = APIRouter(prefix="/rag", tags=["rag"])


@router.get("/status")
async def status(service: SettingsService = Depends(get_settings_service)):
    profile = service.get_active_profile()
    return await RagService(enabled=profile.use_rag).status()

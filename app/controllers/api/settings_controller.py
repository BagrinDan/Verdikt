import httpx

from fastapi import APIRouter, Depends, HTTPException
from app.models.domain.scan_profile import ScanProfile
from app.service.settings_service import SettingsService, get_settings_service


router = APIRouter(prefix="/api", tags=["settings"])


@router.get("/models")
async def get_models(service: SettingsService = Depends(get_settings_service)):
    return await service.list_models()

@router.get("/settings")
async def get_settings(service: SettingsService = Depends(get_settings_service)):
    return service.get_active_profile()

@router.put("/settings")
async def save_settings(profile: ScanProfile, service: SettingsService = Depends(get_settings_service)):
    try:
        return await service.save(profile)
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except (httpx.ConnectError, ConnectionError):
        raise HTTPException(status_code=503, detail="Ollama is not running...")


    

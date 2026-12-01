# Python Libs
import json
from fastapi import APIRouter, Depends
from loguru import logger
from fastapi.responses import StreamingResponse
import asyncio

# Dependency
from app.service.interface.code_scan_interface import CodeQlScanInterface
from app.service.codeql_scan_service import CodeQlScanService
from app.models.requests.scan_request import ScanRequest
from app.pipeline.orchestrator import ScanOrchestrator
from app.pipeline.detector import Detector
from app.service.ollama_service import OllamaService
# TEST
from app.config.settings import settings


router = APIRouter(prefix="/static_analyze", tags=["analyze_via_codeql"])


def get_orchestrator() -> ScanOrchestrator:
    return ScanOrchestrator(
        codeql=CodeQlScanService(),
        detector=Detector(OllamaService(host=settings.ollama_url), settings.default_detector_model),
    )


# Main scan method
@router.post("/scaning")
async def start_scan(payload: ScanRequest,
                     orchestrator: ScanOrchestrator = Depends(get_orchestrator)):   
    async def stream():
        async for event in orchestrator.run(payload):
            print("[LOGSS]" + event.model_dump_json() + "\n")
            yield event.model_dump_json() + "\n"
    
    return StreamingResponse(stream(), media_type="application/x-ndjson")
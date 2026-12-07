# Python Libs
from fastapi import APIRouter, Depends
from loguru import logger
from fastapi.responses import StreamingResponse

# Dependency
from app.models.requests.scan_request import ScanRequest
from app.pipeline.orchestrator import ScanOrchestrator


router = APIRouter(prefix="/static_analyze", tags=["analyze_via_codeql"])


# Main scan method
@router.post("/scaning")
async def start_scan(payload: ScanRequest,
                     orchestrator: ScanOrchestrator = Depends(ScanOrchestrator.create)):   
    async def stream():
        async for event in orchestrator.run(payload):
            
            logger.info("[ScanController | INFO]" + event.model_dump_json() + "\n")
            
            yield event.model_dump_json() + "\n"
    
    return StreamingResponse(stream(), media_type="application/x-ndjson")
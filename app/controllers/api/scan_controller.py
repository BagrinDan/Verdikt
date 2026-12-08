# Python Libs
from fastapi import APIRouter, Depends
from loguru import logger
from fastapi.responses import StreamingResponse

# Dependency
from app.models.requests.scan_request import ScanRequest
from app.pipeline.orchestrator import ScanOrchestrator
from app.helper.git_branch_check import resolve_branch


router = APIRouter(prefix="/static_analyze", tags=["analyze_via_codeql"])


# Main scan method
@router.post("/scaning")
async def start_scan(payload: ScanRequest,
                     orchestrator: ScanOrchestrator = Depends(ScanOrchestrator.create)):   
    # Неверный бранч -> исключение до начала потока -> обработчик в main.py отдаёт 404
    payload.branch = await resolve_branch(payload.repo_url, payload.branch)

    async def stream():
        async for event in orchestrator.run(payload):
            
            logger.info("[ScanController | INFO]" + event.model_dump_json() + "\n")
            
            yield event.model_dump_json() + "\n"
    
    return StreamingResponse(stream(), media_type="application/x-ndjson")
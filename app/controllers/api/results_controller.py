from fastapi import APIRouter, HTTPException
from uuid import UUID

from app.service.results_store import load_findings
from app.helper.finding_view import to_view

router = APIRouter(prefix="/api", tags=["results"])



@router.get("/results/{scan_id}")
async def get_results(scan_id: UUID):
    findings = load_findings(str(scan_id))

    if findings is None:
        raise HTTPException(status_code=404, detail="Scan not found") 

    views = []

    for findig in findings:
        views.append(to_view(findig))

    return views
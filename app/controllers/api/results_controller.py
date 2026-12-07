from fastapi import APIRouter, HTTPException
from uuid import UUID

from app.service.results_store import load_findings
from app.helper.finding_view import to_row, to_detail
from app.models.responses.findings import FindingRow, FindingDetail

router = APIRouter(prefix="/api", tags=["results"])


@router.get("/results/{scan_id}", response_model=list[FindingRow])
async def get_results(scan_id: UUID):
    findings = load_findings(str(scan_id))

    if findings is None:
        raise HTTPException(status_code=404, detail="Scan not found")

    return [to_row(f) for f in findings]


@router.get("/results/{scan_id}/{finding_id:path}", response_model=FindingDetail)
async def get_finding(scan_id: UUID, finding_id: str):
    findings = load_findings(str(scan_id))

    if findings is None:
        raise HTTPException(status_code=404, detail="Scan not found")

    for f in findings:
        if f.path.finding_id == finding_id:
            return to_detail(f)

    raise HTTPException(status_code=404, detail="Finding not found")

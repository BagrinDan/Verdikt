from pathlib import Path

from loguru import logger
from pydantic import TypeAdapter

from app.models.domain.finding import Finding

# data/ уже в .gitignore: найденный код не попадает в репозиторий
RESULTS_DIR = Path("data/results")

_adapter = TypeAdapter(list[Finding])


def load_findings(scan_id: str) -> list[Finding] | None:
    file = RESULTS_DIR / scan_id / "findings.json"

    if not file.exists():
        return None 

    return _adapter.validate_json(file.read_bytes())



def save_findings(scan_id: str, findings: list[Finding]) -> Path:
    file = RESULTS_DIR / scan_id / "findings.json"
    file.parent.mkdir(parents=True, exist_ok=True)

    tmp = file.with_suffix(".tmp")
    tmp.write_bytes(_adapter.dump_json(findings, indent=2))
    tmp.replace(file)

    logger.info(f"[INFO | ResultsStore] Saved {len(findings)} findings: {file}")
    return file

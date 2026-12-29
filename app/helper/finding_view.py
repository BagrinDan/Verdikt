from app.helper.render_alert import render_alert
from llm.models.verdict import Verdict
from app.models.domain.finding import Finding
from llm.models.llm_metrics import LlmMetrics
from app.models.responses.findings import FindingRow, FindingDetail, ComponentStats, ChunkView


def to_row(finding: Finding) -> FindingRow:
    """Finding (формат хранения) -> строка списка."""
    path, detector = finding.path, finding.detector
    return FindingRow(
        id=path.finding_id,
        verdict=detector.verdict.value,
        confidence=_confidence_label(detector.verdict, detector.confidence),
        rule=path.rule_id,
        file=f"{path.sink.file_path}:{path.sink.start_line}",
        why=detector.reasoning.strip(),
    )


def to_detail(finding: Finding) -> FindingDetail:
    """Finding -> строка списка + детали для панели."""
    advice = finding.advice
    return FindingDetail(
        **to_row(finding).model_dump(),
        cwe=", ".join(finding.path.cwe_tags),
        advice=advice.advice if advice else "",
        code=render_alert(finding.path),
        stats=ComponentStats(
            detector=_metrics_text(finding.detector.metrics),
            advisor=_metrics_text(advice.metrics) if advice else "",
        ),
        chunks=[ChunkView(**c.model_dump()) for c in finding.chunks],
    )


def _confidence_label(verdict: Verdict, p_real: float | None) -> str | None:
    """p_real - вероятность, что уязвимость настоящая; для ложного срабатывания берём 1 - p."""
    if verdict == Verdict.UNKNOWN or p_real is None:
        return None

    p = p_real if verdict == Verdict.REAL else 1 - p_real

    if p >= 0.85:
        return "high"

    if p >= 0.65:
        return "medium"

    return "low"


def _metrics_text(m: LlmMetrics) -> str:
    return f"{m.duration_s} s, {m.tokens_in} tokens in / {m.tokens_out} out"

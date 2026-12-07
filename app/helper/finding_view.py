from app.helper.render_alert import render_alert
from app.models.domain.enums import Verdict
from app.models.domain.finding import Finding
from app.models.domain.llm_metrics_base import LlmMetrics
from app.models.responses.finding_view import FindingView


def to_view(finding: Finding) -> FindingView:
    """Finding (формат хранения) -> плоский объект для results.js."""
    path, detector, advice = finding.path, finding.detector, finding.advice
    verdict = detector.verdict
    explanation = detector.reasoning.strip()

    # TODO: Builder?
    return FindingView(
        id=path.finding_id,
        verdict=verdict.value,
        confidence=_confidence_label(verdict, detector.confidence),
        rule=path.rule_id,
        file=f"{path.sink.file_path}:{path.sink.start_line}",
        cwe=", ".join(path.cwe_tags),
        why=explanation,
        reason=explanation,
        advice=advice.advice if advice else "",
        code=render_alert(path),
        salieri=_metrics_text(detector.metrics),
        amadeus=_metrics_text(advice.metrics) if advice else "",
    )


def _confidence_label(verdict: Verdict, p_real: float) -> str:
    """p_real - вероятность, что уязвимость настоящая; для ложного срабатывания берём 1 - p."""
    if verdict == Verdict.UNKNOWN:
        return None
    
    p = p_real if verdict == Verdict.REAL else 1 - p_real
    
    if p >= 0.85:
        return "high"
    
    if p >= 0.65:
        return "medium"
    
    return "low"


def _metrics_text(m: LlmMetrics) -> str:
    return f"{m.duration_s} s, {m.tokens_in} tokens in / {m.tokens_out} out"

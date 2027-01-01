import asyncio
from typing import AsyncIterator
from loguru import logger

from app.models.domain.progress_event import ProgressEvent
from app.models.requests.scan_request import ScanRequest
from app.models.domain.enums import Step
from app.models.responses.codeql_scan_result import CodeQlScanResult
from app.models.domain.taint_path import TaintPath
from app.pipeline.sarif_parser import SarifParser
from app.service.codeql_scan_service import CodeQlScanService
from app.service.interface.code_scan_interface import CodeQlScanInterface
from app.service.rag_service import RagService
from llm.detector import Detector
from llm.advisor import Advisor
from llm.ollama_client import OllamaClient
from llm.models.verdict import Verdict
from app.helper.render_alert import render_alert
from app.service.settings_service import SettingsService
from app.config.settings import settings
from app.models.domain.finding import Finding
from app.service.results_store import save_findings


# Оркестратор который собирает все этапы в месте с целью выполнить работу
# и вернуть поэтапную информацию 

class ScanOrchestrator:
    def __init__(
            self, 
            codeql: CodeQlScanInterface,
            detector: Detector,
            advisor: Advisor,
            rag: RagService | None = None       
    ):
        self.codeql = codeql
        self.detector = detector
        self.initial_context_lines = 5
        self.max_flow_per_result = 5
        self.advisor = advisor
        self.rag = rag or RagService(enabled=True)


    async def run(self, payload: ScanRequest) -> AsyncIterator[ProgressEvent]:
        step = Step.CODEQL
        try:
            # ---------
            # 1. CodeQL
            # ---------
            yield ProgressEvent.active(step, "Cloning repo and analyzing")
            scan = await self.codeql.run_full_scan(payload)
            yield ProgressEvent.completed(step, f"SARIF: {scan.sarif_path.name}")

            # ----------------------------------
            # 1.1 Объядинение SARIF и исходников 
            # ----------------------------------
            yield ProgressEvent.active(step, "Resolving SARIF")
            paths = await self._build_taint_paths(scan)
            yield ProgressEvent.completed(step, f"Total of paths: {len(paths)}")

            # ---------------------
            # 2. Детектор (Salieri)
            # ---------------------
            step = Step.SALIERI
            
            findings: list[Finding] = []

            async for event in self._run_salieri(scan, paths, findings):
                yield event

            # ----------------------------------------------------------------------
            # 3. Советы (Amadeus): ложные срабатывания пропускаем, UNKNOWN оставляем
            # ----------------------------------------------------------------------
            step = Step.AMADEUS
            
            async for event in self._run_amadeus(scan, findings):
                yield event

        except Exception as e:
            logger.exception("[ERROR | orchestrator] scan failed at step={}", step)
            yield ProgressEvent.error(step, str(e))


    async def _run_salieri(self, scan: CodeQlScanResult, paths: list[TaintPath],
                           findings: list[Finding]) -> AsyncIterator[ProgressEvent]:
        step = Step.SALIERI
        selected = paths[:10]
        total = len(selected)
        logger.info(f"[INFO | Orchestrator] Detector: {self.detector.model}, alerts: {total}")

        for i, path in enumerate(selected, 1):
            yield ProgressEvent.active(step, f"Alert {i} of {total}", current=i, total=total)
            finding = await self._detect(path)
            if finding:
                findings.append(finding)

        if selected and not findings:
            raise RuntimeError("Detector failed on every alert, check Ollama and the detector model")

        save_findings(scan.scan_id, findings)      # вердикты сохранены, даже если Advisor упадёт
        yield ProgressEvent.completed(step, f"Checked {len(findings)} of {total}")


    async def _run_amadeus(self, scan: CodeQlScanResult,
                           findings: list[Finding]) -> AsyncIterator[ProgressEvent]:
        step = Step.AMADEUS
        suspicious = [f for f in findings if f.detector.verdict != Verdict.FALSE_POSITIVE]
        total = len(suspicious)

        rag_on = await self.rag.is_ready()
        logger.info(f"[INFO | Orchestrator] Advisor: {self.advisor.model}, alerts: {total}, "
                    f"RAG: {'on' if rag_on else 'off'}")

        for i, finding in enumerate(suspicious, 1):
            yield ProgressEvent.active(step, f"Advice {i} of {total}", current=i, total=total, rag=rag_on)
            await self._advise(finding, rag_on)

        advised = sum(f.advice is not None for f in suspicious)
        if suspicious and not advised:
            raise RuntimeError("Advisor failed on every alert, check Ollama and the advisor model")

        save_findings(scan.scan_id, findings)
        yield ProgressEvent.completed(step, f"Advice ready: {advised} of {total}", scan_id=str(scan.scan_id))


    # Один алерт -> Finding с вердиктом детектора; при сбое None, остальные алерты идут дальше
    async def _detect(self, path: TaintPath) -> Finding | None:
        try:
            result = await self.detector.detect(render_alert(path))
        except Exception:
            logger.exception("[ERROR | Orchestrator] detector failed on {}", path.finding_id)
            return None
        return Finding(path=path, detector=result)


    # Совет для одного Finding (с материалом RAG, если он включён); при сбое advice остаётся None
    async def _advise(self, finding: Finding, rag_on: bool) -> None:
        try:
            material, finding.chunks = await self.rag.material(finding.path) if rag_on else ("", [])
            finding.advice = await self.advisor.advise(render_alert(finding.path), finding.detector,
                                                       material=material,
                                                       alert_id=finding.path.finding_id)
        except Exception:
            logger.exception("[ERROR | Orchestrator] advisor failed on {}", finding.path.finding_id)


    async def _build_taint_paths(self, scan: CodeQlScanResult) -> list[TaintPath]:
        parser = SarifParser(source_dir=scan.source_dir,
                             context_lines=self.initial_context_lines,
                             max_flows_per_result=self.max_flow_per_result)
        return await asyncio.to_thread(parser.parse, scan.sarif_path)


    @classmethod
    def create(cls) -> "ScanOrchestrator":
        profile = SettingsService().get_active_profile()
        client = OllamaClient(host=settings.ollama_url)

        return cls(
            codeql=CodeQlScanService(),
            detector=Detector(client, profile.detector_model),
            advisor=Advisor(client, profile.advisor_model),
            rag=RagService(enabled=profile.use_rag),
        )

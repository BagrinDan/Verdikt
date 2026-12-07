from loguru import logger

from app.helper.prompts import advisor_prompts
from app.helper.render_alert import render_alert
from app.models.domain.taint_path import TaintPath
from app.models.responses.advisor_result import AdvisorResult
from app.models.responses.detector_result import DetectorResult
from app.service.interface.llm_interface import LlmInterface

# TODO: Merge TaintPath & DetectionResult

class Advisor:
    def __init__(
            self, 
            client: LlmInterface, 
            model: str, 
            max_tokens: int = 400 # TODO: CHANGE ME
    ):
        self.client = client
        self.model = model
        self.max_tokens = max_tokens


    async def advise(self, 
                     path: TaintPath, 
                     result: DetectorResult, 
                     material: str = "") -> AdvisorResult:
        history = [
            {"role": "system", "content": advisor_prompts.system_prompt()},
            {"role": "user", "content": advisor_prompts.user_prompt().format(
                alert=render_alert(path),
                verdict=result.verdict.value,
                reasoning=result.reasoning,
                material=material or "No reference material.",
            )},
        ]

        logger.info(f"[INFO | Advisor] {path.finding_id}: asking {self.model} "
                    f"(verdict={result.verdict.value}, material={len(material)} chars)")

        # Получаем ответ от модели
        reply = await self.client.chat(self.model, history, self.max_tokens)

        logger.info(f"[INFO | Advisor] {path.finding_id}: {reply.metrics.tokens_in} in / "
                    f"{reply.metrics.tokens_out} out, {reply.metrics.duration_s} s")

        if not reply.text:
            logger.warning(f"[WARN | Advisor] {path.finding_id}: empty answer from {self.model}")
        elif reply.metrics.tokens_out >= self.max_tokens:
            logger.warning(f"[WARN | Advisor] {path.finding_id}: answer reached "
                           f"max_tokens={self.max_tokens}, probably cut off")

        return AdvisorResult(
            advice=reply.text,
            metrics=reply.metrics
        )
from loguru import logger

from llm.prompts import load
from llm.models.advisor_result import AdvisorResult
from llm.models.detector_result import DetectorResult
from llm.client import LlmClient



class Advisor:
    def __init__(
            self, 
            client: LlmClient, 
            model: str, 
            max_tokens: int = 400 # TODO: CHANGE ME
    ):
        self.client = client
        self.model = model
        self.max_tokens = max_tokens


    async def advise(self, 
                     alert_text: str,
                     result: DetectorResult,
                     material: str = "",
                     alert_id: str = "") -> AdvisorResult:
        history = [
            {"role": "system", "content": load("advisor_system")},
            {"role": "user", "content": load("advisor_user").format(
                alert=alert_text,
                verdict=result.verdict.value,
                reasoning=result.reasoning,
                material=material or "No reference material.",
            )},
        ]

        logger.info(f"[INFO | Advisor] {alert_id}: asking {self.model} "
                    f"(verdict={result.verdict.value}, material={len(material)} chars)")

        # Получаем ответ от модели
        reply = await self.client.chat(self.model, history, self.max_tokens)

        logger.info(f"[INFO | Advisor] {alert_id}: {reply.metrics.tokens_in} in / "
                    f"{reply.metrics.tokens_out} out, {reply.metrics.duration_s} s")

        if not reply.text:
            logger.warning(f"[WARN | Advisor] {alert_id}: empty answer from {self.model}")
        elif reply.metrics.tokens_out >= self.max_tokens:
            logger.warning(f"[WARN | Advisor] {alert_id}: answer reached "
                           f"max_tokens={self.max_tokens}, probably cut off")

        return AdvisorResult(
            advice=reply.text,
            metrics=reply.metrics
        )
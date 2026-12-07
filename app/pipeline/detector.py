
import math

from app.models.domain.llm_metrics_base import LlmMetrics
from app.models.domain.taint_path import TaintPath
from app.models.responses.llm_reply import LlmReply
from app.service.interface.llm_interface import LlmInterface
from app.models.domain.enums import Verdict
from app.models.responses.detector_result import DetectorResult
from app.helper.render_alert import render_alert
from app.helper.prompts import detector_prompts


class Detector:
    def __init__(
            self,
            client: LlmInterface,
            model: str
        ):
        self.client = client
        self.model = model
        self.reasoning_token = 500
        self.answer_tokens = 100
        self.reasoning_prompt = detector_prompts.reasoning_prompt()
        self.force_answer = detector_prompts.force_answer()


    async def detect(self, path: TaintPath) -> DetectorResult:
        history = [{
            "role": "user", 
            "content": self.reasoning_prompt.format(alert=render_alert(path))    
        }]

        thinking = await self.client.chat(
            self.model, 
            history,
            self.reasoning_token
        )

        history += [{
                        "role": "assistant", 
                        "content": thinking.text},
                    {
                        "role": "user", 
                        "content":self.force_answer
                    }]

        answer = await self.client.chat(
            self.model, 
            history, 
            self.answer_tokens, 
            logprobs=True
        ) 

        verdict, confidence, source = self._interpret(answer)
        
        return DetectorResult(
            verdict=verdict,
            confidence=confidence,
            confidence_source=source,
            reasoning=thinking.text,

            metrics=self._merge(
                thinking.metrics,
                answer.metrics
            )
        )

    def _interpret(self, answer: LlmReply) -> tuple[Verdict, float, str]:
        p = self._p_yes(answer.top_logprobs)

        if p is not None:
            if p >= 0.5:
                return Verdict.REAL, p, "logprobs"
            else:
                return Verdict.FALSE_POSITIVE, p, "logprobs"

        word = answer.text.strip().upper()

        if word.startswith("YES"):
            return Verdict.REAL, 0.85, "verdict"

        if word.startswith("NO"):
            return Verdict.FALSE_POSITIVE, 0.10, "verdict"

        return Verdict.UNKNOWN, 0.5, "verdict"

    @staticmethod
    def _p_yes(top_logprobs: list[tuple[str, float]]) -> float | None:
        best: dict[str, float] = {}

        for token, logprob in top_logprobs:
            key = token.strip().lower()

            if key in ("yes", "no") and logprob > best.get(key, -1e9):
                best[key] = logprob


        if not best:
            return None

        yes, no = best.get("yes", -30.0), best.get("no", -30.0)

        return 1 / (1 + math.exp(no - yes))

    def _merge(self, a: LlmMetrics, b: LlmMetrics) -> LlmMetrics:
        return LlmMetrics(model=self.model,
                          tokens_in=a.tokens_in + b.tokens_in,
                          tokens_out=a.tokens_out + b.tokens_out,
                          duration_s=round(a.duration_s + b.duration_s, 2))


# Ручная проверка: python -m app.pipeline.detector   (из корня проекта, Ollama должна быть запущена)
if __name__ == "__main__":
    import asyncio

    from app.pipeline.sarif_parser import SarifParser
    from app.service.ollama_service import OllamaService

    SARIF = "data/codeql/bench_java.sarif"
    SOURCE_DIR = "benchmark/BenchmarkJava"
    MODEL = "qwen2.5:0.5b"      
    HOW_MANY = 3

    async def _demo():
        paths = SarifParser(source_dir=SOURCE_DIR, context_lines=5, max_flows_per_result=1).parse(SARIF)
        detector = Detector(OllamaService(), MODEL)
        for path in paths[:HOW_MANY]:
            result = await detector.detect(path)
            print(f"{path.finding_id} | {result.verdict.value} | confidence={result.confidence:.3f} "
                  f"({result.confidence_source}) | {result.metrics.tokens_in} in / {result.metrics.tokens_out} out | "
                  f"{result.metrics.duration_s} s")
            print("   reasoning:", result.reasoning[:200].replace("\n", " "), "...")

    asyncio.run(_demo())

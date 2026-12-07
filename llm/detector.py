
import math

from llm.models.llm_metrics import LlmMetrics
from llm.models.llm_reply import LlmReply
from llm.client import LlmClient
from llm.models.verdict import Verdict
from llm.models.detector_result import DetectorResult
from llm.prompts import load


class Detector:
    def __init__(
            self,
            client: LlmClient,
            model: str
        ):
        self.client = client
        self.model = model
        self.reasoning_token = 500
        self.answer_tokens = 100
        self.reasoning_prompt = load("detector_reasoning")
        self.force_answer = load("detector_force_answer")


    async def detect(self, alert_text: str) -> DetectorResult:
        history = [{
            "role": "user", 
            "content": self.reasoning_prompt.format(alert=alert_text)    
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

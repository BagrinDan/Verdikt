
import time
from loguru import logger
from ollama import AsyncClient


from llm.models.llm_metrics import LlmMetrics
from llm.models.llm_reply import LlmReply
from llm.client import LlmClient



class OllamaClient(LlmClient):
    def __init__(
            self, 
            host: str = "http://localhost:11434", # TODO: Change 
            timeout: int = 600 
        ):
        self.client = AsyncClient(
            host=host, 
            timeout=timeout
        )

    async def chat(self, model, messages, max_tokens, logprobs=False) -> LlmReply:
        started = time.time()
        request = await self.client.chat(
            model=model,
            messages=messages,
            options={"num_predict": max_tokens, "temperature": 0, "num_ctx": 8192},
            keep_alive="30m",
            logprobs=logprobs,
            think=False,
            top_logprobs=20 if logprobs else None,
        )
        return LlmReply(
            text=request.message.content.strip(),
            metrics=LlmMetrics(model=model,
                               tokens_in=request.prompt_eval_count or 0,
                               tokens_out=request.eval_count or 0,
                               duration_s=round(time.time() - started, 2)),
            top_logprobs=[(t.token, t.logprob) for t in request.logprobs[0].top_logprobs] if logprobs and request.logprobs else [],
        )

    # Векторы для RAG: один вызов на батч текстов, порядок ответа = порядок texts
    async def embed(self, model, texts) -> list[list[float]]:
        response = await self.client.embed(
            model=model,
            input=texts,
            truncate=True,          # текст длиннее контекста модели обрезается, а не падает
            keep_alive="30m",
        )
        return [list(v) for v in response.embeddings]

    async def list_models(self) -> list[dict]:
        response = await self.client.list()
        all_models = []

        for i in response.models:
            all_models.append({
                "name": i.model,
                "params": i.details.parameter_size,
                "quant": i.details.quantization_level
            })

        return all_models


# [DETELE_ME or SMOKE_TEST_ME] For a quick test 
if __name__ == "__main__":
    import asyncio

    model = "qwen2.5:0.5b"
    question = "what is 2+2"

    async def _chat_test():
        r = await OllamaClient().chat(
            model,
            [{
              "role": "user", 
              "content": question
            }],
            max_tokens=3, logprobs=True)
        logger.info("text: {!r}", r.text)
        logger.info("metrics: {}", r.metrics)
        logger.info("top_logprobs: {}", r.top_logprobs[:5])

    async def _list_test():
        models = await OllamaClient().list_models()
        for m in models:
            logger.info("model: {}", m)

    asyncio.run(_list_test())
    #asyncio.run(_chat_test())

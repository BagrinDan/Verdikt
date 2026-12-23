from abc import ABC, abstractmethod
from llm.models.llm_reply import LlmReply



class LlmClient(ABC):
    @abstractmethod
    async def chat(self, 
                   model: str,
                   messages: list[dict],
                   max_tokens: int,
                   logprobs: bool = False) -> LlmReply:
        ...

    @abstractmethod
    async def embed(self,
                    model: str,
                    texts: list[str]) -> list[list[float]]:
        ...

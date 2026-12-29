from typing import Protocol

from rag.models.material import Material


# То, что оркестратору нужно от RAG. rag.Retriever подходит без наследования (rag не импортирует app),
# в тестах вместо него можно подставить любой объект с таким методом
class MaterialProvider(Protocol):
    async def retrieve_hybrid(self, rule_id: str, cwe_tags: list[str], message: str = "") -> Material:
        ...

    async def check(self) -> None:      # бросает исключение, если поиск недоступен
        ...

from dataclasses import dataclass

from rag.chunk import Chunk


# Что получил Advisor: текст для промпта и чанки, которые в него вошли
@dataclass(frozen=True)
class Material:
    text: str
    chunks: list[Chunk]

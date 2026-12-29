from dataclasses import dataclass

from rag.chunk import Chunk


# Результат поиска: чанк + насколько он похож на запрос
@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float        # косинусное сходство, от -1 до 1

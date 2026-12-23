

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    doc_id: str # АЙДИ чанка
    title: str # заголовок
    text: str  # содержимое чанка
    source: str  # источник чанка

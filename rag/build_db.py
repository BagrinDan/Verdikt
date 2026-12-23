import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from loguru import logger

from llm.client import LlmClient
from llm.ollama_client import OllamaClient
from rag.chunk import Chunk
from rag.chunking import Chunking, DB_DATA


EMBED_MODEL = "nomic-embed-text:latest"
DOC_PREFIX = "search_document: "        # префикс nomic для документов (для запроса - "search_query: ")


# Чанки -> векторы -> kb_vectors.npy + kb_meta.json
# Строка i матрицы соответствует чанку i в kb_chunks.json
class DbBuilder:
    def __init__(
            self,
            client: LlmClient,
            model: str = EMBED_MODEL,
            batch_size: int = 64,
            db_dir: Path = DB_DATA
    ):
        self.client = client
        self.model = model
        self.batch_size = batch_size
        self.db_dir = db_dir


    async def build(self, chunks: list[Chunk]) -> np.ndarray:
        vectors: list[list[float]] = []
        total = len(chunks)

        for start in range(0, total, self.batch_size):
            batch = chunks[start:start + self.batch_size]
            texts = [DOC_PREFIX + c.text for c in batch]
            vectors += await self.client.embed(self.model, texts)
            logger.info(f"[INFO | DbBuilder] embedded {min(start + self.batch_size, total)} of {total}")

        matrix = np.array(vectors, dtype=np.float32)
        return self._normalize(matrix)


    @staticmethod
    def _normalize(matrix: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return matrix / norms


    def save(self, chunks: list[Chunk], matrix: np.ndarray, size: int, overlap: int) -> None:
        self.db_dir.mkdir(parents=True, exist_ok=True)

        Chunking.save_chunks(chunks, self.db_dir / "kb_chunks.json")
        np.save(self.db_dir / "kb_vectors.npy", matrix)

        meta = {
            "embed_model": self.model,
            "doc_prefix": DOC_PREFIX,
            "dim": int(matrix.shape[1]),
            "chunks": len(chunks),
            "chunk_size": size,
            "chunk_overlap": overlap,
            "sources": sorted({c.source for c in chunks}),
            "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        (self.db_dir / "kb_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


async def main(size: int = 700, overlap: int = 100) -> None:
    chunks = Chunking.default(size=size, overlap=overlap).chunk_data()
    logger.info(f"[INFO | DbBuilder] {len(chunks)} chunks, model {EMBED_MODEL}")

    builder = DbBuilder(OllamaClient())
    matrix = await builder.build(chunks)
    builder.save(chunks, matrix, size, overlap)

    logger.info(f"[INFO | DbBuilder] saved {matrix.shape} to {builder.db_dir}")


if __name__ == "__main__":
    asyncio.run(main())

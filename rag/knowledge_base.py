import json
import re
from pathlib import Path

import numpy as np
from loguru import logger

from rag.chunk import Chunk
from rag.chunking import Chunking, DB_DATA


# Номер CWE без ведущих нулей: CodeQL пишет CWE-089, MITRE - CWE-89
CWE_RE = re.compile(r"CWE-0*(\d+)")


# База знаний в памяти: чанки, их векторы и индексы. Сама ничего не ищет, это делает Retriever
class KnowledgeBase:
    def __init__(self, chunks: list[Chunk], matrix: np.ndarray, model: str):
        # Строка i матрицы = чанк i; если не совпадает, база собрана неправильно
        if matrix.shape[0] != len(chunks):
            raise ValueError(f"DB is broken: {matrix.shape[0]} vectors, {len(chunks)} chunks")

        self.chunks = chunks
        self.matrix = matrix
        self.model = model                                      # модель эмбеддингов, которой собрана база

        self.sources = np.array([c.source for c in chunks])     # источник каждого чанка, для фильтра в поиске
        self.cwe_names = self._index_names()
        self.by_cwe = self._index_cwe()


    # Читает готовую базу с диска (её собирает build_db.py)
    @classmethod
    def load(cls, db_dir: Path = DB_DATA) -> "KnowledgeBase":
        meta = json.loads((db_dir / "kb_meta.json").read_text(encoding="utf-8"))
        kb = cls(
            chunks=Chunking.load_chunks(db_dir / "kb_chunks.json"),
            matrix=np.load(db_dir / "kb_vectors.npy"),
            model=meta["embed_model"],
        )

        logger.info(f"[INFO | KnowledgeBase] loaded {len(kb.chunks)} chunks, model {kb.model}")
        return kb


    # CWE-89 -> "Improper Neutralization of ... SQL Command" (берём из самих чанков)
    def _index_names(self) -> dict[str, str]:
        return {
            c.doc_id: c.text.split("\n", 1)[1].split(". ", 1)[0]
            for c in self.chunks
            if c.source == "cwe" and c.title == "Description" and "\n" in c.text
        }


    # "CWE-89" -> чанки CWE и qhelp CodeQL. У OWASP номеров CWE нет, поэтому его здесь нет
    def _index_cwe(self) -> dict[str, list[Chunk]]:
        index: dict[str, list[Chunk]] = {}

        for c in self.chunks:
            if c.source not in ("cwe", "codeql"):
                continue
            m = CWE_RE.search(c.doc_id)
            if m:
                index.setdefault(f"CWE-{int(m.group(1))}", []).append(c)

        return index

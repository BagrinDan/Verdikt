import json
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path, PurePosixPath

import numpy as np
from loguru import logger

from llm.client import LlmClient
from rag.chunk import Chunk
from rag.chunking import Chunking, DB_DATA


QUERY_PREFIX = "search_query: "        
CWE_RE = re.compile(r"CWE-0*(\d+)")

LANGUAGES = {
    "py": "python",          
    "java": "java"
}

OWN_QHELP_MIN_RATIO = 0.4       


def language_of(rule_id: str) -> str | None:
    return LANGUAGES.get(rule_id.split("/", 1)[0])


def _priority(c: Chunk) -> int:
    if c.title == "Recommendation":
        return 0
    if c.title.startswith("Mitigation"):
        return 1
    if c.title == "Overview":
        return 2
    return 3                                        # Description и всё остальное


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float        # косинусное сходство, от -1 до 1



class Retriever:
    def __init__(
            self,
            client: LlmClient,
            db_dir: Path = DB_DATA,
            k: int = 3,
            max_chars: int = 3000       
    ):
        self.client = client
        self.k = k
        self.max_chars = max_chars

        meta = json.loads((db_dir / "kb_meta.json").read_text(encoding="utf-8"))
        self.model = meta["embed_model"]
        self.chunks = Chunking.load_chunks(db_dir / "kb_chunks.json")
        self.matrix = np.load(db_dir / "kb_vectors.npy")

        # Строка i матрицы = чанк i; если не совпадает, база собрана неправильно
        if self.matrix.shape[0] != len(self.chunks):
            raise ValueError(f"DB is broken: {self.matrix.shape[0]} vectors, {len(self.chunks)} chunks")

        # CWE-89 -> "Improper Neutralization of ... SQL Command" (берём из самих чанков)
        self.cwe_names = {
            c.doc_id: c.text.split("\n", 1)[1].split(". ", 1)[0]
            for c in self.chunks
            if c.source == "cwe" and c.title == "Description" and "\n" in c.text
        }

        self.sources = np.array([c.source for c in self.chunks])        # источник каждого чанка, для фильтра в search

        # Индекс по номеру CWE: "CWE-89" -> чанки CWE и qhelp CodeQL (в пути qhelp номер вида CWE-079)
        self.by_cwe: dict[str, list[Chunk]] = {}
        for c in self.chunks:
            if c.source not in ("cwe", "codeql"):
                continue
            m = CWE_RE.search(c.doc_id)
            if m:
                self.by_cwe.setdefault(f"CWE-{int(m.group(1))}", []).append(c)

        logger.info(f"[INFO | Retriever] loaded {len(self.chunks)} chunks, model {self.model}")


    # Текст запроса из алерта: правило + названия CWE + сообщение CodeQL.
    # Код в запрос не кладём: он размывает смысл
    def build_query(self, rule_id: str, cwe_tags: list[str], message: str = "") -> str:
        rule = rule_id.split("/", 1)[-1].replace("-", " ")                 # py/sql-injection -> sql injection
        cwes = [f"{tag}: {self.cwe_names.get(tag, '')}".rstrip(": ") for tag in cwe_tags]
        message = re.sub(r"\[([^\]]*)\]\(\d+\)", r"\1", message)           # [user-provided value](1) -> user-provided value

        return ". ".join(part for part in [rule, *cwes, message] if part)


    # Выдача по ID: документы тех CWE, что назвал CodeQL. Без эмбеддингов.
    # Один документ = один чанк (лучший по приоритету): два куска одного документа не занимают два слота.
    # Порядок: qhelp самого правила -> документы CWE в порядке тегов алерта -> (если правило не опознано) прочие qhelp.
    # Потолок limit один на алерт, а не на CWE: иначе алерт с 5 CWE забивает весь material и вытесняет OWASP.
    # qhelp берём только для языка алерта: Java-совет к Python-коду только вводит в заблуждение
    def by_ids(
            self,
            rule_id: str,
            cwe_tags: list[str],
            language: str | None = None,
            limit: int = 4
    ) -> list[Hit]:
        best: dict[str, Chunk] = {}                 # doc_id -> лучший чанк документа (порядок вставки = порядок тегов)

        for tag in cwe_tags:
            m = CWE_RE.search(tag)                  # "CWE-089" -> CWE-89
            chunks = self.by_cwe.get(f"CWE-{int(m.group(1))}") if m else None
            if not chunks:
                continue

            for c in sorted(chunks, key=_priority):
                # qhelp другого языка отбрасываем; если язык неизвестен - оставляем всё
                if c.source == "codeql" and language and not c.doc_id.startswith(f"{language}/"):
                    continue
                best.setdefault(c.doc_id, c)        # первый = лучший по приоритету

        cwe_docs = [c for c in best.values() if c.source == "cwe"]
        qhelps = [c for c in best.values() if c.source == "codeql"]

        own = self._own_qhelp(rule_id, qhelps)
        if own:
            ordered = [own] + cwe_docs              # qhelp самого правила; чужие qhelp того же CWE - шум
        else:
            ordered = cwe_docs + qhelps             # правило не опознано: берём всё, что есть

        return [Hit(c, 1.0) for c in ordered[:limit]]


    # Какой из qhelp относится именно к этому правилу: имя файла похоже на хвост rule_id.
    # py/command-line-injection ~ CommandInjection.qhelp. Порог подобран на 10 алертах pygoat (самый слабый - full-ssrf, 0.44)
    @staticmethod
    def _own_qhelp(rule_id: str, qhelps: list[Chunk]) -> Chunk | None:
        tail = re.sub(r"[^a-z0-9]", "", rule_id.split("/", 1)[-1].lower())

        best, best_ratio = None, OWN_QHELP_MIN_RATIO
        for c in qhelps:
            stem = re.sub(r"[^a-z0-9]", "", PurePosixPath(c.doc_id).stem.lower())
            ratio = SequenceMatcher(None, tail, stem).ratio()
            if ratio >= best_ratio:
                best, best_ratio = c, ratio
        return best


    async def search(self, query: str, k: int | None = None, source: str | None = None) -> list[Hit]:
        k = k or self.k
        vector = (await self.client.embed(self.model, [QUERY_PREFIX + query]))[0]

        q = np.array(vector, dtype=np.float32)
        q /= np.linalg.norm(q) or 1.0

        scores = self.matrix @ q                    # косинус: матрица уже нормализована
        if source:
            scores = np.where(self.sources == source, scores, -np.inf)      # чужие источники выбрасываем
        top = np.argsort(-scores)[:k]               # индексы k самых похожих

        return [Hit(self.chunks[i], float(scores[i])) for i in top]


    @property
    def info(self) -> str:
        return f"{len(self.chunks)} chunks, {self.model}"


    # Проверка, что поиск по смыслу реально работает: Ollama отвечает, модель эмбеддингов есть
    # и размерность вектора совпадает с базой (другая модель дала бы мусорный поиск без ошибок)
    async def check(self) -> None:
        vector = (await self.client.embed(self.model, [QUERY_PREFIX + "ping"]))[0]
        if len(vector) != self.matrix.shape[1]:
            raise ValueError(f"embedding size {len(vector)} does not match DB size {self.matrix.shape[1]}")


    # Найденные чанки -> строка material для Advisor, с пометкой источника
    def format_material(self, hits: list[Hit]) -> str:
        parts = []
        used = 0

        for n, hit in enumerate(hits, 1):
            block = f"[{n}] ({hit.chunk.source}) {hit.chunk.text}"
            if used + len(block) > self.max_chars:
                break
            parts.append(block)
            used += len(block)

        return "\n\n".join(parts)


    # Гибрид: чанки по CWE-ID (CWE и CodeQL, точно) + k_owasp чанков OWASP по смыслу.
    # У OWASP нет CWE-тегов, связать их с алертом можно только через эмбеддинги
    async def retrieve_hybrid(
            self,
            rule_id: str,
            cwe_tags: list[str],
            message: str = "",
            k_owasp: int = 2,
            limit: int = 4
    ) -> str:
        hits = self.by_ids(rule_id, cwe_tags, language_of(rule_id), limit)

        query = self.build_query(rule_id, cwe_tags, message)
        hits += await self.search(query, k_owasp, source="owasp")

        return self.format_material(hits)


    async def retrieve(self, query: str, k: int | None = None) -> str:
        return self.format_material(await self.search(query, k))

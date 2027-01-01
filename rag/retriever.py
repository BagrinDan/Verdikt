import re
from difflib import SequenceMatcher
from pathlib import PurePosixPath

import numpy as np

from llm.client import LlmClient
from rag.chunk import Chunk
from rag.helper.language_of import language_of
from rag.helper.priority import priority
from rag.knowledge_base import KnowledgeBase, CWE_RE
from rag.models.hit import Hit
from rag.models.material import Material


# Core RAG.
# Retriver finds info by CWE_ID and semantic.
# After that it's puting his result into DTO for AdvisorLLM 


class Retriever:
    # Search query for embedded model: nomic-embed-text TODO
    QUERY_PREFIX = "search_query: "

    OWN_QHELP_MIN_RATIO = 0.4

    def __init__(self, client: LlmClient, kb: KnowledgeBase, k: int = 3, max_chars: int = 3000):
        self.client = client
        self.kb = kb
        self.k = k                      # k = top results
        self.max_chars = max_chars      # Info cap 


    # Main method
    async def search(self, query: str, k: int | None = None, source: str | None = None) -> list[Hit]:
        # Источника нет в базе: искать не в чем, иначе вернулись бы случайные чанки других источников
        if source and source not in self.kb.sources:
            return []

        k = k or self.k
        vector = (await self.client.embed(self.kb.model, [self.QUERY_PREFIX + query]))[0]

        q = np.array(vector, dtype=np.float32)
        q /= np.linalg.norm(q) or 1.0

        scores = self.kb.matrix @ q                   
        if source:
            scores = np.where(self.kb.sources == source, scores, -np.inf)      
        top = np.argsort(-scores)[:k]               

        return [Hit(self.kb.chunks[i], float(scores[i])) for i in top]


    # Building query into one sentence to use it in RAG search
    # Example:
    #
    # AFTER:
    #    rule_id  = "py/sql-injection"
    #    cwe_tags = ["CWE-89"]
    #    message  = "This SQL query depends on a [user-provided value](1)."
    #
    # BEFORE:
    # sql injection. CWE-89: Improper Neutralization of Special Elements used in an SQL Command. This SQL query depends on a user-provided value.
    
    def build_query(self, rule_id: str, cwe_tags: list[str], message: str = "") -> str:
        rule = rule_id.split("/", 1)[-1].replace("-", " ")                 # py/sql-injection -> sql injection
        cwes = [f"{tag}: {self.kb.cwe_names.get(tag, '')}".rstrip(": ") for tag in cwe_tags]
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
            chunks = self.kb.by_cwe.get(f"CWE-{int(m.group(1))}") if m else None
            if not chunks:
                continue

            for c in sorted(chunks, key=priority):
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

        best, best_ratio = None, Retriever.OWN_QHELP_MIN_RATIO
        for c in qhelps:
            stem = re.sub(r"[^a-z0-9]", "", PurePosixPath(c.doc_id).stem.lower())
            ratio = SequenceMatcher(None, tail, stem).ratio()
            if ratio >= best_ratio:
                best, best_ratio = c, ratio
        return best




    @property
    def info(self) -> str:
        return f"{len(self.kb.chunks)} chunks, {self.kb.model}"


    # Проверка, что поиск по смыслу реально работает: Ollama отвечает, модель эмбеддингов есть
    # и размерность вектора совпадает с базой (другая модель дала бы мусорный поиск без ошибок)
    async def check(self) -> None:
        vector = (await self.client.embed(self.kb.model, [self.QUERY_PREFIX + "ping"]))[0]
        if len(vector) != self.kb.matrix.shape[1]:
            raise ValueError(f"embedding size {len(vector)} does not match DB size {self.kb.matrix.shape[1]}")


    # Найденные чанки -> строка material для Advisor, с пометкой источника
    def format_material(self, hits: list[Hit]) -> Material:
        parts = []
        chunks = []
        used = 0

        for n, hit in enumerate(hits, 1):
            block = f"[{n}] ({hit.chunk.source}) {hit.chunk.text}"
            if used + len(block) > self.max_chars:
                break
            parts.append(block)
            chunks.append(hit.chunk)        # только то, что влезло в промпт
            used += len(block)

        return Material("\n\n".join(parts), chunks)


    # Гибрид: чанки по CWE-ID (CWE и CodeQL, точно) + k_owasp чанков OWASP по смыслу.
    # У OWASP нет CWE-тегов, связать их с алертом можно только через эмбеддинги
    async def retrieve_hybrid(
            self,
            rule_id: str,
            cwe_tags: list[str],
            message: str = "",
            k_owasp: int = 2,
            limit: int = 4
    ) -> Material:
        hits = self.by_ids(rule_id, cwe_tags, language_of(rule_id), limit)

        query = self.build_query(rule_id, cwe_tags, message)
        hits += await self.search(query, k_owasp, source="owasp")

        return self.format_material(hits)


    async def retrieve(self, query: str, k: int | None = None) -> Material:
        return self.format_material(await self.search(query, k))

from functools import lru_cache

from loguru import logger

from app.config.settings import settings
from app.models.domain.rag_chunk import RagChunk
from app.models.domain.taint_path import TaintPath
from app.service.interface.material_provider import MaterialProvider
from llm.ollama_client import OllamaClient
from rag.knowledge_base import KnowledgeBase
from rag.retriever import Retriever




# База знаний (28 МБ векторов) грузится один раз на процесс, а не на каждый запрос.
# Если базы нет, исключение не кэшируется и следующая попытка загрузит её снова
@lru_cache(maxsize=1)
def _load_retriever() -> Retriever:
    return Retriever(OllamaClient(host=settings.ollama_url), KnowledgeBase.load())


# Всё, что оркестратор и интерфейс знают про RAG: включён ли, работает ли, материал для алерта.
# retriever можно подставить снаружи (в тестах), по умолчанию грузится база из rag/db_data
class RagService:
    def __init__(self, enabled: bool = True, retriever: MaterialProvider | None = None):
        self.enabled = enabled
        self._retriever = retriever


    def _get_retriever(self) -> MaterialProvider:
        return self._retriever if self._retriever is not None else _load_retriever()


    # Годна ли база, даже если RAG выключен: None, если годна, иначе причина. Ollama здесь не нужна
    def base_error(self) -> str | None:
        try:
            self._get_retriever()
            return None
        except Exception as e:
            return str(e) or type(e).__name__


    # Состояние для интерфейса: off (выключен в настройках), unavailable (база или модель эмбеддингов не работает), ready
    async def status(self) -> dict:
        if not self.enabled:
            return {"state": "off", "detail": "disabled in settings"}

        error = self.base_error()
        if error:
            return {"state": "unavailable", "detail": f"knowledge base not loaded: {error}"}

        retriever = self._get_retriever()
        try:
            await retriever.check()
        except Exception as e:
            return {"state": "unavailable", "detail": f"embedding model not reachable: {type(e).__name__}: {e}"}
        return {"state": "ready", "detail": getattr(retriever, "info", "knowledge base loaded")}


    # RAG включён и реально работает; причина отказа пишется в лог
    async def is_ready(self) -> bool:
        status = await self.status()
        if status["state"] == "unavailable":
            logger.warning("[WARN | Rag] unavailable, advisor will work without reference material: {}", status["detail"])
        return status["state"] == "ready"


    # Материал для алерта. Сбой поиска не должен ронять совет: без материала Advisor работает как раньше
    # Возвращает текст для промпта и чанки, которые в него вошли
    async def material(self, path: TaintPath) -> tuple[str, list[RagChunk]]:
        try:
            found = await self._get_retriever().retrieve_hybrid(path.rule_id, path.cwe_tags, path.full_message)
        except Exception:
            logger.exception("[ERROR | Rag] retrieval failed on {}", path.finding_id)
            return "", []

        # Граница с модулем rag: дальше в app идёт своя модель, а не rag.Chunk
        chunks = [RagChunk(source=c.source, doc_id=c.doc_id, title=c.title, text=c.text) for c in found.chunks]
        return found.text, chunks

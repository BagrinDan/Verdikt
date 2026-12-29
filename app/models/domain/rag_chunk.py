from pydantic import BaseModel


class RagChunk(BaseModel):
    """Чанк, который retriever передал Advisor'у; хранится в Finding."""

    source: str     # откуда: cwe / owasp / codeql
    doc_id: str     # документ: "CWE-89", путь .qhelp или файл OWASP
    title: str      # секция: "Recommendation", "Mitigation 2: ...", заголовок OWASP
    text: str       # текст чанка вида "doc_id / title\nсодержимое"

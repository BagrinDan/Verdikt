from pydantic import BaseModel


class ChunkView(BaseModel):
    """Чанк, переданный Advisor'у, для панели детали."""

    source: str     # cwe / owasp / codeql
    doc_id: str
    title: str
    text: str

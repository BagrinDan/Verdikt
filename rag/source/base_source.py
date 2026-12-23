from abc import ABC, abstractmethod
from pathlib import Path

from rag.chunk import Chunk
from rag.splitter import Splitter



# Abstract class for every source.
# 1. source_name: # "owasp" / "cwe" / "codeql"
# 2. method start_chunking() with personal realisation
# 3. Common _make_chunks 


class BaseSource(ABC):
    source_name: str        

    def __init__(self, path: Path, splitter: Splitter):
        self.path = path
        self.splitter = splitter

    @abstractmethod
    def start_chunking(self) -> list[Chunk]:
        ...

    def _make_chunks(self, doc_id: str, title: str, body: str) -> list[Chunk]:
        if not body.strip():
            return []

        return [
            Chunk(
                doc_id=doc_id,
                title=title,
                text=f"{doc_id} / {title}\n{piece}",
                source=self.source_name,
            )
            for piece in self.splitter.split(body)
        ]

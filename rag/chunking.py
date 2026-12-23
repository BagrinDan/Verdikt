import json
from dataclasses import asdict
from pathlib import Path

from rag.chunk import Chunk
from rag.splitter import Splitter
from rag.source.base_source import BaseSource
from rag.source.owasp_source import OwaspSource
from rag.source.cwe_source import CweSource
from rag.source.codeql_source import CodeqlSource


DATA = Path("rag/data")
DB_DATA = Path("rag/db_data")


class Chunking:
    def __init__(self, sources: list[BaseSource]):
        self.sources = sources


    # Каждый источник режет сам, здесь только собираем в один список
    def chunk_data(self) -> list[Chunk]:
        chunks = []
        for source in self.sources:
            chunks += source.start_chunking()
        return chunks


    @staticmethod
    def save_chunks(chunks: list[Chunk], path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = [asdict(c) for c in chunks]                  # Chunk -> dict
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


    @staticmethod
    def load_chunks(path: Path) -> list[Chunk]:
        data = json.loads(path.read_text(encoding="utf-8"))
        return [Chunk(**d) for d in data]                   # dict -> Chunk


    # Набор источников по умолчанию: один Splitter на всех
    @classmethod
    def default(cls, size: int = 700, overlap: int = 100) -> "Chunking":
        splitter = Splitter(size=size, overlap=overlap)
        return cls([
            CweSource(DATA / "mitre_v5.0.xml", splitter),
            OwaspSource(DATA / "owasp_cheatsheets" / "cheatsheets", splitter),
            CodeqlSource(DATA / "codeql_repo", splitter),
        ])


if __name__ == "__main__":
    chunking = Chunking.default()
    chunks = chunking.chunk_data()
    Chunking.save_chunks(chunks, DB_DATA / "kb_chunks.json")
    print(f"{len(chunks)} chunks saved")

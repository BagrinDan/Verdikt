import xml.etree.ElementTree as ET
from pathlib import Path

from rag.chunk import Chunk
from rag.source.base_source import BaseSource


PARTS = {"overview": "Overview", "recommendation": "Recommendation", "example": "Example"}


class CodeqlSource(BaseSource):
    source_name = "codeql"


    def start_chunking(self) -> list[Chunk]:
        chunks = []

        for file in sorted(self.path.rglob("Security/**/*.qhelp")):
            if file.name.endswith(".inc.qhelp") or "experimental" in file.parts:
                continue

            # .ql с @id в данных нет, поэтому doc_id = путь (в нём есть язык и CWE-xxx)
            doc_id = str(file.relative_to(self.path))
            for title, body in self._sections(file):
                chunks += self._make_chunks(doc_id, title, body)

        return chunks


    # .qhelp -> overview / recommendation / example; <sample src> подставляется как блок кода
    def _sections(self, path: Path) -> list[tuple[str, str]]:
        root = ET.parse(path).getroot()
        sections = []

        for tag, title in PARTS.items():
            el = root.find(tag)
            if el is None:
                continue

            parts = []
            for child in el:
                if child.tag == "sample" and child.get("src"):
                    code = path.parent / child.get("src")
                    if code.exists():
                        parts.append(f"```\n{code.read_text(encoding='utf-8').strip()}\n```")
                else:
                    parts.append(" ".join("".join(child.itertext()).split()))

            sections.append((title, "\n\n".join(p for p in parts if p)))

        return [(t, b) for t, b in sections if b]

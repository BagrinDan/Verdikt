from rag.chunk import Chunk
from rag.source.base_source import BaseSource
from rag.splitter import is_code_fence


class OwaspSource(BaseSource):
    source_name = "owasp"

    def start_chunking(self) -> list[Chunk]:
        chunks = []

        for file in sorted(self.path.glob("*.md")):
            for title, body in self._sections(file.read_text(encoding="utf-8")):
                chunks += self._make_chunks(file.stem, title, body)

        return chunks


    def _sections(self, text: str) -> list[tuple[str, str]]:
        sections = []
        title, lines = "Introduction", []
        in_code = False

        for line in text.split("\n"):
            if is_code_fence(line):
                in_code = not in_code

            if not in_code and line.startswith("## "):          # новая секция
                sections.append((title, "\n".join(lines).strip()))
                title, lines = line[3:].strip(), []
            elif not in_code and line.startswith("# "):         # заголовок документа пропускаем
                continue
            else:
                lines.append(line)                              # ### и ниже остаются внутри секции

        sections.append((title, "\n".join(lines).strip()))      # последняя секция
        return [(t, b) for t, b in sections if b]               # без пустых

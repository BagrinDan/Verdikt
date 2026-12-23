import xml.etree.ElementTree as ET
from xml.etree.ElementTree import Element

from rag.chunk import Chunk
from rag.source.base_source import BaseSource


# Все теги в файле MITRE лежат в этом namespace, без него findall вернёт пустоту
NS = {"cwe": "http://cwe.mitre.org/cwe-8"}


class CweSource(BaseSource):
    source_name = "cwe"


    def start_chunking(self) -> list[Chunk]:
        root = ET.parse(self.path).getroot()
        chunks = []

        for weakness in root.findall("cwe:Weaknesses/cwe:Weakness", NS):
            doc_id = f"CWE-{weakness.get('ID')}"
            for title, body in self._sections(weakness):
                chunks += self._make_chunks(doc_id, title, body)

        return chunks


    # Weakness -> Description + каждый Mitigation отдельной секцией
    def _sections(self, weakness: Element) -> list[tuple[str, str]]:
        name = weakness.get("Name")
        description = self._xml_text(weakness.find("cwe:Description", NS))
        sections = [("Description", f"{name}. {description}")]

        for i, mit in enumerate(weakness.findall("cwe:Potential_Mitigations/cwe:Mitigation", NS), 1):
            strategy = mit.findtext("cwe:Strategy", default="", namespaces=NS)
            phases = ", ".join(p.text for p in mit.findall("cwe:Phase", NS) if p.text)
            sections.append((f"Mitigation {i}: {strategy or phases}",
                             self._xml_text(mit.find("cwe:Description", NS))))

        return [(t, b) for t, b in sections if b.strip()]


    # XML/XHTML -> обычный текст. Каждый <p>/<li> = отдельный абзац (\n\n для Splitter)
    @staticmethod
    def _xml_text(el: Element | None) -> str:
        if el is None:
            return ""

        paras = [
            " ".join("".join(p.itertext()).split())
            for p in el.iter()
            if p.tag.endswith("}p") or p.tag.endswith("}li")
        ]
        if paras:
            return "\n\n".join(p for p in paras if p)

        # Текст без <p>, например короткий Description в CWE
        return " ".join("".join(el.itertext()).split())

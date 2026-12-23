import re



# Class that creates chunks

class Splitter:
    def __init__(
            self,
            size: int = 700, 
            overlap: int = 100 
        ):
        self.size = size
        self.overlap = overlap

    # -------------------------------
    # Main method that creates chunks
    # -------------------------------
    def split(self, text: str):
        # If text if smaller then size of chunk
        if len(text) <= self.size:
            return [text]

        # Splitting text base on paragraph to not cut important context
        paragraph = []
        
        for p in self._to_paragraph(text):
            if len(p) > self.size:
                paragraph += self._split_atom(p)
            else:
                paragraph.append(p)

        clear_chunks: list[str] = [] # chunk list
        current_chunk = "" # saving chunk that we got after slicing

        # Процесс разрезки
        for i in paragraph:
            # Проверяем что кусок текста влезет в чанк 
            separator = "\n\n" if current_chunk else ""

            # Если текущий текст влезает в пределах size,
            # то добавляется в clear_chunks
            if len(current_chunk) + len(i) <= self.size:
                current_chunk += separator + i
            # Если не влезает то отрезаем лишний хвост
            else:
                clear_chunks.append(current_chunk)
                tail = self._tail(current_chunk)
                current_chunk = tail + "\n\n" + i if tail else i

        if current_chunk:
            clear_chunks.append(current_chunk)

        return clear_chunks

    def _to_paragraph(self, text) -> str:
        paragraph: list[str] = []
        current: list[str] = []
        in_code = False

        for i in text.split("\n"):
            if is_code_fence(i):
                in_code = not in_code

            if i.strip() == "" and not in_code:
                if current:
                    paragraph.append("\n".join(current))
                    current = []

            else:
                current.append(i)

        if current:
            paragraph.append("\n".join(current))

        return paragraph 

    
    def _tail(self, text: str) -> str:
        if self.overlap == 0 or not text:
            return ""
        if len(text) <= self.overlap:
            return text

        tail = text[-self.overlap:]

        if "```" in tail:                      
            return ""

        if text[-self.overlap - 1].isspace():   
            return tail.lstrip()

        m = re.search(r"\s", tail)              
        if m is None:                           
            return ""
        return tail[m.end():].lstrip()


    # Абзац длиннее size: сначала по строкам (списки), потом по предложениям
    def _split_atom(self, atom: str) -> list[str]:
        if atom.lstrip().startswith("```"):
            return [atom]

        lines = atom.split("\n")
        if len(lines) > 1:
            pieces: list[str] = []
            for part in self._pack(lines, "\n"):
                # одна строка сама длиннее size -> режем её по предложениям
                pieces += self._split_atom(part) if len(part) > self.size else [part]
            return pieces

        sentences = re.split(r"(?<=[.!?])\s+", atom)
        return self._pack(sentences, " ")


    # Собирает куски (строки или предложения) в части до size
    def _pack(self, units: list[str], sep: str) -> list[str]:
        pieces: list[str] = []
        current = ""

        for i in units:
            if not current:
                current = i
            elif len(current) + len(sep) + len(i) <= self.size:
                current += sep + i
            else:
                pieces.append(current)
                current = i

        if current:
            pieces.append(current)

        return pieces


def is_code_fence(line: str) -> bool:
    s = line.strip()
    return s.startswith("```") and s.count("```") == 1
        
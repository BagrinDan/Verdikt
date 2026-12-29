from rag.chunk import Chunk


# Ключ сортировки чанков: чем меньше число, тем полезнее секция для совета
def priority(c: Chunk) -> int:
    if c.title == "Recommendation":
        return 0
    if c.title.startswith("Mitigation"):
        return 1
    if c.title == "Overview":
        return 2
    return 3                                        # Description и всё остальное

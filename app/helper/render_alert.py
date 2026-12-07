import re

from app.models.domain.code_snippet import CodeSnippet
from app.models.domain.taint_path import TaintPath

NODE_CHARS = 9000      
TOTAL_CHARS = 45000

_COMMENT_LINE = re.compile(r"^\s*(\*|/\*|\*/|//)")


def render_alert(path: TaintPath) -> str:
    """TaintPath -> текст алерта для модели: правило, CWE, блоки SOURCE / STEP / SINK."""
    cwe = ", ".join(path.cwe_tags) if path.cwe_tags else "n/a"
    header = f"Rule: {path.rule_id}  (CWE: {cwe})"

    nodes = path.all_nodes
    parts: list[str] = []
    for i, (node, code) in enumerate(zip(nodes, _dedupe(nodes))):
        role = "SOURCE" if i == 0 else ("SINK" if i == len(nodes) - 1 else "STEP")
        text = _clean(code, node.file_path)[:NODE_CHARS]
        if not text.strip() and role == "STEP":      # пустые промежуточные шаги не показываем
            continue
        parts.append(f"[{role} {len(parts) + 1}]\n{text}")

    return header + "\n\n" + "\n\n".join(parts)[:TOTAL_CHARS]


def _dedupe(nodes: list[CodeSnippet]) -> list[str]:
    """Код узлов без повторов: окна контекста соседних узлов одного файла перекрываются."""
    seen: dict[str, set[str]] = {}
    result: list[str] = []
    for node in nodes:
        known = seen.setdefault(node.file_path, set())
        kept = []
        for line in node.code.splitlines():
            key = line.strip()
            if len(key) > 2:
                if key in known:
                    continue
                known.add(key)
            kept.append(line)
        result.append("\n".join(kept))
    return result


def _clean(code: str, file_path: str) -> str:
    """Убирает комментарии (они могут подсказывать или обманывать модель) и пустые строки."""
    if file_path.lower().endswith(".py"):
        code = _strip_comments(code, "#", None)
    else:
        code = _strip_comments(code, "//", ("/*", "*/"))
    lines = [ln for ln in code.splitlines() if not _COMMENT_LINE.match(ln)]
    return re.sub(r"\n\s*\n+", "\n", "\n".join(lines).strip())


def _strip_comments(code: str, line_comment: str, block: tuple[str, str] | None) -> str:
    """Вырезает комментарии, учитывая кавычки: "http://x" комментарием не считается."""
    out: list[str] = []
    i, n, quote = 0, len(code), None
    while i < n:
        c = code[i]
        if quote:
            if c == "\\" and i + 1 < n:           
                out.append(code[i:i + 2])
                i += 2
                continue
            if c == quote:
                quote = None
            out.append(c)
            i += 1
            continue
        if c in "\"'":
            quote = c
            out.append(c)
            i += 1
            continue
        if code.startswith(line_comment, i):      
            j = code.find("\n", i)
            i = n if j == -1 else j
            continue
        if block and code.startswith(block[0], i):  
            j = code.find(block[1], i + 2)
            i = n if j == -1 else j + len(block[1])
            out.append(" ")
            continue
        out.append(c)
        i += 1
    return "".join(out)
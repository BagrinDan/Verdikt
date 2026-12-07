from typing import Literal

from pydantic import BaseModel


class FindingView(BaseModel):
    """Плоский вид алерта для страницы Results (то, что читает results.js)."""

    id: str
    verdict: Literal["real", "false_positive", "unknown"]
    confidence: Literal["high", "medium", "low"]
    rule: str
    file: str
    cwe: str = ""
    why: str = ""
    reason: str = ""         # страница берёт reason для ложных срабатываний
    advice: str = ""
    code: str = ""
    salieri: str = ""        # время и токены детектора
    amadeus: str = ""        # время и токены советника

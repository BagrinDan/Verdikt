from typing import Literal

from pydantic import BaseModel


class FindingRow(BaseModel):
    """Строка списка на странице Results."""

    id: str
    verdict: Literal["real", "false_positive", "unknown"]
    confidence: Literal["high", "medium", "low"] | None = None
    rule: str
    file: str
    why: str = ""            # объяснение детектора; в списке его показываем у ложных срабатываний

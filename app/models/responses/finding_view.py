from typing import Literal

from pydantic import BaseModel


class FindingRow(BaseModel):
    """Строка списка на странице Results."""

    id: str
    verdict: Literal["real", "false_positive", "unknown"]
    confidence: Literal["high", "medium", "low"] | None = None
    rule: str
    file: str
    why: str = ""            


class Stats(BaseModel):
    """Время и токены каждого компонента."""

    detector: str = ""
    advisor: str = ""


class FindingDetail(FindingRow):
    """Деталь находки: строка списка + то, что нужно панели справа."""

    cwe: str = ""
    advice: str = ""
    code: str = ""
    stats: Stats = Stats()

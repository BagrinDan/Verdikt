from enum import Enum


class StageStatus(str, Enum):
    OK = "ok"
    ERROR = "error"
    SKIPPED = "skipped"

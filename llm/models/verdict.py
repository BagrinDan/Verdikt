from enum import Enum


class Verdict(str, Enum):
    REAL = "real"
    FALSE_POSITIVE = "false_positive"
    UNKNOWN = "unknown"

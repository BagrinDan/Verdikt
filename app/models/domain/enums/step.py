from enum import Enum


class Step(str, Enum):
    CODEQL = "codeql"
    SALIERI = "salieri"
    AMADEUS = "amadeus"

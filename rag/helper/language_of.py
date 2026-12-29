# Префикс правила CodeQL -> папка языка в базе знаний
LANGUAGES = {
    "py": "python",
    "java": "java"
}


# py/sql-injection -> python; незнакомый префикс -> None
def language_of(rule_id: str) -> str | None:
    return LANGUAGES.get(rule_id.split("/", 1)[0])

from functools import lru_cache
from pathlib import Path

PROMPTS_DIR = Path(__file__).parent


@lru_cache
def load(name: str) -> str:
    """Текст промпта из llm/prompts/<name>.md (без завершающего перевода строки)."""
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8").strip()

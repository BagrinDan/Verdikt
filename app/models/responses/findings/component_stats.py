from pydantic import BaseModel


class ComponentStats(BaseModel):
    """Время и токены каждого компонента."""

    detector: str = ""
    advisor: str = ""

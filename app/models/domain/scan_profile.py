from typing import Literal

from pydantic import BaseModel, Field


class ScanProfile(BaseModel):
    """Настройки, с которыми выполняется скан: выбор пользователя или значения по умолчанию."""

    preset: Literal["quick", "standard", "deep"] = "standard"
    use_rag: bool = True        # давать ли Advisor'у справочный материал
    
    detector_model: str = Field(
        min_length=1,
        max_length=200
    )

    advisor_model: str = Field(
        min_length=1,
        max_length=200
    )

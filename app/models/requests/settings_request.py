from typing import Literal
from pydantic import BaseModel, field_validator


class SettingsReuqest(BaseModel):
    preset: Literal[
        "quick",
        "standard",
        "deep"
    ] = "standard"

    ollama_port: str
    detector_model: str
    advisor_model: str 

    @field_validator("detector_model", "advisor_model")
    @classmethod
    def validate_model_name(cls, v: str) -> str: 
        v = v.strip()

        if not v or len(v) > 200:
            raise ValueError("Model name must be 1-200 characters")

        return v
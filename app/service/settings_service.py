from functools import lru_cache
from pathlib import Path

from loguru import logger

from app.config.settings import settings
from app.models.domain.scan_profile import ScanProfile
from app.service.rag_service import RagService
from llm.ollama_client import OllamaClient

# data/ уже в .gitignore: настройки пользователя не попадают в репозиторий



class SettingsService:
    def __init__(self, client: OllamaClient | None = None):
        self.client = client or OllamaClient(host=settings.ollama_url)
        self.profile_file = Path("data/user_config.json")
        self.presets  = {
            "quick": "Small context, few alerts. Minutes.",
            "standard": "Context of 10 lines, advisor with CWE material.",
            "deep": "Context up to 40 lines, re-check of closed alerts. Slow.",
        }

    async def save(self, profile: ScanProfile) -> ScanProfile:
        """Сохраняет профиль, если обе модели есть в Ollama. ValueError, если модели нет или база RAG негодная."""
        # Выключить RAG можно всегда, включить - только с годной базой
        if profile.use_rag:
            error = RagService().base_error()
            if error:
                raise ValueError(f"RAG cannot be enabled: {error}")

        available = {m["name"] for m in await self.client.list_models()}
        
        for name in (profile.detector_model, profile.advisor_model):
            if name not in available:
                raise ValueError(f"Unknown model: {name}")

        self.profile_file.parent.mkdir(parents=True, exist_ok=True)

        tmp = self.profile_file.with_suffix(".tmp")
        tmp.write_text(profile.model_dump_json(indent=2), encoding="utf-8")
        tmp.replace(self.profile_file)
        logger.info(f"[INFO | SettingsService] Profile saved: {profile}")
        
        return profile


    def get_active_profile(self) -> ScanProfile:
        try:
            return ScanProfile.model_validate_json(self.profile_file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return self._defaults()
        except (OSError, ValueError) as e:
            logger.warning(f"[WARN | SettingsService] Cannot read {self.profile_file}, using defaults: {e}")
            return self._defaults()


    async def list_models(self) -> list[dict]:
        return await self.client.list_models()

    def list_presets(self) -> dict[str, str]:
        return self.presets

    @staticmethod
    def _defaults() -> ScanProfile:
        return ScanProfile(
            preset=settings.default_preset,
            detector_model=settings.default_detector_model,
            advisor_model=settings.default_advisor_model,
        )


@lru_cache
def get_settings_service() -> SettingsService:
    return SettingsService()

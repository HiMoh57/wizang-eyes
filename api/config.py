import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    EYES_HOST: str = os.getenv("EYES_HOST", "0.0.0.0")
    EYES_PORT: int = int(os.getenv("EYES_PORT", "8000"))
    EYES_DEBUG: bool = os.getenv("EYES_DEBUG", "false").lower() == "true"
    EYES_POOL_SIZE: int = int(os.getenv("EYES_POOL_SIZE", "3"))
    EYES_BROWSER_TIMEOUT_MS: int = int(os.getenv("EYES_BROWSER_TIMEOUT_MS", "20000"))
    EYES_DEFAULT_WAIT_MS: int = int(os.getenv("EYES_DEFAULT_WAIT_MS", "3000"))
    EYES_VIEWPORT_WIDTH: int = int(os.getenv("EYES_VIEWPORT_WIDTH", "1280"))
    EYES_VIEWPORT_HEIGHT: int = int(os.getenv("EYES_VIEWPORT_HEIGHT", "800"))
    EYES_API_KEYS: str = os.getenv("EYES_API_KEYS", "")
    EYES_RATE_LIMIT: int = int(os.getenv("EYES_RATE_LIMIT", "60"))

settings = Settings()

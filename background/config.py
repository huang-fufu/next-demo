from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")   
    host: str = "127.0.0.1"
    port: int = 8000
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    db_path: str = "app.db"
    database_url: str = "postgresql://nextdemo:devpass@127.0.0.1:5432/nextdemo"
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    log_level: str = "INFO"
    debug: bool = False

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()
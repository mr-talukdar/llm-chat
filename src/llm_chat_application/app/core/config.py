from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model: str
    api_key: SecretStr
    base_url: str
    max_tokens: int
    timeout: int
    database_url: str
    database_url_unpooled: str
    max_tokens_model: int

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


settings = Settings()  # type: ignore

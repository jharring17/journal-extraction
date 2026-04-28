from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Base settings class used to configure values from env
    handling conversion to required types, defaults, etc.
    """

    # ── Anthropic ─────────────────────────────────────────────────────────────
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"
    # Set MOCK_LLM=true (or leave ANTHROPIC_API_KEY empty) to skip real API calls.
    mock_llm: bool = False

    # ── MongoDB ───────────────────────────────────────────────────────────────
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "journals"

    # ── File storage ──────────────────────────────────────────────────────────
    data_directory: str = "./data"

    model_config = SettingsConfigDict(env_file="./.env")


settings = Settings()

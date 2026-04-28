from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Base settings class used to configure values from env
    handling conversion to required types, defaults, etc.
    """

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"
    database_path: str = "./data/journals.db"
    data_directory: str = "./data"
    # Set MOCK_LLM=true (or leave ANTHROPIC_API_KEY empty) to skip real API calls.
    mock_llm: bool = False

    model_config = SettingsConfigDict(env_file="./.env")


settings = Settings()

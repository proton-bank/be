from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_PATH: str = "./proton_bank.db"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-5.4"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    LANCE_DB_PATH: str = "./lance_data"

    JWT_SECRET: str = "change-me-in-prod"
    JWT_ALGORITHM: str = "HS256"

    SYSTEM_USER_ID: str = "00000000-0000-0000-0000-000000000000"
    SYSTEM_ACCOUNT_ID: str = "00000000-0000-0000-0000-000000000001"
    SYSTEM_INITIAL_BALANCE: float = 999_999_999_999

    model_config = {"env_file": ".env"}


settings = Settings()

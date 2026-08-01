from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    GCP_PROJECT_ID: str
    REGION: str
    BQ_DATASET_ID: str
    MODEL_NAME: str
    GEMINI_API_KEY: str

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
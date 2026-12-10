from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://rmg:rmg@127.0.0.1:5432/rmg"
    timepad_token: str = ""
    timepad_base_url: str = "https://api.timepad.ru/v1/events"
    timepad_user_agent: str = "rmg-puls-spb/0.1 (course project)"


settings = Settings()

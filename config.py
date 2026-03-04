from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    anthropic_api_key: str

    twilio_account_sid: str
    twilio_auth_token: str
    twilio_whatsapp_number: str

    swiggy_dineout_url: str = "https://mcp.swiggy.com/dineout"

    port: int = 8000

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
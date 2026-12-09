# Reads secrets from the .env file and checks them at startup.
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    database_url: str
    jwt_secret: str
    brevo_api_key: str                    # emails the verification code
    mail_from: str                        # a sender address verified in Brevo
    google_client_id: str = ""           # from Google Cloud Console (OAuth web client)
    brevo_url: str = "https://api.brevo.com/v3/smtp/email"
    client_origin: str = "http://localhost:5173"
    anthropic_api_key: str = ""     # empty = use the simple stand-in reviewer (development only)
    claude_model: str = "claude-sonnet-5-5"
    cookie_secure: bool = False           # set True when the site is on https

settings = Settings()

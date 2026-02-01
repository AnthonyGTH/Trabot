"""Application settings loaded from environment variables."""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Application configuration."""

    # Telegram
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")

    # OpenAI
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    # Amadeus
    AMADEUS_CLIENT_ID: str = os.getenv("AMADEUS_CLIENT_ID", "")
    AMADEUS_CLIENT_SECRET: str = os.getenv("AMADEUS_CLIENT_SECRET", "")

    # Skyscanner
    SKYSCANNER_API_KEY: str = os.getenv("SKYSCANNER_API_KEY", "")

    # App
    MAX_ACTIVE_SEARCHES_PER_CHAT: int = int(os.getenv("MAX_ACTIVE_SEARCHES_PER_CHAT", "3"))
    DB_PATH: str = os.getenv("DB_PATH", "data/trabot.db")


settings = Settings()

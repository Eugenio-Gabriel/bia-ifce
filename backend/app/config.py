import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv('DATABASE_URL', 'postgresql+psycopg://bibliobot:bibliobot@localhost:5432/bibliobot')
    gemini_api_key: str = os.getenv('GEMINI_API_KEY', '')
    chat_model: str = os.getenv('GEMINI_CHAT_MODEL', 'gemini-3.1-flash-lite')
    embedding_model: str = os.getenv('GEMINI_EMBEDDING_MODEL', 'gemini-embedding-001')
    admin_token: str = os.getenv('ADMIN_TOKEN', '')
    upload_dir: str = os.getenv('UPLOAD_DIR', '/data/uploads')
    max_upload_bytes: int = 20 * 1024 * 1024
    max_chat_chars: int = 2400

settings = Settings()

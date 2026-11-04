import os
import json
from typing import List
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root or backend directory
env_path = Path(__file__).resolve().parent.parent.parent.parent / ".env"
if not env_path.exists():
    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

try:
    from pydantic_settings import BaseSettings
    from pydantic import Field
    class Settings(BaseSettings):
        PORT: int = Field(default=8000, env="PORT")
        HOST: str = Field(default="0.0.0.0", env="HOST")
        ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")
        CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
        
        # LLM Settings
        LLM_BASE_URL: str = Field(default="https://api.openai.com/v1", env="LLM_BASE_URL")
        LLM_API_KEY: str = Field(default="", env="LLM_API_KEY")
        LLM_MODEL: str = Field(default="gpt-4o-mini", env="LLM_MODEL")
        LLM_TEMPERATURE: float = Field(default=0.0, env="LLM_TEMPERATURE")
        LLM_CACHE_DIR: str = Field(default=".cache/llm", env="LLM_CACHE_DIR")
        
        # Storage
        CHROMA_PERSIST_DIRECTORY: str = Field(default="./data/chroma", env="CHROMA_PERSIST_DIRECTORY")
        MEDICAL_DOCS_DIRECTORY: str = Field(default="./data/medical_documents", env="MEDICAL_DOCS_DIRECTORY")

        class Config:
            env_file = ".env"
            extra = "ignore"
except ImportError:
    try:
        from pydantic import BaseSettings, Field
        class Settings(BaseSettings):
            PORT: int = 8000
            HOST: str = "0.0.0.0"
            ENVIRONMENT: str = "development"
            CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
            
            LLM_BASE_URL: str = "https://api.openai.com/v1"
            LLM_API_KEY: str = ""
            LLM_MODEL: str = "gpt-4o-mini"
            LLM_TEMPERATURE: float = 0.0
            LLM_CACHE_DIR: str = ".cache/llm"
            
            CHROMA_PERSIST_DIRECTORY: str = "./data/chroma"
            MEDICAL_DOCS_DIRECTORY: str = "./data/medical_documents"

            class Config:
                env_file = ".env"
    except ImportError:
        class Settings:
            def __init__(self):
                self.PORT = int(os.getenv("PORT", "8000"))
                self.HOST = os.getenv("HOST", "0.0.0.0")
                self.ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
                raw_cors = os.getenv("CORS_ORIGINS", '["http://localhost:5173", "http://127.0.0.1:5173"]')
                try:
                    self.CORS_ORIGINS = json.loads(raw_cors)
                except Exception:
                    self.CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
                self.LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
                self.LLM_API_KEY = os.getenv("LLM_API_KEY", "")
                self.LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
                self.LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.0"))
                self.LLM_CACHE_DIR = os.getenv("LLM_CACHE_DIR", ".cache/llm")
                self.CHROMA_PERSIST_DIRECTORY = os.getenv("CHROMA_PERSIST_DIRECTORY", "./data/chroma")
                self.MEDICAL_DOCS_DIRECTORY = os.getenv("MEDICAL_DOCS_DIRECTORY", "./data/medical_documents")

settings = Settings()

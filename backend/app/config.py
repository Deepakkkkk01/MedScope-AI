import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

class Settings(BaseSettings):
    # App
    PROJECT_NAME: str = "MedScope 2.0"
    VERSION: str = "2.0.0"
    DEBUG: bool = True
    
    # NCBI PubMed
    NCBI_API_KEY: str = ""
    NCBI_EMAIL: str = "medscope.ai.research@gmail.com"
    PUBMED_MAX_RESULTS: int = 35
    CACHE_DIR: str = ".cache_pubmed"
    
    # MedCPT Models
    MEDCPT_DEVICE: str = "cuda"  # fallback to cpu if not available
    MEDCPT_QUERY_ENCODER: str = "ncbi/MedCPT-Query-Encoder"
    MEDCPT_ARTICLE_ENCODER: str = "ncbi/MedCPT-Article-Encoder"
    MEDCPT_CROSS_ENCODER: str = "ncbi/MedCPT-Cross-Encoder"
    
    # Local SLM / LLM
    LLM_PROVIDER: str = "ollama"  # 'ollama', 'openai', 'fallback'
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:7b-instruct"
    
    # Optional OpenAI-compatible endpoint
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"
    
    # Server & CORS
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"
    
    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

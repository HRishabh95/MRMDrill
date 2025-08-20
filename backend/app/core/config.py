"""
Core configuration for MRM Drill simulator.
Supports Azure OpenAI, OpenAI, and Ollama LLM providers.
"""
import os
from enum import Enum
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class LLMProvider(str, Enum):
    AZURE_OPENAI = "azure_openai"
    OPENAI = "openai"
    OLLAMA = "ollama"


class Settings(BaseSettings):
    """Application settings with LLM provider configuration."""
    
    # API Configuration
    api_host: str = Field(default="127.0.0.1", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    
    # LLM Provider Configuration
    llm_provider: LLMProvider = Field(default=LLMProvider.OLLAMA, env="LLM_PROVIDER")
    
    # Azure OpenAI Configuration
    azure_openai_api_key: Optional[str] = Field(default=None, env="AZURE_OPENAI_API_KEY")
    azure_openai_endpoint: Optional[str] = Field(default=None, env="AZURE_OPENAI_ENDPOINT")
    azure_openai_api_version: str = Field(default="2024-02-15-preview", env="AZURE_OPENAI_API_VERSION")
    azure_deployment_name: str = Field(default="gpt-4o-mini", env="AZURE_DEPLOYMENT_NAME")
    
    # OpenAI Configuration
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", env="OPENAI_MODEL")
    
    # Ollama Configuration
    ollama_base_url: str = Field(default="http://localhost:11434", env="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="llama3.1:8b", env="OLLAMA_MODEL")
    
    # Application Configuration
    debug: bool = Field(default=True, env="DEBUG")
    cors_origins: list[str] = Field(default=["http://localhost:3000"], env="CORS_ORIGINS")
    
    # Storage Configuration (in-memory for now)
    max_stored_cards: int = Field(default=100, env="MAX_STORED_CARDS")
    
    # API Keys
    serper_api_key: Optional[str] = Field(default=None, env="SERPER_API_KEY")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_llm_config() -> dict:
    """Get LLM configuration based on selected provider."""
    if settings.llm_provider == LLMProvider.AZURE_OPENAI:
        if not settings.azure_openai_api_key or not settings.azure_openai_endpoint:
            raise ValueError("Azure OpenAI configuration incomplete. Set AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT")
        return {
            "provider": "azure_openai",
            "api_key": settings.azure_openai_api_key,
            "endpoint": settings.azure_openai_endpoint,
            "api_version": settings.azure_openai_api_version,
            "deployment_name": settings.azure_deployment_name,
        }
    elif settings.llm_provider == LLMProvider.OPENAI:
        if not settings.openai_api_key:
            raise ValueError("OpenAI configuration incomplete. Set OPENAI_API_KEY")
        return {
            "provider": "openai",
            "api_key": settings.openai_api_key,
            "model": settings.openai_model,
        }
    elif settings.llm_provider == LLMProvider.OLLAMA:
        return {
            "provider": "ollama",
            "base_url": settings.ollama_base_url,
            "model": settings.ollama_model,
        }
    else:
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")

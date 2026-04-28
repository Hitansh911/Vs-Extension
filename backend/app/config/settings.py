"""
Application Settings
Central configuration using Pydantic
"""

import os
from typing import List, Optional, Dict
from pydantic_settings import BaseSettings
from pydantic import Field, validator

class Settings(BaseSettings):
    """Application settings"""
    
    # API Settings
    API_HOST: str = Field("0.0.0.0", env="API_HOST")
    API_PORT: int = Field(8000, env="API_PORT")
    DEBUG: bool = Field(True, env="DEBUG")
    API_PREFIX: str = "/api/v1"
    
    # Model Settings
    MODEL_NAME: str = Field("codellama/CodeLlama-7b-Instruct-hf", env="MODEL_NAME")
    MODEL_CACHE_DIR: str = Field("./data/models_storage", env="MODEL_CACHE_DIR")
    USE_GPU: bool = Field(True, env="USE_GPU")
    MAX_TOKENS: int = Field(2048, env="MAX_TOKENS")
    TEMPERATURE: float = Field(0.7, env="TEMPERATURE")
    
    # Database Settings
    REDIS_URL: str = Field("redis://localhost:6379", env="REDIS_URL")
    DATABASE_URL: Optional[str] = Field(None, env="DATABASE_URL")
    
    # Cache Settings
    CACHE_ENABLED: bool = Field(True, env="CACHE_ENABLED")
    CACHE_TTL: int = Field(3600, env="CACHE_TTL")  # 1 hour
    
    # CORS Settings
    CORS_ORIGINS: List[str] = Field(["*"], env="CORS_ORIGINS")
    CORS_METHODS: List[str] = Field(["GET", "POST", "PUT", "DELETE", "OPTIONS"])
    CORS_HEADERS: List[str] = Field(["*"])
    
    # Security Settings
    SECRET_KEY: str = Field("your-secret-key-change-in-production", env="SECRET_KEY")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = Field(False, env="RATE_LIMIT_ENABLED")
    RATE_LIMIT_REQUESTS: int = Field(100, env="RATE_LIMIT_REQUESTS")
    RATE_LIMIT_PERIOD: int = Field(3600, env="RATE_LIMIT_PERIOD")  # 1 hour
    
    # Feature Flags
    ENABLE_REAL_TIME_ANALYSIS: bool = Field(False, env="ENABLE_REAL_TIME_ANALYSIS")
    ENABLE_BATCH_PROCESSING: bool = Field(True, env="ENABLE_BATCH_PROCESSING")
    ENABLE_ADVANCED_VISUALIZATIONS: bool = Field(True, env="ENABLE_ADVANCED_VISUALIZATIONS")
    
    # Logging
    LOG_LEVEL: str = Field("INFO", env="LOG_LEVEL")
    LOG_FORMAT: str = Field("detailed", env="LOG_FORMAT")
    
    # External APIs
    HUGGINGFACE_TOKEN: Optional[str] = Field(None, env="HUGGINGFACE_TOKEN")
    OPENAI_API_KEY: Optional[str] = Field(None, env="OPENAI_API_KEY")
    
    # Metrics
    ENABLE_METRICS: bool = Field(True, env="ENABLE_METRICS")
    METRICS_PORT: int = Field(9090, env="METRICS_PORT")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        
        @classmethod
        def customise_sources(cls, init_settings, env_settings, file_secret_settings):
            return env_settings, init_settings, file_secret_settings

# Create global settings instance
settings = Settings()
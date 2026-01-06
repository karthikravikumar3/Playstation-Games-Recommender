"""Configuration management for the PS5 Games Recommender."""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # PSN API Configuration
    psn_api_key: str
    psn_api_base_url: str = "https://m.np.playstation.net/api"
    
    # Vector Store Configuration
    vector_store_type: str = "milvus"  # milvus or pinecone
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    milvus_collection_name: str = "ps5_games"
    
    # Pinecone Configuration (optional)
    pinecone_api_key: Optional[str] = None
    pinecone_environment: Optional[str] = None
    pinecone_index_name: str = "ps5-games"
    
    # Embedding Configuration
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384  # Dimension for all-MiniLM-L6-v2
    
    # Recommendation Configuration
    recommendation_top_k: int = 10
    
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


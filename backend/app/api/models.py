"""Pydantic models for API requests and responses."""
from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class UserProfile(BaseModel):
    """User profile response model."""
    user_id: str
    username: str
    avatar: Optional[str] = None
    total_games: int = 0


class Game(BaseModel):
    """Game data model."""
    game_id: str
    title: str
    genre: Optional[str] = None
    description: Optional[str] = None
    platform: str = "PS5"
    playtime: Optional[int] = None
    last_played: Optional[str] = None
    rating: Optional[float] = None


class Recommendation(BaseModel):
    """Game recommendation model."""
    game_id: str
    title: str
    genre: Optional[str] = None
    description: Optional[str] = None
    platform: str = "PS5"
    similarity: float


class RecommendationsResponse(BaseModel):
    """Recommendations response model."""
    game_id: str
    game_title: str
    recommendations: List[Recommendation]


class SyncRequest(BaseModel):
    """Sync request model."""
    user_id: Optional[str] = None


class RecommendationRequest(BaseModel):
    """Recommendation request model."""
    game_id: str
    user_id: Optional[str] = None
    top_k: int = 10


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    message: str


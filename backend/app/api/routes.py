"""FastAPI routes for the PS5 Games Recommender API."""
import asyncio
import logging
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse

from .models import (
    UserProfile,
    Game,
    RecommendationsResponse,
    RecommendationRequest,
    SyncRequest,
    HealthResponse,
)
from ..services.message_bus import MessageBus
from ..services.embedding_service import EmbeddingService
from ..services.vector_store import VectorStore
from ..config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["PS5 Games Recommender"])

# Global state (will be initialized in main.py)
message_bus: Optional[MessageBus] = None
embedding_service: Optional[EmbeddingService] = None
vector_store: Optional[VectorStore] = None
user_profiles: Dict[str, Dict[str, Any]] = {}
user_games: Dict[str, List[Dict[str, Any]]] = {}
recommendation_results: Dict[str, Dict[str, Any]] = {}  # key: f"{game_id}_{user_id}" -> result


def set_services(
    mb: MessageBus,
    emb_svc: EmbeddingService,
    vs: VectorStore
):
    """Set the service instances.
    
    Args:
        mb: Message bus instance
        emb_svc: Embedding service instance
        vs: Vector store instance
    """
    global message_bus, embedding_service, vector_store
    message_bus = mb
    embedding_service = emb_svc
    vector_store = vs


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        message="PS5 Games Recommender API is running"
    )


@router.get("/user/profile", response_model=UserProfile)
async def get_user_profile(user_id: Optional[str] = None):
    """Get user profile and recent games.
    
    Args:
        user_id: Optional user ID, defaults to current user
    """
    if not message_bus:
        raise HTTPException(status_code=503, detail="Service not initialized")
        
    # Get user profile from cache or trigger sync
    profile_key = user_id or "current"
    
    if profile_key not in user_profiles:
        # Trigger sync if not cached
        await message_bus.publish("sync_user_data", {
            "from": "api",
            "type": "sync_user_data",
            "data": {"user_id": user_id}
        })
        
        # Wait a bit for response
        await asyncio.sleep(2)
        
    profile = user_profiles.get(profile_key, {})
    if not profile:
        raise HTTPException(status_code=404, detail="User profile not found")
        
    return UserProfile(**profile)


@router.get("/user/games", response_model=List[Game])
async def get_user_games(user_id: Optional[str] = None):
    """Get list of games user has played.
    
    Args:
        user_id: Optional user ID
    """
    if not message_bus:
        raise HTTPException(status_code=503, detail="Service not initialized")
        
    profile_key = user_id or "current"
    games = user_games.get(profile_key, [])
    
    return [Game(**game) for game in games]


@router.post("/user/sync")
async def sync_user_data(request: SyncRequest, background_tasks: BackgroundTasks):
    """Trigger sync of user data from PSN API.
    
    Args:
        request: Sync request with optional user_id
        background_tasks: FastAPI background tasks
    """
    if not message_bus:
        raise HTTPException(status_code=503, detail="Service not initialized")
        
    # Publish sync message
    await message_bus.publish("sync_user_data", {
        "from": "api",
        "type": "sync_user_data",
        "data": {"user_id": request.user_id}
    })
    
    return {"status": "sync_initiated", "message": "User data sync started"}


@router.get("/games/{game_id}/recommendations", response_model=RecommendationsResponse)
async def get_recommendations(game_id: str, user_id: Optional[str] = None, top_k: int = 10):
    """Get game recommendations based on a specific game.
    
    Args:
        game_id: ID of the game to get recommendations for
        user_id: Optional user ID to filter out played games
        top_k: Number of recommendations to return
    """
    if not message_bus or not vector_store:
        raise HTTPException(status_code=503, detail="Service not initialized")
        
    recommendation_key = f"{game_id}_{user_id or 'none'}"
    
    # Publish recommendation request
    await message_bus.publish("recommendation_request", {
        "from": "api",
        "type": "recommendation_request",
        "data": {
            "game_id": game_id,
            "user_id": user_id,
            "top_k": top_k
        }
    })
    
    # Wait for response (poll the results dictionary)
    max_wait = 10.0  # seconds
    wait_interval = 0.2  # seconds
    waited = 0.0
    
    while waited < max_wait:
        if recommendation_key in recommendation_results:
            result = recommendation_results.pop(recommendation_key)
            
            # Get game title
            game = await vector_store.get_game(game_id)
            game_title = game.get("title", "Unknown") if game else "Unknown"
            
            return RecommendationsResponse(
                game_id=game_id,
                game_title=game_title,
                recommendations=result.get("recommendations", [])
            )
        
        await asyncio.sleep(wait_interval)
        waited += wait_interval
    
    raise HTTPException(status_code=504, detail="Recommendation request timed out")


async def handle_recommendation_response(message: Dict[str, Any]):
    """Handle recommendation response from agent.
    
    Args:
        message: Message from recommendation agent
    """
    data = message.get("data", {})
    game_id = data.get("game_id")
    user_id = data.get("user_id")
    recommendation_key = f"{game_id}_{user_id or 'none'}"
    recommendation_results[recommendation_key] = data


async def handle_user_profile_response(message: Dict[str, Any]):
    """Handle user profile response from agent.
    
    Args:
        message: Message from PS5 agent
    """
    data = message.get("data", {})
    user_id = data.get("user_id", "current")
    user_profiles[user_id] = data


async def handle_game_data_response(message: Dict[str, Any]):
    """Handle game data response from agent.
    
    Args:
        message: Message from PS5 agent
    """
    data = message.get("data", {})
    user_id = data.get("user_id", "current")
    
    if user_id not in user_games:
        user_games[user_id] = []
        
    # Add game if not already present
    game_id = data.get("game_id")
    if game_id and not any(g.get("game_id") == game_id for g in user_games[user_id]):
        user_games[user_id].append(data)


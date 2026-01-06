"""Recommendation agent for similarity-based game recommendations."""
import logging
from typing import Dict, Any, List, Optional
from .base import BaseAgent
from ..services.embedding_service import EmbeddingService
from ..services.vector_store import VectorStore
from ..utils.helpers import create_game_embedding_text
from ..config import settings

logger = logging.getLogger(__name__)


class RecommendationAgent(BaseAgent):
    """Agent responsible for generating game recommendations."""
    
    def __init__(
        self, 
        message_bus, 
        embedding_service: EmbeddingService, 
        vector_store: VectorStore
    ):
        """Initialize the recommendation agent.
        
        Args:
            message_bus: Message bus instance
            embedding_service: Embedding service instance
            vector_store: Vector store instance
        """
        super().__init__("recommendation_agent", message_bus)
        self.embedding_service = embedding_service
        self.vector_store = vector_store
        self.user_played_games: Dict[str, List[str]] = {}  # user_id -> [game_ids]
        
    async def handle_message(self, message: Dict[str, Any]):
        """Handle incoming messages."""
        msg_type = message.get("type")
        data = message.get("data", {})
        
        if msg_type == "recommendation_request":
            await self._process_recommendation_request(data)
        elif msg_type == "user_profile":
            # Track user's played games
            user_id = data.get("user_id")
            if user_id:
                self.user_played_games[user_id] = []
        elif msg_type == "game_data":
            # Track that user has played this game
            user_id = data.get("user_id")  # May need to pass user_id in game_data
            game_id = data.get("game_id")
            if user_id and game_id:
                if user_id not in self.user_played_games:
                    self.user_played_games[user_id] = []
                if game_id not in self.user_played_games[user_id]:
                    self.user_played_games[user_id].append(game_id)
        else:
            logger.warning(f"Unknown message type: {msg_type}")
            
    async def _process_recommendation_request(self, data: Dict[str, Any]):
        """Process a recommendation request.
        
        Args:
            data: Request data containing game_id and optional user_id
        """
        try:
            game_id = data.get("game_id")
            user_id = data.get("user_id")
            top_k = data.get("top_k", settings.recommendation_top_k)
            
            if not game_id:
                logger.warning("Recommendation request missing game_id")
                await self.publish_message("recommendation_error", {
                    "error": "Missing game_id"
                })
                return
                
            logger.info(f"Generating recommendations for game {game_id}")
            
            # Get the game data
            game = await self.vector_store.get_game(game_id)
            if not game:
                logger.warning(f"Game {game_id} not found in vector store")
                await self.publish_message("recommendation_error", {
                    "game_id": game_id,
                    "error": "Game not found"
                })
                return
                
            # Create embedding for the game
            embedding_text = create_game_embedding_text(game)
            query_embedding = self.embedding_service.encode_single(embedding_text)
            
            if not query_embedding:
                logger.error(f"Failed to generate query embedding for {game_id}")
                await self.publish_message("recommendation_error", {
                    "game_id": game_id,
                    "error": "Failed to generate embedding"
                })
                return
                
            # Get list of played games to exclude
            exclude_ids = None
            if user_id and user_id in self.user_played_games:
                exclude_ids = self.user_played_games[user_id]
                # Also exclude the query game itself
                if game_id not in exclude_ids:
                    exclude_ids.append(game_id)
            else:
                exclude_ids = [game_id]  # At least exclude the query game
                
            # Perform similarity search
            recommendations = await self.vector_store.similarity_search(
                query_embedding=query_embedding,
                top_k=top_k,
                exclude_ids=exclude_ids
            )
            
            # Publish recommendations
            await self.publish_message("recommendations", {
                "game_id": game_id,
                "user_id": user_id,
                "recommendations": recommendations,
            })
            
            logger.info(f"Generated {len(recommendations)} recommendations for game {game_id}")
            
        except Exception as e:
            logger.error(f"Error processing recommendation request: {e}", exc_info=True)
            await self.publish_message("recommendation_error", {
                "game_id": data.get("game_id"),
                "error": str(e)
            })
            
    def set_user_played_games(self, user_id: str, game_ids: List[str]):
        """Set the list of games a user has played.
        
        Args:
            user_id: User identifier
            game_ids: List of game IDs the user has played
        """
        self.user_played_games[user_id] = game_ids


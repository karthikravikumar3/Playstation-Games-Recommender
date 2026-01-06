"""Embedding agent for generating vector embeddings."""
import logging
from typing import Dict, Any
from .base import BaseAgent
from ..services.embedding_service import EmbeddingService
from ..services.vector_store import VectorStore
from ..utils.helpers import create_game_embedding_text
from ..config import settings

logger = logging.getLogger(__name__)


class EmbeddingAgent(BaseAgent):
    """Agent responsible for generating vector embeddings and storing them."""
    
    def __init__(self, message_bus, embedding_service: EmbeddingService, vector_store: VectorStore):
        """Initialize the embedding agent.
        
        Args:
            message_bus: Message bus instance
            embedding_service: Embedding service instance
            vector_store: Vector store instance
        """
        super().__init__("embedding_agent", message_bus)
        self.embedding_service = embedding_service
        self.vector_store = vector_store
        
    async def handle_message(self, message: Dict[str, Any]):
        """Handle incoming messages."""
        msg_type = message.get("type")
        data = message.get("data", {})
        
        if msg_type == "game_data":
            await self._process_game_data(data)
        elif msg_type == "embedding_request":
            await self._process_embedding_request(data)
        else:
            logger.warning(f"Unknown message type: {msg_type}")
            
    async def _process_game_data(self, game_data: Dict[str, Any]):
        """Process game data and generate embeddings.
        
        Args:
            game_data: Game data dictionary
        """
        try:
            game_id = game_data.get("game_id")
            if not game_id:
                logger.warning("Game data missing game_id")
                return
                
            logger.info(f"Processing game data for {game_id}")
            
            # Create text representation for embedding
            embedding_text = create_game_embedding_text(game_data)
            
            # Generate embedding
            embedding = self.embedding_service.encode_single(embedding_text)
            
            if not embedding:
                logger.error(f"Failed to generate embedding for {game_id}")
                return
                
            # Prepare metadata
            metadata = {
                "title": game_data.get("title", ""),
                "genre": game_data.get("genre", ""),
                "description": game_data.get("description", ""),
                "platform": game_data.get("platform", "PS5"),
            }
            
            # Store in vector database
            await self.vector_store.store_embedding(game_id, embedding, metadata)
            
            # Publish completion message
            await self.publish_message("embedding_complete", {
                "game_id": game_id,
                "title": metadata["title"],
            })
            
            logger.info(f"Generated and stored embedding for {game_id}")
            
        except Exception as e:
            logger.error(f"Error processing game data: {e}", exc_info=True)
            await self.publish_message("embedding_error", {
                "game_id": game_data.get("game_id"),
                "error": str(e)
            })
            
    async def _process_embedding_request(self, data: Dict[str, Any]):
        """Process a direct embedding request.
        
        Args:
            data: Request data containing game information
        """
        await self._process_game_data(data)


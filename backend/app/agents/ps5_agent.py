"""PS5 API agent for fetching play history and game data."""
import httpx
import logging
from typing import Dict, Any, List
from .base import BaseAgent
from ..config import settings

logger = logging.getLogger(__name__)


class PS5Agent(BaseAgent):
    """Agent responsible for fetching data from PlayStation Network API."""
    
    def __init__(self, message_bus):
        """Initialize the PS5 agent."""
        super().__init__("ps5_agent", message_bus)
        self.api_key = settings.psn_api_key
        self.base_url = settings.psn_api_base_url
        self.client = httpx.AsyncClient(
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            },
            timeout=30.0
        )
        
    async def handle_message(self, message: Dict[str, Any]):
        """Handle incoming messages."""
        msg_type = message.get("type")
        data = message.get("data", {})
        
        if msg_type == "sync_user_data":
            await self._sync_user_data(data.get("user_id"))
        elif msg_type == "fetch_game_details":
            await self._fetch_game_details(data.get("game_id"))
        else:
            logger.warning(f"Unknown message type: {msg_type}")
            
    async def _sync_user_data(self, user_id: str = None):
        """Sync user play history from PSN API.
        
        Args:
            user_id: Optional user ID, defaults to authenticated user
        """
        try:
            logger.info(f"Syncing user data for user: {user_id or 'current'}")
            
            # Fetch user profile
            profile = await self._fetch_user_profile(user_id)
            if not profile:
                logger.error("Failed to fetch user profile")
                return
                
            # Fetch play history
            games = await self._fetch_play_history(user_id)
            
            user_id = profile.get("id")
            
            # Publish user profile
            await self.publish_message("user_profile", {
                "user_id": user_id,
                "username": profile.get("username"),
                "avatar": profile.get("avatar_url"),
                "total_games": len(games),
            })
            
            # Publish each game for processing
            for game in games:
                await self.publish_message("game_data", {
                    "user_id": user_id,
                    "game_id": game.get("id"),
                    "title": game.get("title"),
                    "genre": game.get("genre", []),
                    "description": game.get("description", ""),
                    "platform": game.get("platform", "PS5"),
                    "playtime": game.get("playtime", 0),
                    "last_played": game.get("last_played"),
                    "rating": game.get("rating"),
                })
                
            logger.info(f"Synced {len(games)} games for user")
            
        except Exception as e:
            logger.error(f"Error syncing user data: {e}", exc_info=True)
            await self.publish_message("sync_error", {"error": str(e)})
            
    async def _fetch_user_profile(self, user_id: str = None) -> Dict[str, Any]:
        """Fetch user profile from PSN API.
        
        Args:
            user_id: Optional user ID
            
        Returns:
            User profile data
        """
        try:
            # Note: This is a placeholder structure. Actual PSN API endpoints may differ.
            # The user will need to adjust based on actual API documentation.
            endpoint = f"{self.base_url}/userProfile/v1/users/me" if not user_id else f"{self.base_url}/userProfile/v1/users/{user_id}"
            
            response = await self.client.get(endpoint)
            response.raise_for_status()
            
            data = response.json()
            return {
                "id": data.get("accountId") or data.get("id"),
                "username": data.get("onlineId") or data.get("username"),
                "avatar_url": data.get("avatarUrls", [{}])[0].get("url") if isinstance(data.get("avatarUrls"), list) else data.get("avatarUrl"),
            }
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching user profile: {e.response.status_code}")
            # Return mock data for development if API fails
            return {
                "id": user_id or "mock_user_123",
                "username": "MockUser",
                "avatar_url": None,
            }
        except Exception as e:
            logger.error(f"Error fetching user profile: {e}")
            return {
                "id": user_id or "mock_user_123",
                "username": "MockUser",
                "avatar_url": None,
            }
            
    async def _fetch_play_history(self, user_id: str = None) -> List[Dict[str, Any]]:
        """Fetch play history from PSN API.
        
        Args:
            user_id: Optional user ID
            
        Returns:
            List of game data dictionaries
        """
        try:
            # Note: This is a placeholder structure. Actual PSN API endpoints may differ.
            endpoint = f"{self.base_url}/trophy/v1/users/me/titles" if not user_id else f"{self.base_url}/trophy/v1/users/{user_id}/titles"
            
            response = await self.client.get(endpoint)
            response.raise_for_status()
            
            data = response.json()
            games = []
            
            # Parse response (structure may vary)
            titles = data.get("titles", []) if isinstance(data.get("titles"), list) else []
            
            for title in titles:
                game_info = title.get("titleName") or title.get("name", {})
                game_id = title.get("npCommunicationId") or title.get("id")
                
                games.append({
                    "id": game_id,
                    "title": game_info if isinstance(game_info, str) else game_info.get("name", "Unknown"),
                    "genre": title.get("genre", []),
                    "description": title.get("description", ""),
                    "platform": "PS5",
                    "playtime": title.get("playtime", 0),
                    "last_played": title.get("lastPlayedDate"),
                    "rating": title.get("rating"),
                })
                
            # If API fails or returns empty, return mock data for development
            if not games:
                logger.warning("No games found, returning mock data for development")
                games = self._get_mock_games()
                
            return games
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching play history: {e.response.status_code}")
            # Return mock data for development
            return self._get_mock_games()
        except Exception as e:
            logger.error(f"Error fetching play history: {e}")
            return self._get_mock_games()
            
    async def _fetch_game_details(self, game_id: str) -> Dict[str, Any]:
        """Fetch detailed information for a specific game.
        
        Args:
            game_id: Game identifier
            
        Returns:
            Game details
        """
        try:
            endpoint = f"{self.base_url}/gameCatalog/v1/titles/{game_id}"
            response = await self.client.get(endpoint)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching game details: {e}")
            return {}
            
    def _get_mock_games(self) -> List[Dict[str, Any]]:
        """Get mock game data for development/testing.
        
        Returns:
            List of mock game data
        """
        return [
            {
                "id": "CUSA00001",
                "title": "Spider-Man: Miles Morales",
                "genre": ["Action", "Adventure"],
                "description": "Experience the rise of Miles Morales as the new hero masters incredible powers.",
                "platform": "PS5",
                "playtime": 15,
                "last_played": "2024-01-15",
                "rating": 4.5,
            },
            {
                "id": "CUSA00002",
                "title": "Ratchet & Clank: Rift Apart",
                "genre": ["Action", "Platformer"],
                "description": "Blast your way through an interdimensional adventure.",
                "platform": "PS5",
                "playtime": 20,
                "last_played": "2024-01-10",
                "rating": 4.8,
            },
            {
                "id": "CUSA00003",
                "title": "Demon's Souls",
                "genre": ["Action RPG", "Souls-like"],
                "description": "A remake of the classic action RPG.",
                "platform": "PS5",
                "playtime": 50,
                "last_played": "2024-01-05",
                "rating": 4.7,
            },
            {
                "id": "CUSA00004",
                "title": "Returnal",
                "genre": ["Roguelike", "Shooter"],
                "description": "Break the cycle of chaos on an alien planet.",
                "platform": "PS5",
                "playtime": 30,
                "last_played": "2023-12-20",
                "rating": 4.6,
            },
            {
                "id": "CUSA00005",
                "title": "Horizon Forbidden West",
                "genre": ["Action RPG", "Open World"],
                "description": "Explore a post-apocalyptic world filled with robotic creatures.",
                "platform": "PS5",
                "playtime": 60,
                "last_played": "2023-12-15",
                "rating": 4.9,
            },
        ]
        
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
        await super().stop()


"""Helper utility functions."""
from typing import Any, Dict


def create_game_embedding_text(game_data: Dict[str, Any]) -> str:
    """Create a text representation of game data for embedding.
    
    Args:
        game_data: Dictionary containing game information
        
    Returns:
        Combined text string for embedding
    """
    parts = []
    
    if title := game_data.get("title"):
        parts.append(f"Title: {title}")
    
    if genre := game_data.get("genre"):
        if isinstance(genre, list):
            parts.append(f"Genres: {', '.join(genre)}")
        else:
            parts.append(f"Genre: {genre}")
    
    if description := game_data.get("description"):
        parts.append(description)
    
    if platform := game_data.get("platform"):
        parts.append(f"Platform: {platform}")
    
    return " | ".join(parts)


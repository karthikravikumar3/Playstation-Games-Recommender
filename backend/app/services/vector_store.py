"""Vector store abstraction supporting Milvus and Pinecone."""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class VectorStore(ABC):
    """Abstract base class for vector store implementations."""
    
    @abstractmethod
    async def initialize(self):
        """Initialize the vector store connection."""
        pass
        
    @abstractmethod
    async def store_embedding(self, game_id: str, embedding: List[float], metadata: Dict[str, Any]):
        """Store a game embedding with metadata.
        
        Args:
            game_id: Unique identifier for the game
            embedding: Vector embedding
            metadata: Game metadata (title, genre, etc.)
        """
        pass
        
    @abstractmethod
    async def similarity_search(
        self, 
        query_embedding: List[float], 
        top_k: int = 10,
        exclude_ids: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Perform similarity search.
        
        Args:
            query_embedding: Query vector embedding
            top_k: Number of results to return
            exclude_ids: List of game IDs to exclude from results
            
        Returns:
            List of similar games with metadata and similarity scores
        """
        pass
        
    @abstractmethod
    async def get_game(self, game_id: str) -> Optional[Dict[str, Any]]:
        """Get a game by ID.
        
        Args:
            game_id: Unique identifier for the game
            
        Returns:
            Game data with embedding and metadata, or None if not found
        """
        pass
        
    @abstractmethod
    async def delete_game(self, game_id: str) -> bool:
        """Delete a game from the vector store.
        
        Args:
            game_id: Unique identifier for the game
            
        Returns:
            True if deleted, False otherwise
        """
        pass
        
    @abstractmethod
    async def close(self):
        """Close the vector store connection."""
        pass


class MilvusVectorStore(VectorStore):
    """Milvus vector store implementation."""
    
    def __init__(
        self, 
        host: str = "localhost", 
        port: int = 19530,
        collection_name: str = "ps5_games",
        dimension: int = 384
    ):
        """Initialize Milvus vector store.
        
        Args:
            host: Milvus server host
            port: Milvus server port
            collection_name: Name of the collection
            dimension: Dimension of the embeddings
        """
        self.host = host
        self.port = port
        self.collection_name = collection_name
        self.dimension = dimension
        self.client = None
        self.collection = None
        
    async def initialize(self):
        """Initialize Milvus connection and create collection if needed."""
        try:
            from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility
            
            # Connect to Milvus
            connections.connect(
                alias="default",
                host=self.host,
                port=self.port
            )
            self.client = connections.get_connection_addr("default")
            
            # Check if collection exists
            if utility.has_collection(self.collection_name):
                logger.info(f"Collection {self.collection_name} already exists")
                self.collection = Collection(self.collection_name)
            else:
                # Create collection schema
                fields = [
                    FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=255),
                    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=self.dimension),
                    FieldSchema(name="title", dtype=DataType.VARCHAR, max_length=500),
                    FieldSchema(name="genre", dtype=DataType.VARCHAR, max_length=500),
                    FieldSchema(name="description", dtype=DataType.VARCHAR, max_length=2000),
                    FieldSchema(name="platform", dtype=DataType.VARCHAR, max_length=100),
                ]
                schema = CollectionSchema(fields, "PS5 Games Collection")
                self.collection = Collection(self.collection_name, schema)
                logger.info(f"Created collection {self.collection_name}")
                
            # Create index if not exists
            if not self.collection.has_index():
                index_params = {
                    "metric_type": "COSINE",
                    "index_type": "IVF_FLAT",
                    "params": {"nlist": 128}
                }
                self.collection.create_index("embedding", index_params)
                logger.info("Created index on embedding field")
                
            # Load collection
            self.collection.load()
            logger.info("Milvus vector store initialized")
            
        except Exception as e:
            logger.error(f"Error initializing Milvus: {e}")
            raise
            
    async def store_embedding(self, game_id: str, embedding: List[float], metadata: Dict[str, Any]):
        """Store a game embedding with metadata."""
        if not self.collection:
            raise RuntimeError("Collection not initialized")
            
        try:
            data = [{
                "id": game_id,
                "embedding": embedding,
                "title": metadata.get("title", ""),
                "genre": metadata.get("genre", ""),
                "description": metadata.get("description", ""),
                "platform": metadata.get("platform", "PS5"),
            }]
            
            self.collection.insert(data)
            self.collection.flush()
            logger.debug(f"Stored embedding for game {game_id}")
            
        except Exception as e:
            logger.error(f"Error storing embedding: {e}")
            raise
            
    async def similarity_search(
        self, 
        query_embedding: List[float], 
        top_k: int = 10,
        exclude_ids: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Perform similarity search."""
        if not self.collection:
            raise RuntimeError("Collection not initialized")
            
        try:
            search_params = {"metric_type": "COSINE", "params": {"nprobe": 10}}
            
            # Perform search
            results = self.collection.search(
                data=[query_embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k * 2 if exclude_ids else top_k,  # Get more results to filter
                output_fields=["title", "genre", "description", "platform"]
            )
            
            # Process results
            games = []
            seen_ids = set()
            
            for hits in results:
                for hit in hits:
                    # Get game ID - handle both attribute and dict access
                    game_id = hit.id if hasattr(hit, 'id') else hit.get('id')
                    
                    # Skip excluded games
                    if exclude_ids and game_id in exclude_ids:
                        continue
                        
                    # Skip duplicates
                    if game_id in seen_ids:
                        continue
                    seen_ids.add(game_id)
                    
                    # Get entity data - handle both attribute and dict access
                    if hasattr(hit, 'entity'):
                        entity = hit.entity
                        title = entity.get("title", "") if isinstance(entity, dict) else getattr(entity, "title", "")
                        genre = entity.get("genre", "") if isinstance(entity, dict) else getattr(entity, "genre", "")
                        description = entity.get("description", "") if isinstance(entity, dict) else getattr(entity, "description", "")
                        platform = entity.get("platform", "PS5") if isinstance(entity, dict) else getattr(entity, "platform", "PS5")
                    else:
                        # Fallback if entity structure is different
                        title = hit.get("title", "") if isinstance(hit, dict) else ""
                        genre = hit.get("genre", "") if isinstance(hit, dict) else ""
                        description = hit.get("description", "") if isinstance(hit, dict) else ""
                        platform = hit.get("platform", "PS5") if isinstance(hit, dict) else "PS5"
                    
                    # Get similarity score
                    score = hit.score if hasattr(hit, 'score') else hit.get('score', 0.0)
                    
                    games.append({
                        "game_id": game_id,
                        "title": title,
                        "genre": genre,
                        "description": description,
                        "platform": platform,
                        "similarity": float(score),
                    })
                    
                    if len(games) >= top_k:
                        break
                        
            return games[:top_k]
            
        except Exception as e:
            logger.error(f"Error performing similarity search: {e}")
            raise
            
    async def get_game(self, game_id: str) -> Optional[Dict[str, Any]]:
        """Get a game by ID."""
        if not self.collection:
            raise RuntimeError("Collection not initialized")
            
        try:
            results = self.collection.query(
                expr=f'id == "{game_id}"',
                output_fields=["title", "genre", "description", "platform"]
            )
            
            # Milvus query returns a list of dictionaries
            if results and len(results) > 0:
                result = results[0] if isinstance(results[0], dict) else results[0].__dict__
                return {
                    "game_id": game_id,
                    "title": result.get("title", ""),
                    "genre": result.get("genre", ""),
                    "description": result.get("description", ""),
                    "platform": result.get("platform", "PS5"),
                }
            return None
            
        except Exception as e:
            logger.error(f"Error getting game: {e}")
            return None
            
    async def delete_game(self, game_id: str) -> bool:
        """Delete a game from the vector store."""
        if not self.collection:
            raise RuntimeError("Collection not initialized")
            
        try:
            self.collection.delete(expr=f'id == "{game_id}"')
            self.collection.flush()
            logger.debug(f"Deleted game {game_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting game: {e}")
            return False
            
    async def close(self):
        """Close the Milvus connection."""
        try:
            from pymilvus import connections
            connections.disconnect("default")
            logger.info("Milvus connection closed")
        except Exception as e:
            logger.error(f"Error closing Milvus connection: {e}")


class PineconeVectorStore(VectorStore):
    """Pinecone vector store implementation."""
    
    def __init__(
        self,
        api_key: str,
        environment: str,
        index_name: str = "ps5-games",
        dimension: int = 384
    ):
        """Initialize Pinecone vector store.
        
        Args:
            api_key: Pinecone API key
            environment: Pinecone environment
            index_name: Name of the index
            dimension: Dimension of the embeddings
        """
        self.api_key = api_key
        self.environment = environment
        self.index_name = index_name
        self.dimension = dimension
        self.index = None
        
    async def initialize(self):
        """Initialize Pinecone connection and create index if needed."""
        try:
            import pinecone
            
            # Initialize Pinecone
            pinecone.init(api_key=self.api_key, environment=self.environment)
            
            # Check if index exists
            if self.index_name not in pinecone.list_indexes():
                # Create index
                pinecone.create_index(
                    name=self.index_name,
                    dimension=self.dimension,
                    metric="cosine"
                )
                logger.info(f"Created Pinecone index {self.index_name}")
            else:
                logger.info(f"Pinecone index {self.index_name} already exists")
                
            # Connect to index
            self.index = pinecone.Index(self.index_name)
            logger.info("Pinecone vector store initialized")
            
        except Exception as e:
            logger.error(f"Error initializing Pinecone: {e}")
            raise
            
    async def store_embedding(self, game_id: str, embedding: List[float], metadata: Dict[str, Any]):
        """Store a game embedding with metadata."""
        if not self.index:
            raise RuntimeError("Index not initialized")
            
        try:
            vectors = [{
                "id": game_id,
                "values": embedding,
                "metadata": {
                    "title": metadata.get("title", ""),
                    "genre": metadata.get("genre", ""),
                    "description": metadata.get("description", ""),
                    "platform": metadata.get("platform", "PS5"),
                }
            }]
            
            self.index.upsert(vectors=vectors)
            logger.debug(f"Stored embedding for game {game_id}")
            
        except Exception as e:
            logger.error(f"Error storing embedding: {e}")
            raise
            
    async def similarity_search(
        self, 
        query_embedding: List[float], 
        top_k: int = 10,
        exclude_ids: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Perform similarity search."""
        if not self.index:
            raise RuntimeError("Index not initialized")
            
        try:
            # Query with filter to exclude played games
            filter_dict = None
            if exclude_ids:
                # Pinecone doesn't support NOT IN directly, so we query more results
                top_k_query = top_k * 3 if exclude_ids else top_k
            else:
                top_k_query = top_k
                
            results = self.index.query(
                vector=query_embedding,
                top_k=top_k_query,
                include_metadata=True
            )
            
            # Process results
            games = []
            seen_ids = set()
            
            for match in results.get("matches", []):
                game_id = match["id"]
                
                # Skip excluded games
                if exclude_ids and game_id in exclude_ids:
                    continue
                    
                # Skip duplicates
                if game_id in seen_ids:
                    continue
                seen_ids.add(game_id)
                
                metadata = match.get("metadata", {})
                games.append({
                    "game_id": game_id,
                    "title": metadata.get("title", ""),
                    "genre": metadata.get("genre", ""),
                    "description": metadata.get("description", ""),
                    "platform": metadata.get("platform", "PS5"),
                    "similarity": float(match["score"]),
                })
                
                if len(games) >= top_k:
                    break
                    
            return games[:top_k]
            
        except Exception as e:
            logger.error(f"Error performing similarity search: {e}")
            raise
            
    async def get_game(self, game_id: str) -> Optional[Dict[str, Any]]:
        """Get a game by ID."""
        if not self.index:
            raise RuntimeError("Index not initialized")
            
        try:
            results = self.index.fetch(ids=[game_id])
            
            if game_id in results.get("vectors", {}):
                vector_data = results["vectors"][game_id]
                metadata = vector_data.get("metadata", {})
                return {
                    "game_id": game_id,
                    "title": metadata.get("title", ""),
                    "genre": metadata.get("genre", ""),
                    "description": metadata.get("description", ""),
                    "platform": metadata.get("platform", "PS5"),
                }
            return None
            
        except Exception as e:
            logger.error(f"Error getting game: {e}")
            return None
            
    async def delete_game(self, game_id: str) -> bool:
        """Delete a game from the vector store."""
        if not self.index:
            raise RuntimeError("Index not initialized")
            
        try:
            self.index.delete(ids=[game_id])
            logger.debug(f"Deleted game {game_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting game: {e}")
            return False
            
    async def close(self):
        """Close the Pinecone connection."""
        # Pinecone doesn't require explicit connection closing
        logger.info("Pinecone connection closed")


def create_vector_store(store_type: str, **kwargs) -> VectorStore:
    """Factory function to create a vector store instance.
    
    Args:
        store_type: Type of vector store ('milvus' or 'pinecone')
        **kwargs: Additional arguments for the vector store
        
    Returns:
        VectorStore instance
    """
    if store_type.lower() == "milvus":
        return MilvusVectorStore(**kwargs)
    elif store_type.lower() == "pinecone":
        return PineconeVectorStore(**kwargs)
    else:
        raise ValueError(f"Unknown vector store type: {store_type}")


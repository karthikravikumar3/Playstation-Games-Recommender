"""FastAPI application entry point."""
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .services.message_bus import MessageBus
from .services.embedding_service import EmbeddingService
from .services.vector_store import create_vector_store
from .agents.ps5_agent import PS5Agent
from .agents.embedding_agent import EmbeddingAgent
from .agents.recommendation_agent import RecommendationAgent
from .api.routes import router, set_services, handle_recommendation_response, handle_user_profile_response, handle_game_data_response

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global agent instances
agents = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown."""
    # Startup
    logger.info("Initializing services...")
    
    # Initialize message bus
    message_bus = MessageBus()
    
    # Initialize embedding service
    embedding_service = EmbeddingService(model_name=settings.embedding_model)
    
    # Initialize vector store
    if settings.vector_store_type.lower() == "milvus":
        vector_store = create_vector_store(
            "milvus",
            host=settings.milvus_host,
            port=settings.milvus_port,
            collection_name=settings.milvus_collection_name,
            dimension=settings.embedding_dimension
        )
    elif settings.vector_store_type.lower() == "pinecone":
        if not settings.pinecone_api_key:
            raise ValueError("Pinecone API key required when using Pinecone")
        vector_store = create_vector_store(
            "pinecone",
            api_key=settings.pinecone_api_key,
            environment=settings.pinecone_environment,
            index_name=settings.pinecone_index_name,
            dimension=settings.embedding_dimension
        )
    else:
        raise ValueError(f"Unknown vector store type: {settings.vector_store_type}")
    
    await vector_store.initialize()
    
    # Set services in routes
    set_services(message_bus, embedding_service, vector_store)
    
    # Initialize agents
    ps5_agent = PS5Agent(message_bus)
    embedding_agent = EmbeddingAgent(message_bus, embedding_service, vector_store)
    recommendation_agent = RecommendationAgent(message_bus, embedding_service, vector_store)
    
    agents.extend([ps5_agent, embedding_agent, recommendation_agent])
    
    # Subscribe agents to message types
    message_bus.subscribe("ps5_agent", ["sync_user_data", "fetch_game_details"])
    message_bus.subscribe("embedding_agent", ["game_data", "embedding_request"])
    message_bus.subscribe("recommendation_agent", ["recommendation_request", "user_profile", "game_data"])
    
    # Subscribe API message handler to receive agent responses
    message_bus.subscribe("api_handler", ["user_profile", "game_data", "recommendations", "recommendation_error"])
    
    # API message handler to process agent responses
    async def api_message_handler():
        """Handle messages from agents for API responses."""
        while True:
            try:
                message = await message_bus.get_message("api_handler", timeout=0.5)
                if message:
                    msg_type = message.get("type")
                    if msg_type == "user_profile":
                        await handle_user_profile_response(message)
                    elif msg_type == "game_data":
                        await handle_game_data_response(message)
                    elif msg_type == "recommendations":
                        await handle_recommendation_response(message)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in API message handler: {e}", exc_info=True)
    
    # Start agents
    logger.info("Starting agents...")
    for agent in agents:
        await agent.start()
    
    # Start API message handler task
    handler_task = asyncio.create_task(api_message_handler())
    
    logger.info("All services initialized and agents started")
    
    yield
    
    # Shutdown
    logger.info("Shutting down services...")
    
    # Stop message handler
    handler_task.cancel()
    try:
        await handler_task
    except asyncio.CancelledError:
        pass
    
    # Stop agents
    for agent in agents:
        await agent.stop()
        if hasattr(agent, 'close'):
            await agent.close()
    
    # Close vector store
    await vector_store.close()
    
    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="PS5 Games Recommender API",
    description="Multi-agent system for PS5 game recommendations",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "PS5 Games Recommender API",
        "version": "1.0.0",
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )


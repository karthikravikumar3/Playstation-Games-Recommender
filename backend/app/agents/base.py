"""Base agent class for the multi-agent framework."""
from abc import ABC, abstractmethod
from typing import Any, Dict, List
import asyncio
import logging

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Base class for all agents in the system."""
    
    def __init__(self, agent_id: str, message_bus: Any):
        """Initialize the agent.
        
        Args:
            agent_id: Unique identifier for this agent
            message_bus: Message bus instance for communication
        """
        self.agent_id = agent_id
        self.message_bus = message_bus
        self.running = False
        self._task: asyncio.Task | None = None
        
    async def start(self):
        """Start the agent's message processing loop."""
        if self.running:
            logger.warning(f"Agent {self.agent_id} is already running")
            return
            
        self.running = True
        self._task = asyncio.create_task(self._process_messages())
        logger.info(f"Agent {self.agent_id} started")
        
    async def stop(self):
        """Stop the agent's message processing loop."""
        self.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info(f"Agent {self.agent_id} stopped")
        
    async def _process_messages(self):
        """Internal message processing loop."""
        while self.running:
            try:
                message = await self.message_bus.get_message(self.agent_id)
                if message:
                    await self.handle_message(message)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error processing message in {self.agent_id}: {e}", exc_info=True)
                
    @abstractmethod
    async def handle_message(self, message: Dict[str, Any]):
        """Handle an incoming message.
        
        Args:
            message: Message dictionary with type and data
        """
        pass
        
    async def publish_message(self, message_type: str, data: Dict[str, Any]):
        """Publish a message to the message bus.
        
        Args:
            message_type: Type of message
            data: Message data
        """
        await self.message_bus.publish(message_type, {
            "from": self.agent_id,
            "type": message_type,
            "data": data
        })


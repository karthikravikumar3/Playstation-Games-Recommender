"""In-memory message bus for agent communication."""
from typing import Dict, List, Any, Optional
import asyncio
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class MessageBus:
    """In-memory pub/sub message bus for agent communication."""
    
    def __init__(self):
        """Initialize the message bus."""
        self.subscribers: Dict[str, List[str]] = defaultdict(list)  # message_type -> [agent_ids]
        self.queues: Dict[str, asyncio.Queue] = {}  # agent_id -> Queue
        self.message_history: List[Dict[str, Any]] = []
        self.max_history: int = 1000
        
    def subscribe(self, agent_id: str, message_types: List[str]):
        """Subscribe an agent to specific message types.
        
        Args:
            agent_id: Unique identifier for the agent
            message_types: List of message types to subscribe to
        """
        if agent_id not in self.queues:
            self.queues[agent_id] = asyncio.Queue()
            
        for msg_type in message_types:
            if agent_id not in self.subscribers[msg_type]:
                self.subscribers[msg_type].append(agent_id)
                
        logger.info(f"Agent {agent_id} subscribed to {message_types}")
        
    def unsubscribe(self, agent_id: str, message_types: List[str]):
        """Unsubscribe an agent from specific message types.
        
        Args:
            agent_id: Unique identifier for the agent
            message_types: List of message types to unsubscribe from
        """
        for msg_type in message_types:
            if agent_id in self.subscribers[msg_type]:
                self.subscribers[msg_type].remove(agent_id)
                
        logger.info(f"Agent {agent_id} unsubscribed from {message_types}")
        
    async def publish(self, message_type: str, message: Dict[str, Any]):
        """Publish a message to all subscribed agents.
        
        Args:
            message_type: Type of message
            message: Message dictionary
        """
        # Add to history
        self.message_history.append({
            "type": message_type,
            "message": message,
            "timestamp": asyncio.get_event_loop().time()
        })
        
        # Keep history size manageable
        if len(self.message_history) > self.max_history:
            self.message_history = self.message_history[-self.max_history:]
            
        # Deliver to subscribers
        subscriber_ids = self.subscribers.get(message_type, [])
        for agent_id in subscriber_ids:
            if agent_id in self.queues:
                try:
                    await self.queues[agent_id].put(message)
                except Exception as e:
                    logger.error(f"Error delivering message to {agent_id}: {e}")
                    
        logger.debug(f"Published {message_type} to {len(subscriber_ids)} subscribers")
        
    async def get_message(self, agent_id: str, timeout: Optional[float] = 1.0) -> Optional[Dict[str, Any]]:
        """Get the next message for an agent.
        
        Args:
            agent_id: Unique identifier for the agent
            timeout: Optional timeout in seconds (default: 1.0)
            
        Returns:
            Message dictionary or None if timeout
        """
        if agent_id not in self.queues:
            raise ValueError(f"Agent {agent_id} not subscribed to message bus")
            
        try:
            if timeout:
                message = await asyncio.wait_for(self.queues[agent_id].get(), timeout=timeout)
            else:
                message = await self.queues[agent_id].get()
            return message
        except asyncio.TimeoutError:
            return None
            
    def get_subscribers(self, message_type: str) -> List[str]:
        """Get list of agents subscribed to a message type.
        
        Args:
            message_type: Type of message
            
        Returns:
            List of agent IDs
        """
        return self.subscribers.get(message_type, [])


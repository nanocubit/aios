"""
A2A Fabric EventBus Implementation

EventBus provides event-driven communication between agents in the A2A Fabric system.
It supports asynchronous message passing with topic-based subscriptions.
"""

import asyncio
import logging
from typing import Dict, List, Callable, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import json


@dataclass
class Event:
    """
    Represents an event in the A2A Fabric system.
    """
    topic: str
    payload: Dict[str, Any]
    timestamp: datetime
    source: Optional[str] = None
    event_id: Optional[str] = None
    correlation_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary representation."""
        return {
            'topic': self.topic,
            'payload': self.payload,
            'timestamp': self.timestamp.isoformat(),
            'source': self.source,
            'event_id': self.event_id,
            'correlation_id': self.correlation_id
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Event':
        """Create event from dictionary representation."""
        return cls(
            topic=data['topic'],
            payload=data['payload'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            source=data.get('source'),
            event_id=data.get('event_id'),
            correlation_id=data.get('correlation_id')
        )


class EventBus:
    """
    EventBus for asynchronous event-driven communication between agents.
    
    Features:
    - Topic-based subscriptions
    - Asynchronous event publishing
    - Event filtering and routing
    - Persistence and replay capabilities
    - Metrics and monitoring
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize EventBus.
        
        Args:
            config: Configuration dictionary with event bus settings
        """
        self.config = config or {}
        self.subscribers: Dict[str, List[Callable[[Event], None]]] = {}
        self.event_history: List[Event] = []
        self.metrics = {
            'events_published': 0,
            'events_delivered': 0,
            'events_failed': 0,
            'active_subscriptions': 0
        }
        self.logger = logging.getLogger(__name__)
        self._max_history_size = self.config.get('max_history_size', 1000)
        self._persistence_enabled = self.config.get('persistence_enabled', False)
        
        # Initialize persistence if enabled
        if self._persistence_enabled:
            self._init_persistence()
    
    def _init_persistence(self):
        """Initialize event persistence storage."""
        # This would integrate with Redis, database, or other storage
        # For now, we'll use in-memory storage
        pass
    
    async def publish(self, topic: str, payload: Dict[str, Any], 
                     source: Optional[str] = None,
                     correlation_id: Optional[str] = None) -> str:
        """
        Publish an event to a specific topic.
        
        Args:
            topic: The topic to publish to
            payload: Event payload data
            source: Source of the event (optional)
            correlation_id: Correlation ID for event tracing (optional)
            
        Returns:
            str: Event ID for tracking
        """
        event_id = f"evt_{datetime.now().timestamp()}"
        event = Event(
            topic=topic,
            payload=payload,
            timestamp=datetime.now(),
            source=source,
            event_id=event_id,
            correlation_id=correlation_id
        )
        
        # Store event in history
        self._store_event(event)
        
        # Get subscribers for this topic
        handlers = self.subscribers.get(topic, [])
        
        if not handlers:
            self.logger.warning(f"No subscribers for topic: {topic}")
            return event_id
        
        # Publish to all subscribers asynchronously
        tasks = []
        for handler in handlers:
            task = asyncio.create_task(self._safe_handle_event(handler, event))
            tasks.append(task)
        
        # Wait for all handlers to complete
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        
        self.metrics['events_published'] += 1
        self.logger.info(f"Published event {event_id} to topic {topic} with {len(handlers)} subscribers")
        
        return event_id
    
    async def _safe_handle_event(self, handler: Callable[[Event], None], event: Event):
        """
        Safely handle an event with error handling.
        
        Args:
            handler: Event handler function
            event: Event to handle
        """
        try:
            if asyncio.iscoroutinefunction(handler):
                await handler(event)
            else:
                handler(event)
            self.metrics['events_delivered'] += 1
        except Exception as e:
            self.metrics['events_failed'] += 1
            self.logger.error(f"Error handling event {event.event_id}: {str(e)}")
    
    def subscribe(self, topic: str, handler: Callable[[Event], None]) -> str:
        """
        Subscribe to events on a specific topic.
        
        Args:
            topic: Topic to subscribe to
            handler: Event handler function
            
        Returns:
            str: Subscription ID
        """
        if topic not in self.subscribers:
            self.subscribers[topic] = []
        
        subscription_id = f"sub_{len(self.subscribers[topic])}_{datetime.now().timestamp()}"
        self.subscribers[topic].append(handler)
        self.metrics['active_subscriptions'] += 1
        
        self.logger.info(f"Subscribed to topic {topic} with ID {subscription_id}")
        return subscription_id
    
    def unsubscribe(self, topic: str, handler: Callable[[Event], None]) -> bool:
        """
        Unsubscribe from events on a specific topic.
        
        Args:
            topic: Topic to unsubscribe from
            handler: Event handler function
            
        Returns:
            bool: True if unsubscribed successfully
        """
        if topic in self.subscribers:
            try:
                self.subscribers[topic].remove(handler)
                self.metrics['active_subscriptions'] -= 1
                self.logger.info(f"Unsubscribed from topic {topic}")
                return True
            except ValueError:
                self.logger.warning(f"Handler not found for topic {topic}")
        return False
    
    def subscribe_pattern(self, pattern: str, handler: Callable[[Event], None]) -> str:
        """
        Subscribe to events matching a pattern.
        
        Args:
            pattern: Pattern to match (supports wildcards)
            handler: Event handler function
            
        Returns:
            str: Subscription ID
        """
        # This would implement pattern matching for topics
        # For now, we'll implement simple wildcard matching
        subscription_id = f"pat_{datetime.now().timestamp()}"
        
        # Store pattern subscription for later matching
        if not hasattr(self, '_pattern_subscribers'):
            self._pattern_subscribers = {}
        
        self._pattern_subscribers[subscription_id] = {
            'pattern': pattern,
            'handler': handler
        }
        
        self.logger.info(f"Subscribed to pattern {pattern} with ID {subscription_id}")
        return subscription_id
    
    def _store_event(self, event: Event):
        """
        Store event in history with size limits.
        
        Args:
            event: Event to store
        """
        self.event_history.append(event)
        
        # Maintain history size limit
        if len(self.event_history) > self._max_history_size:
            self.event_history.pop(0)
        
        # Persist if enabled
        if self._persistence_enabled:
            self._persist_event(event)
    
    def _persist_event(self, event: Event):
        """
        Persist event to storage.
        
        Args:
            event: Event to persist
        """
        # This would integrate with actual persistence storage
        pass
    
    def get_event_history(self, topic: Optional[str] = None, 
                         limit: Optional[int] = None) -> List[Event]:
        """
        Get event history.
        
        Args:
            topic: Filter by topic (optional)
            limit: Maximum number of events to return (optional)
            
        Returns:
            List[Event]: List of events
        """
        events = self.event_history
        
        if topic:
            events = [e for e in events if e.topic == topic]
        
        if limit:
            events = events[-limit:]
        
        return events
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get event bus metrics.
        
        Returns:
            Dict[str, Any]: Metrics dictionary
        """
        return {
            **self.metrics,
            'topics_count': len(self.subscribers),
            'history_size': len(self.event_history),
            'average_subscribers_per_topic': (
                sum(len(subs) for subs in self.subscribers.values()) / 
                len(self.subscribers) if self.subscribers else 0
            )
        }
    
    async def clear_history(self):
        """Clear event history."""
        self.event_history.clear()
        self.logger.info("Event history cleared")
    
    async def shutdown(self):
        """Shutdown the event bus gracefully."""
        self.logger.info("Shutting down EventBus")
        
        # Clear all subscribers
        self.subscribers.clear()
        
        # Clear history
        await self.clear_history()
        
        self.logger.info("EventBus shutdown complete")
"""
A2A Fabric Agent Base Class

This module provides the base Agent class that all agents in the A2A Fabric system
should inherit from. It provides common functionality for event handling,
state management, and communication.
"""

import asyncio
import logging
import uuid
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from .a2abus import EventBus, Event


class AgentState(Enum):
    """Agent lifecycle states."""
    INITIALIZING = "initializing"
    READY = "ready"
    BUSY = "busy"
    ERROR = "error"
    SHUTTING_DOWN = "shutting_down"
    TERMINATED = "terminated"


@dataclass
class AgentMetadata:
    """Metadata for an agent."""
    name: str
    version: str = "1.0.0"
    description: str = ""
    capabilities: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class AgentConfig:
    """Configuration for an agent."""
    max_concurrent_tasks: int = 5
    timeout_seconds: int = 30
    retry_attempts: int = 3
    retry_delay_seconds: float = 1.0
    enable_metrics: bool = True
    enable_tracing: bool = True
    custom_settings: Dict[str, Any] = field(default_factory=dict)


class Agent(ABC):
    """
    Base class for all agents in the A2A Fabric system.
    
    Provides:
    - Event-driven communication
    - State management
    - Lifecycle management
    - Metrics and tracing
    - Error handling and recovery
    """
    
    def __init__(self, name: str, bus: EventBus, 
                 metadata: Optional[AgentMetadata] = None,
                 config: Optional[AgentConfig] = None):
        """
        Initialize agent.
        
        Args:
            name: Agent name
            bus: EventBus instance for communication
            metadata: Agent metadata
            config: Agent configuration
        """
        self.id = str(uuid.uuid4())
        self.name = name
        self.bus = bus
        self.metadata = metadata or AgentMetadata(name=name)
        self.config = config or AgentConfig()
        
        # State management
        self.state = AgentState.INITIALIZING
        self.state_history: List[Dict[str, Any]] = []
        self.last_state_change = datetime.now()
        
        # Task management
        self.active_tasks: Dict[str, asyncio.Task] = {}
        self.task_queue = asyncio.Queue(maxsize=self.config.max_concurrent_tasks)
        
        # Metrics
        self.metrics = {
            'events_received': 0,
            'events_processed': 0,
            'events_failed': 0,
            'tasks_completed': 0,
            'tasks_failed': 0,
            'average_processing_time': 0.0,
            'uptime_seconds': 0.0
        }
        
        # Logging
        self.logger = logging.getLogger(f"{__name__}.{name}")
        
        # Start time for uptime calculation
        self.start_time = datetime.now()
        
        # Register with event bus
        self._subscription_id = None
        
    async def initialize(self):
        """
        Initialize the agent.
        This method should be called after creating the agent.
        """
        try:
            self.logger.info(f"Initializing agent {self.name}")
            
            # Subscribe to events
            self._subscription_id = self.bus.subscribe(self.name, self._handle_event)
            
            # Call custom initialization
            await self.on_initialize()
            
            # Set state to ready
            await self._set_state(AgentState.READY)
            
            self.logger.info(f"Agent {self.name} initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize agent {self.name}: {str(e)}")
            await self._set_state(AgentState.ERROR)
            raise
    
    async def shutdown(self):
        """
        Shutdown the agent gracefully.
        """
        try:
            self.logger.info(f"Shutting down agent {self.name}")
            
            await self._set_state(AgentState.SHUTTING_DOWN)
            
            # Unsubscribe from events
            if self._subscription_id:
                self.bus.unsubscribe(self.name, self._handle_event)
            
            # Cancel active tasks
            for task_id, task in self.active_tasks.items():
                if not task.done():
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
            
            # Call custom shutdown
            await self.on_shutdown()
            
            await self._set_state(AgentState.TERMINATED)
            
            self.logger.info(f"Agent {self.name} shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown of agent {self.name}: {str(e)}")
    
    async def _handle_event(self, event: Event):
        """
        Internal event handler with error handling and metrics.
        
        Args:
            event: Event to handle
        """
        start_time = datetime.now()
        
        try:
            self.metrics['events_received'] += 1
            
            # Update state if busy
            if self.state == AgentState.READY:
                await self._set_state(AgentState.BUSY)
            
            # Call the agent's event handler
            await self.onevent(event)
            
            self.metrics['events_processed'] += 1
            
            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()
            self._update_average_processing_time(processing_time)
            
            # Log if tracing is enabled
            if self.config.enable_tracing:
                self.logger.debug(f"Processed event {event.event_id} in {processing_time:.3f}s")
            
        except Exception as e:
            self.metrics['events_failed'] += 1
            self.logger.error(f"Error handling event {event.event_id}: {str(e)}")
            
            # Call error handler
            await self.on_error(event, e)
            
        finally:
            # Reset state if not in error
            if self.state == AgentState.BUSY:
                await self._set_state(AgentState.READY)
    
    @abstractmethod
    async def onevent(self, event: Event):
        """
        Handle an event. This method must be implemented by subclasses.
        
        Args:
            event: Event to handle
        """
        pass
    
    async def on_initialize(self):
        """
        Called during agent initialization. Override to add custom initialization logic.
        """
        pass
    
    async def on_shutdown(self):
        """
        Called during agent shutdown. Override to add custom shutdown logic.
        """
        pass
    
    async def on_error(self, event: Event, error: Exception):
        """
        Called when an error occurs during event handling.
        
        Args:
            event: Event that caused the error
            error: Exception that was raised
        """
        pass
    
    async def emit(self, topic: str, payload: Dict[str, Any], 
                   correlation_id: Optional[str] = None) -> str:
        """
        Emit an event to the event bus.
        
        Args:
            topic: Topic to publish to
            payload: Event payload
            correlation_id: Correlation ID for event tracing
            
        Returns:
            str: Event ID
        """
        return await self.bus.publish(
            topic=topic,
            payload=payload,
            source=self.name,
            correlation_id=correlation_id
        )
    
    async def send_message(self, target_agent: str, message: Dict[str, Any],
                          message_type: str = "message") -> str:
        """
        Send a direct message to another agent.
        
        Args:
            target_agent: Name of the target agent
            message: Message content
            message_type: Type of message
            
        Returns:
            str: Event ID
        """
        payload = {
            'type': message_type,
            'from': self.name,
            'to': target_agent,
            'message': message,
            'timestamp': datetime.now().isoformat()
        }
        
        return await self.emit(target_agent, payload)
    
    async def _set_state(self, new_state: AgentState):
        """
        Set the agent state and record the change.
        
        Args:
            new_state: New agent state
        """
        old_state = self.state
        self.state = new_state
        self.last_state_change = datetime.now()
        
        # Record state change
        self.state_history.append({
            'from': old_state.value,
            'to': new_state.value,
            'timestamp': self.last_state_change.isoformat()
        })
        
        self.logger.debug(f"Agent {self.name} state changed: {old_state.value} -> {new_state.value}")
    
    def _update_average_processing_time(self, processing_time: float):
        """
        Update the average processing time metric.
        
        Args:
            processing_time: Processing time in seconds
        """
        total_events = self.metrics['events_processed']
        if total_events == 1:
            self.metrics['average_processing_time'] = processing_time
        else:
            # Calculate running average
            current_avg = self.metrics['average_processing_time']
            self.metrics['average_processing_time'] = (
                (current_avg * (total_events - 1) + processing_time) / total_events
            )
    
    def _update_uptime(self):
        """Update uptime metric."""
        uptime = (datetime.now() - self.start_time).total_seconds()
        self.metrics['uptime_seconds'] = uptime
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get the current status of the agent.
        
        Returns:
            Dict[str, Any]: Agent status information
        """
        self._update_uptime()
        
        return {
            'id': self.id,
            'name': self.name,
            'state': self.state.value,
            'metadata': {
                'version': self.metadata.version,
                'description': self.metadata.description,
                'capabilities': self.metadata.capabilities,
                'dependencies': self.metadata.dependencies,
                'tags': self.metadata.tags
            },
            'metrics': self.metrics.copy(),
            'active_tasks': len(self.active_tasks),
            'last_state_change': self.last_state_change.isoformat(),
            'uptime_seconds': self.metrics['uptime_seconds']
        }
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get agent metrics.
        
        Returns:
            Dict[str, Any]: Metrics dictionary
        """
        self._update_uptime()
        return self.metrics.copy()
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Perform a health check of the agent.
        
        Returns:
            Dict[str, Any]: Health check result
        """
        is_healthy = (
            self.state in [AgentState.READY, AgentState.BUSY] and
            len(self.active_tasks) <= self.config.max_concurrent_tasks
        )
        
        return {
            'healthy': is_healthy,
            'state': self.state.value,
            'active_tasks': len(self.active_tasks),
            'uptime_seconds': self.metrics['uptime_seconds'],
            'last_state_change': self.last_state_change.isoformat(),
            'error_rate': (
                self.metrics['events_failed'] / 
                max(self.metrics['events_received'], 1)
            )
        }
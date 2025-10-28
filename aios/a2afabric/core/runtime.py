"""
A2A Fabric Runtime Implementation

The A2AFabricRuntime is the core component that manages the entire A2A Fabric system.
It provides agent registration, lifecycle management, and system orchestration.
"""

import asyncio
import logging
import signal
import sys
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
import json
import uuid

from .a2abus import EventBus, Event
from .agentbase import Agent, AgentState


@dataclass
class RuntimeConfig:
    """Configuration for the A2A Fabric runtime."""
    max_agents: int = 100
    heartbeat_interval: float = 30.0
    health_check_interval: float = 60.0
    metrics_collection_interval: float = 10.0
    enable_persistence: bool = False
    enable_security: bool = True
    enable_monitoring: bool = True
    shutdown_timeout: float = 30.0
    custom_settings: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RuntimeMetrics:
    """Metrics for the A2A Fabric runtime."""
    agents_registered: int = 0
    agents_active: int = 0
    agents_failed: int = 0
    events_processed: int = 0
    uptime_seconds: float = 0.0
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0
    last_heartbeat: Optional[datetime] = None


class A2AFabricRuntime:
    """
    Core runtime system for the A2A Fabric.
    
    Provides:
    - Agent registration and management
    - Lifecycle management
    - Health monitoring
    - Metrics collection
    - Graceful shutdown
    """
    
    def __init__(self, config: Optional[RuntimeConfig] = None):
        """
        Initialize the A2A Fabric runtime.
        
        Args:
            config: Runtime configuration
        """
        self.config = config or RuntimeConfig()
        self.bus = EventBus()
        self.agents: Dict[str, Agent] = {}
        self.agent_subscriptions: Dict[str, str] = {}
        
        # Runtime state
        self.running = False
        self.start_time: Optional[datetime] = None
        self.shutdown_event = asyncio.Event()
        
        # Metrics
        self.metrics = RuntimeMetrics()
        
        # Background tasks
        self.background_tasks: List[asyncio.Task] = []
        
        # Logging
        self.logger = logging.getLogger(__name__)
        
        # Event handlers
        self.event_handlers: Dict[str, List[Callable]] = {}
        
        # Register signal handlers for graceful shutdown
        self._register_signal_handlers()
    
    def _register_signal_handlers(self):
        """Register signal handlers for graceful shutdown."""
        if hasattr(signal, 'SIGINT'):
            signal.signal(signal.SIGINT, self._signal_handler)
        if hasattr(signal, 'SIGTERM'):
            signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        self.logger.info(f"Received signal {signum}, initiating shutdown")
        asyncio.create_task(self.shutdown())
    
    async def register_agent(self, agent: Agent) -> bool:
        """
        Register an agent with the runtime.
        
        Args:
            agent: Agent to register
            
        Returns:
            bool: True if registration successful
        """
        try:
            if len(self.agents) >= self.config.max_agents:
                self.logger.error(f"Maximum agent limit ({self.config.max_agents}) reached")
                return False
            
            if agent.name in self.agents:
                self.logger.error(f"Agent {agent.name} already registered")
                return False
            
            # Initialize the agent
            await agent.initialize()
            
            # Register with runtime
            self.agents[agent.name] = agent
            self.metrics.agents_registered += 1
            
            # Subscribe to runtime events
            subscription_id = self.bus.subscribe("runtime", self._handle_runtime_event)
            self.agent_subscriptions[agent.name] = subscription_id
            
            self.logger.info(f"Agent {agent.name} registered successfully")
            
            # Emit agent registered event
            await self.bus.publish("runtime", {
                'type': 'agent_registered',
                'agent_name': agent.name,
                'agent_id': agent.id,
                'timestamp': datetime.now().isoformat()
            }, source="runtime")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register agent {agent.name}: {str(e)}")
            return False
    
    async def unregister_agent(self, agent_name: str) -> bool:
        """
        Unregister an agent from the runtime.
        
        Args:
            agent_name: Name of the agent to unregister
            
        Returns:
            bool: True if unregistration successful
        """
        try:
            if agent_name not in self.agents:
                self.logger.warning(f"Agent {agent_name} not found for unregistration")
                return False
            
            agent = self.agents[agent_name]
            
            # Shutdown the agent
            await agent.shutdown()
            
            # Unsubscribe from runtime events
            if agent_name in self.agent_subscriptions:
                self.bus.unsubscribe("runtime", self._handle_runtime_event)
                del self.agent_subscriptions[agent_name]
            
            # Remove from registry
            del self.agents[agent_name]
            
            self.logger.info(f"Agent {agent_name} unregistered successfully")
            
            # Emit agent unregistered event
            await self.bus.publish("runtime", {
                'type': 'agent_unregistered',
                'agent_name': agent_name,
                'agent_id': agent.id,
                'timestamp': datetime.now().isoformat()
            }, source="runtime")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to unregister agent {agent_name}: {str(e)}")
            return False
    
    async def get_agent(self, agent_name: str) -> Optional[Agent]:
        """
        Get an agent by name.
        
        Args:
            agent_name: Name of the agent
            
        Returns:
            Optional[Agent]: Agent instance or None if not found
        """
        return self.agents.get(agent_name)
    
    async def list_agents(self) -> List[str]:
        """
        Get list of registered agent names.
        
        Returns:
            List[str]: List of agent names
        """
        return list(self.agents.keys())
    
    async def get_agent_status(self, agent_name: str) -> Optional[Dict[str, Any]]:
        """
        Get the status of a specific agent.
        
        Args:
            agent_name: Name of the agent
            
        Returns:
            Optional[Dict[str, Any]]: Agent status or None if not found
        """
        agent = self.agents.get(agent_name)
        if agent:
            return agent.get_status()
        return None
    
    async def start(self):
        """
        Start the A2A Fabric runtime.
        """
        try:
            if self.running:
                self.logger.warning("Runtime is already running")
                return
            
            self.logger.info("Starting A2A Fabric runtime")
            self.running = True
            self.start_time = datetime.now()
            
            # Start background tasks
            await self._start_background_tasks()
            
            # Emit runtime started event
            await self.bus.publish("runtime", {
                'type': 'runtime_started',
                'timestamp': datetime.now().isoformat(),
                'config': {
                    'max_agents': self.config.max_agents,
                    'heartbeat_interval': self.config.heartbeat_interval,
                    'health_check_interval': self.config.health_check_interval
                }
            }, source="runtime")
            
            self.logger.info("A2A Fabric runtime started successfully")
            
            # Wait for shutdown signal
            await self.shutdown_event.wait()
            
        except Exception as e:
            self.logger.error(f"Failed to start runtime: {str(e)}")
            await self.shutdown()
    
    async def shutdown(self):
        """
        Shutdown the A2A Fabric runtime gracefully.
        """
        if not self.running:
            return
        
        self.logger.info("Shutting down A2A Fabric runtime")
        self.running = False
        
        # Emit runtime shutdown event
        await self.bus.publish("runtime", {
            'type': 'runtime_shutdown',
            'timestamp': datetime.now().isoformat()
        }, source="runtime")
        
        # Cancel background tasks
        for task in self.background_tasks:
            if not task.done():
                task.cancel()
                try:
                    await asyncio.wait_for(task, timeout=5.0)
                except (asyncio.CancelledError, asyncio.TimeoutError):
                    pass
        
        # Shutdown all agents
        agent_names = list(self.agents.keys())
        for agent_name in agent_names:
            await self.unregister_agent(agent_name)
        
        # Shutdown event bus
        await self.bus.shutdown()
        
        # Set shutdown event
        self.shutdown_event.set()
        
        self.logger.info("A2A Fabric runtime shutdown complete")
    
    async def _start_background_tasks(self):
        """Start background monitoring tasks."""
        # Heartbeat task
        if self.config.heartbeat_interval > 0:
            heartbeat_task = asyncio.create_task(self._heartbeat_loop())
            self.background_tasks.append(heartbeat_task)
        
        # Health check task
        if self.config.health_check_interval > 0:
            health_task = asyncio.create_task(self._health_check_loop())
            self.background_tasks.append(health_task)
        
        # Metrics collection task
        if self.config.metrics_collection_interval > 0:
            metrics_task = asyncio.create_task(self._metrics_collection_loop())
            self.background_tasks.append(metrics_task)
    
    async def _heartbeat_loop(self):
        """Background task for sending heartbeats."""
        while self.running:
            try:
                await asyncio.sleep(self.config.heartbeat_interval)
                
                if self.running:
                    await self.bus.publish("runtime", {
                        'type': 'heartbeat',
                        'timestamp': datetime.now().isoformat(),
                        'agents_count': len(self.agents)
                    }, source="runtime")
                    
                    self.metrics.last_heartbeat = datetime.now()
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in heartbeat loop: {str(e)}")
    
    async def _health_check_loop(self):
        """Background task for health checking agents."""
        while self.running:
            try:
                await asyncio.sleep(self.config.health_check_interval)
                
                if self.running:
                    await self._perform_health_checks()
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in health check loop: {str(e)}")
    
    async def _metrics_collection_loop(self):
        """Background task for collecting metrics."""
        while self.running:
            try:
                await asyncio.sleep(self.config.metrics_collection_interval)
                
                if self.running:
                    await self._collect_metrics()
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in metrics collection loop: {str(e)}")
    
    async def _perform_health_checks(self):
        """Perform health checks on all agents."""
        unhealthy_agents = []
        
        for agent_name, agent in self.agents.items():
            try:
                health = await agent.health_check()
                if not health['healthy']:
                    unhealthy_agents.append({
                        'name': agent_name,
                        'health': health
                    })
                    self.logger.warning(f"Agent {agent_name} is unhealthy: {health}")
            except Exception as e:
                self.logger.error(f"Health check failed for agent {agent_name}: {str(e)}")
                unhealthy_agents.append({
                    'name': agent_name,
                    'error': str(e)
                })
        
        if unhealthy_agents:
            await self.bus.publish("runtime", {
                'type': 'unhealthy_agents',
                'timestamp': datetime.now().isoformat(),
                'agents': unhealthy_agents
            }, source="runtime")
    
    async def _collect_metrics(self):
        """Collect runtime metrics."""
        try:
            # Update basic metrics
            self.metrics.agents_active = sum(
                1 for agent in self.agents.values() 
                if agent.state in [AgentState.READY, AgentState.BUSY]
            )
            self.metrics.agents_failed = sum(
                1 for agent in self.agents.values() 
                if agent.state == AgentState.ERROR
            )
            
            # Calculate uptime
            if self.start_time:
                self.metrics.uptime_seconds = (
                    datetime.now() - self.start_time
                ).total_seconds()
            
            # Get event bus metrics
            bus_metrics = self.bus.get_metrics()
            self.metrics.events_processed = bus_metrics['events_published']
            
            # Collect system metrics (simplified)
            try:
                import psutil
                process = psutil.Process()
                self.metrics.memory_usage_mb = process.memory_info().rss / 1024 / 1024
                self.metrics.cpu_usage_percent = process.cpu_percent()
            except ImportError:
                # psutil not available, skip system metrics
                pass
            
            # Emit metrics event
            await self.bus.publish("runtime", {
                'type': 'metrics',
                'timestamp': datetime.now().isoformat(),
                'metrics': {
                    'agents_registered': self.metrics.agents_registered,
                    'agents_active': self.metrics.agents_active,
                    'agents_failed': self.metrics.agents_failed,
                    'events_processed': self.metrics.events_processed,
                    'uptime_seconds': self.metrics.uptime_seconds,
                    'memory_usage_mb': self.metrics.memory_usage_mb,
                    'cpu_usage_percent': self.metrics.cpu_usage_percent
                }
            }, source="runtime")
            
        except Exception as e:
            self.logger.error(f"Error collecting metrics: {str(e)}")
    
    async def _handle_runtime_event(self, event: Event):
        """
        Handle runtime events.
        
        Args:
            event: Runtime event
        """
        try:
            event_type = event.payload.get('type')
            
            if event_type == 'agent_registered':
                self.logger.info(f"Agent registered: {event.payload.get('agent_name')}")
            elif event_type == 'agent_unregistered':
                self.logger.info(f"Agent unregistered: {event.payload.get('agent_name')}")
            elif event_type == 'heartbeat':
                self.logger.debug("Heartbeat received")
            elif event_type == 'unhealthy_agents':
                self.logger.warning(f"Unhealthy agents detected: {len(event.payload.get('agents', []))}")
            
        except Exception as e:
            self.logger.error(f"Error handling runtime event: {str(e)}")
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get the current status of the runtime.
        
        Returns:
            Dict[str, Any]: Runtime status
        """
        return {
            'running': self.running,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'agents_count': len(self.agents),
            'metrics': {
                'agents_registered': self.metrics.agents_registered,
                'agents_active': self.metrics.agents_active,
                'agents_failed': self.metrics.agents_failed,
                'events_processed': self.metrics.events_processed,
                'uptime_seconds': self.metrics.uptime_seconds,
                'memory_usage_mb': self.metrics.memory_usage_mb,
                'cpu_usage_percent': self.metrics.cpu_usage_percent,
                'last_heartbeat': self.metrics.last_heartbeat.isoformat() if self.metrics.last_heartbeat else None
            },
            'config': {
                'max_agents': self.config.max_agents,
                'heartbeat_interval': self.config.heartbeat_interval,
                'health_check_interval': self.config.health_check_interval,
                'metrics_collection_interval': self.config.metrics_collection_interval
            }
        }
    
    async def broadcast_event(self, event_type: str, payload: Dict[str, Any]):
        """
        Broadcast an event to all agents.
        
        Args:
            event_type: Type of event
            payload: Event payload
        """
        await self.bus.publish("broadcast", {
            'type': event_type,
            'payload': payload,
            'timestamp': datetime.now().isoformat()
        }, source="runtime")
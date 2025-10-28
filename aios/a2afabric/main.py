"""
A2A Fabric Main Entry Point

This module provides the main entry point for the A2A Fabric system.
It initializes and starts all components, handles configuration, and manages the system lifecycle.
"""

import asyncio
import logging
import signal
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from .core.runtime import A2AFabricRuntime, RuntimeConfig
from .core.a2abus import EventBus
from .storage.statestore import StateStore, MemoryStateBackend
from .orchestration.workflowscheduler import WorkflowScheduler
from .agents.planneragent import PlannerAgent
from .agents.executoragent import ExecutorAgent
from .agents.monitoragent import MonitorAgent


class A2AFabricSystem:
    """
    Main A2A Fabric system class.
    
    Manages the complete lifecycle of the A2A Fabric system including:
    - Component initialization
    - Configuration management
    - Startup and shutdown
    - Error handling
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize A2A Fabric system.
        
        Args:
            config_path: Path to configuration file
        """
        self.config = self._load_config(config_path)
        self.runtime: Optional[A2AFabricRuntime] = None
        self.event_bus: Optional[EventBus] = None
        self.state_store: Optional[StateStore] = None
        self.workflow_scheduler: Optional[WorkflowScheduler] = None
        
        # Agents
        self.planner_agent: Optional[PlannerAgent] = None
        self.executor_agent: Optional[ExecutorAgent] = None
        self.monitor_agent: Optional[MonitorAgent] = None
        
        # Logging
        self._setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # Shutdown handling
        self._shutdown_event = asyncio.Event()
        self._setup_signal_handlers()
    
    def _load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        """
        Load configuration from file or use defaults.
        
        Args:
            config_path: Path to configuration file
            
        Returns:
            Dict[str, Any]: Configuration dictionary
        """
        default_config = {
            "runtime": {
                "max_agents": 100,
                "heartbeat_interval": 30.0,
                "health_check_interval": 60.0,
                "metrics_collection_interval": 10.0,
                "enable_persistence": False,
                "enable_security": True,
                "enable_monitoring": True,
                "shutdown_timeout": 30.0
            },
            "event_bus": {
                "max_history_size": 1000,
                "persistence_enabled": False
            },
            "state_store": {
                "backend_type": "memory",
                "auto_cleanup_interval": 300.0
            },
            "agents": {
                "planner": {
                    "enabled": True,
                    "max_concurrent_tasks": 5
                },
                "executor": {
                    "enabled": True,
                    "max_concurrent_tasks": 10
                },
                "monitor": {
                    "enabled": True,
                    "monitoring_interval": 30.0,
                    "health_check_interval": 60.0
                }
            },
            "logging": {
                "level": "INFO",
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            }
        }
        
        if config_path and Path(config_path).exists():
            try:
                with open(config_path, 'r') as f:
                    user_config = json.load(f)
                
                # Merge with defaults
                config = self._merge_configs(default_config, user_config)
                self.logger.info(f"Loaded configuration from {config_path}")
                
            except Exception as e:
                self.logger.error(f"Error loading config from {config_path}: {str(e)}")
                config = default_config
        else:
            config = default_config
            self.logger.info("Using default configuration")
        
        return config
    
    def _merge_configs(self, default: Dict[str, Any], user: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge user configuration with defaults.
        
        Args:
            default: Default configuration
            user: User configuration
            
        Returns:
            Dict[str, Any]: Merged configuration
        """
        result = default.copy()
        
        for key, value in user.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def _setup_logging(self):
        """Setup logging configuration."""
        log_level = self.config.get("logging", {}).get("level", "INFO")
        log_format = self.config.get("logging", {}).get("format", 
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        
        logging.basicConfig(
            level=getattr(logging, log_level.upper()),
            format=log_format,
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler("a2afabric.log")
            ]
        )
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""
        if hasattr(signal, 'SIGINT'):
            signal.signal(signal.SIGINT, self._signal_handler)
        if hasattr(signal, 'SIGTERM'):
            signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        print(f"\nReceived signal {signum}, shutting down gracefully...")
        asyncio.create_task(self.shutdown())
    
    async def initialize(self):
        """
        Initialize all A2A Fabric components.
        """
        try:
            self.logger.info("Initializing A2A Fabric system")
            
            # Initialize event bus
            await self._initialize_event_bus()
            
            # Initialize state store
            await self._initialize_state_store()
            
            # Initialize runtime
            await self._initialize_runtime()
            
            # Initialize workflow scheduler
            await self._initialize_workflow_scheduler()
            
            # Initialize agents
            await self._initialize_agents()
            
            self.logger.info("A2A Fabric system initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize A2A Fabric system: {str(e)}")
            raise
    
    async def _initialize_event_bus(self):
        """Initialize event bus."""
        event_bus_config = self.config.get("event_bus", {})
        
        self.event_bus = EventBus(event_bus_config)
        self.logger.info("Event bus initialized")
    
    async def _initialize_state_store(self):
        """Initialize state store."""
        state_store_config = self.config.get("state_store", {})
        backend_type = state_store_config.get("backend_type", "memory")
        
        if backend_type == "memory":
            backend = MemoryStateBackend()
        elif backend_type == "file":
            from .storage.statestore import FileStateBackend
            backend = FileStateBackend(state_store_config.get("storage_path", "state_storage"))
        elif backend_type == "redis":
            from .storage.statestore import RedisStateBackend
            backend = RedisStateBackend(state_store_config.get("redis_url", "redis://localhost:6379"))
        else:
            raise ValueError(f"Unknown state store backend type: {backend_type}")
        
        self.state_store = StateStore(
            backend=backend,
            auto_cleanup_interval=state_store_config.get("auto_cleanup_interval", 300.0)
        )
        
        await self.state_store.start()
        self.logger.info(f"State store initialized with {backend_type} backend")
    
    async def _initialize_runtime(self):
        """Initialize runtime."""
        runtime_config = self.config.get("runtime", {})
        
        config = RuntimeConfig(
            max_agents=runtime_config.get("max_agents", 100),
            heartbeat_interval=runtime_config.get("heartbeat_interval", 30.0),
            health_check_interval=runtime_config.get("health_check_interval", 60.0),
            metrics_collection_interval=runtime_config.get("metrics_collection_interval", 10.0),
            enable_persistence=runtime_config.get("enable_persistence", False),
            enable_security=runtime_config.get("enable_security", True),
            enable_monitoring=runtime_config.get("enable_monitoring", True),
            shutdown_timeout=runtime_config.get("shutdown_timeout", 30.0)
        )
        
        self.runtime = A2AFabricRuntime(config)
        self.logger.info("Runtime initialized")
    
    async def _initialize_workflow_scheduler(self):
        """Initialize workflow scheduler."""
        self.workflow_scheduler = WorkflowScheduler(self.event_bus)
        self.logger.info("Workflow scheduler initialized")
    
    async def _initialize_agents(self):
        """Initialize all agents."""
        agents_config = self.config.get("agents", {})
        
        # Initialize planner agent
        if agents_config.get("planner", {}).get("enabled", True):
            self.planner_agent = PlannerAgent(
                name="planner",
                bus=self.event_bus
            )
            await self.planner_agent.initialize()
            await self.runtime.register_agent(self.planner_agent)
            self.logger.info("Planner agent initialized")
        
        # Initialize executor agent
        if agents_config.get("executor", {}).get("enabled", True):
            executor_config = agents_config.get("executor", {})
            self.executor_agent = ExecutorAgent(
                name="executor",
                bus=self.event_bus,
                max_concurrent_tasks=executor_config.get("max_concurrent_tasks", 10)
            )
            await self.executor_agent.initialize()
            await self.runtime.register_agent(self.executor_agent)
            
            # Register executor with workflow scheduler
            self.workflow_scheduler.register_task_executor("data_processing", self.executor_agent)
            self.workflow_scheduler.register_task_executor("analysis", self.executor_agent)
            self.workflow_scheduler.register_task_executor("model_training", self.executor_agent)
            self.workflow_scheduler.register_task_executor("validation", self.executor_agent)
            self.workflow_scheduler.register_task_executor("report_generation", self.executor_agent)
            self.workflow_scheduler.register_task_executor("generic", self.executor_agent)
            
            self.logger.info("Executor agent initialized")
        
        # Initialize monitor agent
        if agents_config.get("monitor", {}).get("enabled", True):
            self.monitor_agent = MonitorAgent(
                name="monitor",
                bus=self.event_bus
            )
            await self.monitor_agent.initialize()
            await self.runtime.register_agent(self.monitor_agent)
            self.logger.info("Monitor agent initialized")
    
    async def start(self):
        """
        Start the A2A Fabric system.
        """
        try:
            self.logger.info("Starting A2A Fabric system")
            
            # Start runtime
            await self.runtime.start()
            
            self.logger.info("A2A Fabric system started successfully")
            
            # Wait for shutdown signal
            await self._shutdown_event.wait()
            
        except Exception as e:
            self.logger.error(f"Error starting A2A Fabric system: {str(e)}")
            raise
    
    async def shutdown(self):
        """
        Shutdown the A2A Fabric system gracefully.
        """
        try:
            self.logger.info("Shutting down A2A Fabric system")
            
            # Shutdown runtime (this will shutdown all agents)
            if self.runtime:
                await self.runtime.shutdown()
            
            # Shutdown state store
            if self.state_store:
                await self.state_store.stop()
            
            # Set shutdown event
            self._shutdown_event.set()
            
            self.logger.info("A2A Fabric system shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {str(e)}")
    
    async def run_demo(self):
        """
        Run a demonstration of the A2A Fabric system.
        """
        try:
            self.logger.info("Starting A2A Fabric demonstration")
            
            # Wait a bit for system to stabilize
            await asyncio.sleep(2)
            
            # Create a planning request
            await self.event_bus.publish("planning_request", {
                'type': 'create_plan',
                'goal': 'Analyze document corpus and generate insights',
                'parameters': {
                    'strategy': 'parallel',
                    'priority': 'high'
                },
                'constraints': {
                    'max_duration': 300
                },
                'available_resources': ['cpu', 'memory', 'gpu'],
                'priority': 8
            }, source="demo")
            
            # Wait for planning to complete
            await asyncio.sleep(5)
            
            # Create a direct task execution request
            await self.event_bus.publish("executor", {
                'type': 'execute_task',
                'task': {
                    'id': 'demo_task_001',
                    'name': 'Demo Data Processing',
                    'type': 'data_processing',
                    'parameters': {
                        'data_size': 500,
                        'operation': 'transform'
                    },
                    'priority': 7,
                    'estimated_duration': 30,
                    'required_resources': ['cpu', 'memory']
                }
            }, source="demo")
            
            # Wait for task execution
            await asyncio.sleep(10)
            
            # Get system status
            runtime_status = self.runtime.get_status()
            self.logger.info(f"Runtime status: {json.dumps(runtime_status, indent=2)}")
            
            # Get monitoring metrics
            if self.monitor_agent:
                monitoring_stats = self.monitor_agent.get_monitoring_stats()
                self.logger.info(f"Monitoring stats: {json.dumps(monitoring_stats, indent=2)}")
            
            self.logger.info("A2A Fabric demonstration completed")
            
        except Exception as e:
            self.logger.error(f"Error in demonstration: {str(e)}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """
        Get comprehensive system status.
        
        Returns:
            Dict[str, Any]: System status
        """
        status = {
            'system': {
                'status': 'running' if self.runtime and self.runtime.running else 'stopped',
                'uptime_seconds': 0,
                'version': '1.0.0'
            },
            'components': {
                'event_bus': self.event_bus is not None,
                'state_store': self.state_store is not None,
                'runtime': self.runtime is not None,
                'workflow_scheduler': self.workflow_scheduler is not None
            },
            'agents': {
                'planner': self.planner_agent is not None,
                'executor': self.executor_agent is not None,
                'monitor': self.monitor_agent is not None
            }
        }
        
        # Add runtime status if available
        if self.runtime:
            status['runtime'] = self.runtime.get_status()
        
        # Add monitoring stats if available
        if self.monitor_agent:
            status['monitoring'] = self.monitor_agent.get_monitoring_stats()
        
        return status


async def main():
    """
    Main entry point for A2A Fabric system.
    """
    parser = argparse.ArgumentParser(description="A2A Fabric - Agent-to-Agent Fabric System")
    parser.add_argument(
        "--config", "-c",
        type=str,
        help="Path to configuration file"
    )
    parser.add_argument(
        "--demo", "-d",
        action="store_true",
        help="Run demonstration after startup"
    )
    parser.add_argument(
        "--status", "-s",
        action="store_true",
        help="Show system status and exit"
    )
    
    args = parser.parse_args()
    
    # Create and initialize system
    system = A2AFabricSystem(args.config)
    
    try:
        await system.initialize()
        
        if args.status:
            # Show status and exit
            status = system.get_system_status()
            print(json.dumps(status, indent=2))
            return
        
        # Start system
        start_task = asyncio.create_task(system.start())
        
        # Run demo if requested
        if args.demo:
            demo_task = asyncio.create_task(system.run_demo())
            await demo_task
        
        # Wait for system to complete
        await start_task
        
    except KeyboardInterrupt:
        print("\nShutdown requested by user")
    except Exception as e:
        print(f"Error: {str(e)}")
        return 1
    finally:
        await system.shutdown()
    
    return 0


if __name__ == "__main__":
    # Run main function
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
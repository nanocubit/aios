"""
AIOS Core Python Engine

This module provides the main Python interface to the AIOS core system,
including initialization, configuration, and execution management.
"""

import asyncio
import json
import logging
import time
from typing import Optional, Dict, Any, List, Union, Callable
from dataclasses import dataclass, field
from pathlib import Path
import threading

try:
    import aioscorepython
except ImportError:
    print("Warning: AIOS core bindings not available. Using mock implementation.")
    aioscorepython = None

logger = logging.getLogger(__name__)


@dataclass
class EngineConfig:
    """Configuration for AIOS Engine."""
    
    environment: str = "production"
    log_level: str = "info"
    num_workers: int = 4
    memory_limit_mb: int = 8192
    default_hardware: str = "cpu"
    default_mode: str = "asynchronous"
    optimization: str = "basic"
    
    # GPU configuration
    gpu_enabled: bool = False
    gpu_devices: List[int] = field(default_factory=list)
    gpu_memory_fraction: float = 0.8
    gpu_allow_growth: bool = True
    
    # Security configuration
    security_enabled: bool = True
    security_policy_file: Optional[str] = None
    security_encryption_key: Optional[str] = None
    
    # Monitoring configuration
    monitoring_enabled: bool = True
    prometheus_endpoint: Optional[str] = None
    jaeger_endpoint: Optional[str] = None
    log_format: str = "json"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary."""
        return {
            "environment": self.environment,
            "log_level": self.log_level,
            "num_workers": self.num_workers,
            "memory_limit_mb": self.memory_limit_mb,
            "default_hardware": self.default_hardware,
            "default_mode": self.default_mode,
            "optimization": self.optimization,
            "gpu": {
                "enabled": self.gpu_enabled,
                "devices": self.gpu_devices,
                "memory_fraction": self.gpu_memory_fraction,
                "allow_growth": self.gpu_allow_growth
            },
            "security": {
                "enabled": self.security_enabled,
                "policy_file": self.security_policy_file or "",
                "encryption_key": self.security_encryption_key or ""
            },
            "monitoring": {
                "enabled": self.monitoring_enabled,
                "prometheus_endpoint": self.prometheus_endpoint or "",
                "jaeger_endpoint": self.jaeger_endpoint or "",
                "log_format": self.log_format
            }
        }


class MockCore:
    """Mock implementation of AIOS Core for testing without bindings."""
    
    def __init__(self, config: EngineConfig):
        self.config = config
        self.initialized = False
        self.graphs = {}
        self._lock = threading.Lock()
    
    def initialize(self) -> bool:
        """Initialize the mock core."""
        with self._lock:
            if self.initialized:
                return True
            
            logger.info("Initializing mock AIOS Core...")
            time.sleep(0.1)  # Simulate initialization time
            self.initialized = True
            logger.info("Mock AIOS Core initialized successfully")
            return True
    
    def shutdown(self) -> bool:
        """Shutdown the mock core."""
        with self._lock:
            if not self.initialized:
                return True
            
            logger.info("Shutting down mock AIOS Core...")
            self.graphs.clear()
            self.initialized = False
            logger.info("Mock AIOS Core shutdown complete")
            return True
    
    def is_initialized(self) -> bool:
        """Check if core is initialized."""
        return self.initialized
    
    def create_graph(self) -> str:
        """Create a new graph."""
        with self._lock:
            if not self.initialized:
                raise RuntimeError("Core not initialized")
            
            graph_id = f"graph_{len(self.graphs)}"
            self.graphs[graph_id] = {"nodes": [], "edges": []}
            logger.debug(f"Created mock graph: {graph_id}")
            return graph_id
    
    def destroy_graph(self, graph_id: str) -> bool:
        """Destroy a graph."""
        with self._lock:
            if not self.initialized:
                raise RuntimeError("Core not initialized")
            
            if graph_id not in self.graphs:
                raise ValueError(f"Graph not found: {graph_id}")
            
            del self.graphs[graph_id]
            logger.debug(f"Destroyed mock graph: {graph_id}")
            return True
    
    def get_graph(self, graph_id: str) -> Dict[str, Any]:
        """Get a graph."""
        with self._lock:
            if not self.initialized:
                raise RuntimeError("Core not initialized")
            
            if graph_id not in self.graphs:
                raise ValueError(f"Graph not found: {graph_id}")
            
            return self.graphs[graph_id]
    
    def available_hardware(self) -> List[str]:
        """Get available hardware types."""
        if not self.initialized:
            raise RuntimeError("Core not initialized")
        
        hardware = ["cpu"]
        if self.config.gpu_enabled:
            hardware.append("gpu")
        return hardware
    
    def optimal_hardware(self, operation: str) -> str:
        """Get optimal hardware for operation."""
        if not self.initialized:
            raise RuntimeError("Core not initialized")
        
        if self.config.gpu_enabled and any(keyword in operation.lower() 
                                      for keyword in ["gpu", "cuda", "matrix"]):
            return "gpu"
        return "cpu"
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get system metrics."""
        if not self.initialized:
            raise RuntimeError("Core not initialized")
        
        return {
            "core": {
                "initialized": self.initialized,
                "graphs_count": len(self.graphs),
                "hardware_providers_count": len(self.available_hardware())
            },
            "hardware": {
                "cpu": {"utilization": 0.5, "memory_usage": 0.3},
                "gpu": {"utilization": 0.0, "memory_usage": 0.0} if self.config.gpu_enabled else None
            },
            "resources": {
                "allocated_memory_mb": 1024,
                "total_memory_mb": self.config.memory_limit_mb
            }
        }


class Engine:
    """Main AIOS Engine class."""
    
    def __init__(self, config: Optional[EngineConfig] = None):
        """Initialize the AIOS Engine.
        
        Args:
            config: Engine configuration. If None, default config is used.
        """
        self.config = config or EngineConfig()
        self._core = None
        self._initialized = False
        self._lock = threading.Lock()
        
        # Setup logging
        self._setup_logging()
        
        logger.info("AIOS Engine created")
    
    def _setup_logging(self):
        """Setup logging configuration."""
        log_level = getattr(logging, self.config.log_level.upper(), logging.INFO)
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    def initialize(self) -> bool:
        """Initialize the AIOS Engine.
        
        Returns:
            True if initialization successful, False otherwise.
        """
        with self._lock:
            if self._initialized:
                logger.warning("Engine already initialized")
                return True
            
            logger.info("Initializing AIOS Engine...")
            
            try:
                if aioscorepython is not None:
                    # Use real bindings
                    config_dict = self.config.to_dict()
                    self._core = aioscorepython.create_core(config_dict)
                    result = self._core.initialize()
                    
                    if hasattr(result, 'is_success') and result.is_success():
                        self._initialized = True
                        logger.info("AIOS Engine initialized successfully with real bindings")
                        return True
                    else:
                        error_msg = getattr(result, 'error', 'Unknown error')
                        logger.error(f"Failed to initialize AIOS Core: {error_msg}")
                        return False
                else:
                    # Use mock implementation
                    self._core = MockCore(self.config)
                    result = self._core.initialize()
                    self._initialized = result
                    logger.info("AIOS Engine initialized with mock implementation")
                    return result
                    
            except Exception as e:
                logger.error(f"Failed to initialize AIOS Engine: {e}")
                return False
    
    def shutdown(self) -> bool:
        """Shutdown the AIOS Engine.
        
        Returns:
            True if shutdown successful, False otherwise.
        """
        with self._lock:
            if not self._initialized:
                logger.warning("Engine not initialized")
                return True
            
            logger.info("Shutting down AIOS Engine...")
            
            try:
                if self._core:
                    result = self._core.shutdown()
                    self._initialized = False
                    logger.info("AIOS Engine shutdown complete")
                    return result
                else:
                    return False
                    
            except Exception as e:
                logger.error(f"Failed to shutdown AIOS Engine: {e}")
                return False
    
    def is_initialized(self) -> bool:
        """Check if the engine is initialized.
        
        Returns:
            True if initialized, False otherwise.
        """
        return self._initialized
    
    def get_core(self):
        """Get the underlying core instance.
        
        Returns:
            The core instance (real or mock).
        """
        return self._core
    
    def create_graph(self) -> str:
        """Create a new computation graph.
        
        Returns:
            Graph ID.
        
        Raises:
            RuntimeError: If engine not initialized.
        """
        if not self._initialized:
            raise RuntimeError("Engine not initialized")
        
        return self._core.create_graph()
    
    def destroy_graph(self, graph_id: str) -> bool:
        """Destroy a computation graph.
        
        Args:
            graph_id: ID of the graph to destroy.
            
        Returns:
            True if successful, False otherwise.
            
        Raises:
            RuntimeError: If engine not initialized.
            ValueError: If graph not found.
        """
        if not self._initialized:
            raise RuntimeError("Engine not initialized")
        
        return self._core.destroy_graph(graph_id)
    
    def get_graph(self, graph_id: str) -> Dict[str, Any]:
        """Get a computation graph.
        
        Args:
            graph_id: ID of the graph to retrieve.
            
        Returns:
            Graph data.
            
        Raises:
            RuntimeError: If engine not initialized.
            ValueError: If graph not found.
        """
        if not self._initialized:
            raise RuntimeError("Engine not initialized")
        
        return self._core.get_graph(graph_id)
    
    def available_hardware(self) -> List[str]:
        """Get list of available hardware types.
        
        Returns:
            List of available hardware types.
            
        Raises:
            RuntimeError: If engine not initialized.
        """
        if not self._initialized:
            raise RuntimeError("Engine not initialized")
        
        return self._core.available_hardware()
    
    def optimal_hardware(self, operation: str) -> str:
        """Get optimal hardware type for an operation.
        
        Args:
            operation: Description of the operation.
            
        Returns:
            Optimal hardware type.
            
        Raises:
            RuntimeError: If engine not initialized.
        """
        if not self._initialized:
            raise RuntimeError("Engine not initialized")
        
        return self._core.optimal_hardware(operation)
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get system metrics.
        
        Returns:
            Dictionary containing system metrics.
            
        Raises:
            RuntimeError: If engine not initialized.
        """
        if not self._initialized:
            raise RuntimeError("Engine not initialized")
        
        return self._core.get_metrics()
    
    def update_config(self, config: EngineConfig) -> bool:
        """Update engine configuration.
        
        Args:
            config: New configuration.
            
        Returns:
            True if successful, False otherwise.
        """
        with self._lock:
            self.config = config
            
            # Update logging
            self._setup_logging()
            
            # Update core configuration if possible
            if self._core and hasattr(self._core, 'update_config'):
                try:
                    config_dict = self.config.to_dict()
                    result = self._core.update_config(config_dict)
                    return hasattr(result, 'is_success') and result.is_success()
                except Exception as e:
                    logger.error(f"Failed to update core config: {e}")
                    return False
            
            return True
    
    def get_config(self) -> EngineConfig:
        """Get current engine configuration.
        
        Returns:
            Current configuration.
        """
        return self.config


# Global engine instance
_global_engine: Optional[Engine] = None
_engine_lock = threading.Lock()


def get_engine(config: Optional[EngineConfig] = None) -> Engine:
    """Get or create the global engine instance.
    
    Args:
        config: Engine configuration. Only used on first call.
        
    Returns:
        Global engine instance.
    """
    global _global_engine
    
    with _engine_lock:
        if _global_engine is None:
            _global_engine = Engine(config)
        
        return _global_engine


def initialize_engine(config: Optional[EngineConfig] = None) -> bool:
    """Initialize the global engine.
    
    Args:
        config: Engine configuration.
        
    Returns:
        True if successful, False otherwise.
    """
    engine = get_engine(config)
    return engine.initialize()


def shutdown_engine() -> bool:
    """Shutdown the global engine.
    
    Returns:
        True if successful, False otherwise.
    """
    global _global_engine
    
    with _engine_lock:
        if _global_engine is not None:
            result = _global_engine.shutdown()
            _global_engine = None
            return result
        
        return True


def is_engine_initialized() -> bool:
    """Check if the global engine is initialized.
    
    Returns:
        True if initialized, False otherwise.
    """
    global _global_engine
    
    return _global_engine is not None and _global_engine.is_initialized()


# Context manager for engine lifecycle
class EngineContext:
    """Context manager for engine lifecycle."""
    
    def __init__(self, config: Optional[EngineConfig] = None):
        self.config = config
        self.engine = None
    
    def __enter__(self) -> Engine:
        """Enter context and initialize engine."""
        self.engine = get_engine(self.config)
        if not self.engine.initialize():
            raise RuntimeError("Failed to initialize AIOS Engine")
        return self.engine
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context and shutdown engine."""
        if self.engine:
            self.engine.shutdown()


# Convenience function
def with_engine(config: Optional[EngineConfig] = None):
    """Create engine context manager.
    
    Args:
        config: Engine configuration.
        
    Returns:
        Engine context manager.
    """
    return EngineContext(config)
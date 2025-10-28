"""
A2A Fabric StateStore Implementation

StateStore provides persistent state management for agents and workflows in the A2A Fabric system.
It supports multiple backends including Redis, file system, and in-memory storage.
"""

import asyncio
import json
import logging
import pickle
import threading
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, field, asdict
from pathlib import Path
import hashlib


@dataclass
class StateEntry:
    """Represents a state entry with metadata."""
    key: str
    value: Any
    timestamp: datetime
    ttl: Optional[timedelta] = None
    version: int = 1
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def is_expired(self) -> bool:
        """Check if the state entry has expired."""
        if self.ttl is None:
            return False
        return datetime.now() > (self.timestamp + self.ttl)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert state entry to dictionary."""
        return {
            'key': self.key,
            'value': self.value,
            'timestamp': self.timestamp.isoformat(),
            'ttl': self.ttl.total_seconds() if self.ttl else None,
            'version': self.version,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'StateEntry':
        """Create state entry from dictionary."""
        return cls(
            key=data['key'],
            value=data['value'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            ttl=timedelta(seconds=data['ttl']) if data['ttl'] else None,
            version=data['version'],
            metadata=data['metadata']
        )


class StateBackend(ABC):
    """Abstract base class for state storage backends."""
    
    @abstractmethod
    async def get(self, key: str) -> Optional[StateEntry]:
        """Get a state entry by key."""
        pass
    
    @abstractmethod
    async def set(self, entry: StateEntry) -> bool:
        """Set a state entry."""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete a state entry by key."""
        pass
    
    @abstractmethod
    async def list_keys(self, pattern: str = "*") -> List[str]:
        """List keys matching a pattern."""
        pass
    
    @abstractmethod
    async def clear(self) -> bool:
        """Clear all state entries."""
        pass
    
    @abstractmethod
    async def cleanup_expired(self) -> int:
        """Clean up expired entries and return count of cleaned entries."""
        pass


class MemoryStateBackend(StateBackend):
    """In-memory state storage backend."""
    
    def __init__(self):
        """Initialize in-memory backend."""
        self._storage: Dict[str, StateEntry] = {}
        self._lock = threading.RLock()
    
    async def get(self, key: str) -> Optional[StateEntry]:
        """Get a state entry by key."""
        with self._lock:
            entry = self._storage.get(key)
            if entry and not entry.is_expired():
                return entry
            elif entry and entry.is_expired():
                # Remove expired entry
                del self._storage[key]
            return None
    
    async def set(self, entry: StateEntry) -> bool:
        """Set a state entry."""
        with self._lock:
            self._storage[entry.key] = entry
            return True
    
    async def delete(self, key: str) -> bool:
        """Delete a state entry by key."""
        with self._lock:
            if key in self._storage:
                del self._storage[key]
                return True
            return False
    
    async def list_keys(self, pattern: str = "*") -> List[str]:
        """List keys matching a pattern."""
        with self._lock:
            import fnmatch
            return [key for key in self._storage.keys() if fnmatch.fnmatch(key, pattern)]
    
    async def clear(self) -> bool:
        """Clear all state entries."""
        with self._lock:
            self._storage.clear()
            return True
    
    async def cleanup_expired(self) -> int:
        """Clean up expired entries and return count of cleaned entries."""
        with self._lock:
            expired_keys = [
                key for key, entry in self._storage.items() 
                if entry.is_expired()
            ]
            for key in expired_keys:
                del self._storage[key]
            return len(expired_keys)


class FileStateBackend(StateBackend):
    """File-based state storage backend."""
    
    def __init__(self, storage_path: str = "state_storage"):
        """
        Initialize file backend.
        
        Args:
            storage_path: Directory path for state storage
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
    
    def _get_file_path(self, key: str) -> Path:
        """Get file path for a key."""
        # Use hash to avoid filesystem issues with special characters
        key_hash = hashlib.md5(key.encode()).hexdigest()
        return self.storage_path / f"{key_hash}.json"
    
    async def get(self, key: str) -> Optional[StateEntry]:
        """Get a state entry by key."""
        file_path = self._get_file_path(key)
        
        if not file_path.exists():
            return None
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            entry = StateEntry.from_dict(data)
            
            if entry.is_expired():
                await self.delete(key)
                return None
            
            return entry
            
        except Exception as e:
            logging.error(f"Error reading state entry {key}: {str(e)}")
            return None
    
    async def set(self, entry: StateEntry) -> bool:
        """Set a state entry."""
        file_path = self._get_file_path(entry.key)
        
        try:
            with self._lock:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(entry.to_dict(), f, indent=2)
            return True
            
        except Exception as e:
            logging.error(f"Error writing state entry {entry.key}: {str(e)}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete a state entry by key."""
        file_path = self._get_file_path(key)
        
        try:
            with self._lock:
                if file_path.exists():
                    file_path.unlink()
                    return True
            return False
            
        except Exception as e:
            logging.error(f"Error deleting state entry {key}: {str(e)}")
            return False
    
    async def list_keys(self, pattern: str = "*") -> List[str]:
        """List keys matching a pattern."""
        keys = []
        
        try:
            with self._lock:
                for file_path in self.storage_path.glob("*.json"):
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                        
                        entry = StateEntry.from_dict(data)
                        
                        if not entry.is_expired():
                            import fnmatch
                            if fnmatch.fnmatch(entry.key, pattern):
                                keys.append(entry.key)
                        else:
                            # Remove expired file
                            file_path.unlink()
                            
                    except Exception:
                        # Skip corrupted files
                        continue
                        
        except Exception as e:
            logging.error(f"Error listing keys: {str(e)}")
        
        return keys
    
    async def clear(self) -> bool:
        """Clear all state entries."""
        try:
            with self._lock:
                for file_path in self.storage_path.glob("*.json"):
                    file_path.unlink()
            return True
            
        except Exception as e:
            logging.error(f"Error clearing state storage: {str(e)}")
            return False
    
    async def cleanup_expired(self) -> int:
        """Clean up expired entries and return count of cleaned entries."""
        cleaned_count = 0
        
        try:
            with self._lock:
                for file_path in self.storage_path.glob("*.json"):
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                        
                        entry = StateEntry.from_dict(data)
                        
                        if entry.is_expired():
                            file_path.unlink()
                            cleaned_count += 1
                            
                    except Exception:
                        # Skip corrupted files
                        continue
                        
        except Exception as e:
            logging.error(f"Error cleaning up expired entries: {str(e)}")
        
        return cleaned_count


class RedisStateBackend(StateBackend):
    """Redis-based state storage backend."""
    
    def __init__(self, redis_url: str = "redis://localhost:6379", prefix: str = "a2afabric:"):
        """
        Initialize Redis backend.
        
        Args:
            redis_url: Redis connection URL
            prefix: Key prefix for state entries
        """
        try:
            import redis
            self.redis_client = redis.from_url(redis_url)
            self.prefix = prefix
            self._test_connection()
        except ImportError:
            raise ImportError("redis package is required for RedisStateBackend")
    
    def _test_connection(self):
        """Test Redis connection."""
        try:
            self.redis_client.ping()
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Redis: {str(e)}")
    
    def _make_key(self, key: str) -> str:
        """Make a Redis key with prefix."""
        return f"{self.prefix}{key}"
    
    async def get(self, key: str) -> Optional[StateEntry]:
        """Get a state entry by key."""
        try:
            data = self.redis_client.get(self._make_key(key))
            if data:
                entry_dict = json.loads(data)
                entry = StateEntry.from_dict(entry_dict)
                
                if entry.is_expired():
                    await self.delete(key)
                    return None
                
                return entry
            return None
            
        except Exception as e:
            logging.error(f"Error getting state entry {key}: {str(e)}")
            return None
    
    async def set(self, entry: StateEntry) -> bool:
        """Set a state entry."""
        try:
            key = self._make_key(entry.key)
            data = json.dumps(entry.to_dict())
            
            # Set with TTL if specified
            if entry.ttl:
                self.redis_client.setex(key, int(entry.ttl.total_seconds()), data)
            else:
                self.redis_client.set(key, data)
            
            return True
            
        except Exception as e:
            logging.error(f"Error setting state entry {entry.key}: {str(e)}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete a state entry by key."""
        try:
            result = self.redis_client.delete(self._make_key(key))
            return result > 0
            
        except Exception as e:
            logging.error(f"Error deleting state entry {key}: {str(e)}")
            return False
    
    async def list_keys(self, pattern: str = "*") -> List[str]:
        """List keys matching a pattern."""
        try:
            redis_pattern = self._make_key(pattern)
            keys = self.redis_client.keys(redis_pattern)
            
            # Remove prefix from keys
            return [key.decode('utf-8')[len(self.prefix):] for key in keys]
            
        except Exception as e:
            logging.error(f"Error listing keys: {str(e)}")
            return []
    
    async def clear(self) -> bool:
        """Clear all state entries."""
        try:
            keys = self.redis_client.keys(f"{self.prefix}*")
            if keys:
                self.redis_client.delete(*keys)
            return True
            
        except Exception as e:
            logging.error(f"Error clearing state storage: {str(e)}")
            return False
    
    async def cleanup_expired(self) -> int:
        """Clean up expired entries and return count of cleaned entries."""
        # Redis handles TTL automatically, so this is a no-op
        return 0


class StateStore:
    """
    StateStore provides a unified interface for state management in A2A Fabric.
    
    Features:
    - Multiple backend support (Memory, File, Redis)
    - TTL support for automatic expiration
    - Versioning and metadata
    - Atomic operations
    - Cleanup of expired entries
    """
    
    def __init__(self, backend: Optional[StateBackend] = None, 
                 auto_cleanup_interval: float = 300.0):
        """
        Initialize StateStore.
        
        Args:
            backend: State storage backend (defaults to MemoryBackend)
            auto_cleanup_interval: Interval for automatic cleanup of expired entries
        """
        self.backend = backend or MemoryStateBackend()
        self.auto_cleanup_interval = auto_cleanup_interval
        self.logger = logging.getLogger(__name__)
        
        # Background cleanup task
        self._cleanup_task: Optional[asyncio.Task] = None
        self._running = False
        
        # Metrics
        self.metrics = {
            'gets': 0,
            'sets': 0,
            'deletes': 0,
            'hits': 0,
            'misses': 0,
            'expired_cleaned': 0
        }
    
    async def start(self):
        """Start the StateStore and background tasks."""
        if self._running:
            return
        
        self._running = True
        
        # Start cleanup task
        if self.auto_cleanup_interval > 0:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        
        self.logger.info("StateStore started")
    
    async def stop(self):
        """Stop the StateStore and background tasks."""
        if not self._running:
            return
        
        self._running = False
        
        # Cancel cleanup task
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("StateStore stopped")
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get a value by key.
        
        Args:
            key: State key
            
        Returns:
            Optional[Any]: Value or None if not found
        """
        self.metrics['gets'] += 1
        
        entry = await self.backend.get(key)
        
        if entry:
            self.metrics['hits'] += 1
            return entry.value
        else:
            self.metrics['misses'] += 1
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[timedelta] = None,
                  metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Set a value with optional TTL and metadata.
        
        Args:
            key: State key
            value: Value to store
            ttl: Time to live (optional)
            metadata: Additional metadata (optional)
            
        Returns:
            bool: True if successful
        """
        self.metrics['sets'] += 1
        
        # Get existing entry to preserve version
        existing_entry = await self.backend.get(key)
        version = (existing_entry.version + 1) if existing_entry else 1
        
        entry = StateEntry(
            key=key,
            value=value,
            timestamp=datetime.now(),
            ttl=ttl,
            version=version,
            metadata=metadata or {}
        )
        
        return await self.backend.set(entry)
    
    async def delete(self, key: str) -> bool:
        """
        Delete a value by key.
        
        Args:
            key: State key
            
        Returns:
            bool: True if deleted
        """
        self.metrics['deletes'] += 1
        return await self.backend.delete(key)
    
    async def exists(self, key: str) -> bool:
        """
        Check if a key exists.
        
        Args:
            key: State key
            
        Returns:
            bool: True if key exists
        """
        entry = await self.backend.get(key)
        return entry is not None
    
    async def get_with_metadata(self, key: str) -> Optional[StateEntry]:
        """
        Get a state entry with full metadata.
        
        Args:
            key: State key
            
        Returns:
            Optional[StateEntry]: State entry or None if not found
        """
        return await self.backend.get(key)
    
    async def list_keys(self, pattern: str = "*") -> List[str]:
        """
        List keys matching a pattern.
        
        Args:
            pattern: Pattern to match
            
        Returns:
            List[str]: List of matching keys
        """
        return await self.backend.list_keys(pattern)
    
    async def clear(self) -> bool:
        """
        Clear all state entries.
        
        Returns:
            bool: True if successful
        """
        return await self.backend.clear()
    
    async def cleanup_expired(self) -> int:
        """
        Clean up expired entries.
        
        Returns:
            int: Number of entries cleaned
        """
        count = await self.backend.cleanup_expired()
        self.metrics['expired_cleaned'] += count
        return count
    
    async def _cleanup_loop(self):
        """Background loop for cleaning up expired entries."""
        while self._running:
            try:
                await asyncio.sleep(self.auto_cleanup_interval)
                
                if self._running:
                    await self.cleanup_expired()
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in cleanup loop: {str(e)}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get StateStore metrics.
        
        Returns:
            Dict[str, Any]: Metrics dictionary
        """
        total_requests = self.metrics['gets'] + self.metrics['sets'] + self.metrics['deletes']
        hit_rate = self.metrics['hits'] / max(self.metrics['gets'], 1)
        
        return {
            **self.metrics,
            'total_requests': total_requests,
            'hit_rate': hit_rate,
            'running': self._running
        }
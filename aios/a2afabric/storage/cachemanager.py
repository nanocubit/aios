"""
A2A Fabric CacheManager Implementation

CacheManager provides multi-level caching for the A2A Fabric system.
It supports L1 (in-memory), L2 (Redis), and L3 (file) caching with
intelligent promotion and eviction policies.
"""

import asyncio
import json
import logging
import threading
import time
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
import hashlib


class CachePolicy(Enum):
    """Cache eviction policies."""
    LRU = "lru"  # Least Recently Used
    LFU = "lfu"  # Least Frequently Used
    FIFO = "fifo"  # First In, First Out
    TTL = "ttl"  # Time To Live only


@dataclass
class CacheEntry:
    """Represents a cache entry with metadata."""
    key: str
    value: Any
    timestamp: datetime
    ttl: Optional[timedelta] = None
    access_count: int = 0
    last_access: datetime = field(default_factory=datetime.now)
    size_bytes: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Calculate size after initialization."""
        if self.size_bytes == 0:
            self.size_bytes = self._calculate_size()
    
    def _calculate_size(self) -> int:
        """Calculate approximate size of the entry in bytes."""
        try:
            # Serialize value to estimate size
            if isinstance(self.value, (str, int, float, bool)):
                return len(str(self.value).encode('utf-8'))
            else:
                return len(json.dumps(self.value).encode('utf-8'))
        except Exception:
            # Fallback to estimated size
            return 1024
    
    def is_expired(self) -> bool:
        """Check if the cache entry has expired."""
        if self.ttl is None:
            return False
        return datetime.now() > (self.timestamp + self.ttl)
    
    def access(self):
        """Record an access to this entry."""
        self.access_count += 1
        self.last_access = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert cache entry to dictionary."""
        return {
            'key': self.key,
            'value': self.value,
            'timestamp': self.timestamp.isoformat(),
            'ttl': self.ttl.total_seconds() if self.ttl else None,
            'access_count': self.access_count,
            'last_access': self.last_access.isoformat(),
            'size_bytes': self.size_bytes,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CacheEntry':
        """Create cache entry from dictionary."""
        return cls(
            key=data['key'],
            value=data['value'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            ttl=timedelta(seconds=data['ttl']) if data['ttl'] else None,
            access_count=data['access_count'],
            last_access=datetime.fromisoformat(data['last_access']),
            size_bytes=data['size_bytes'],
            metadata=data['metadata']
        )


class CacheLevel(ABC):
    """Abstract base class for cache levels."""
    
    @abstractmethod
    async def get(self, key: str) -> Optional[CacheEntry]:
        """Get a cache entry by key."""
        pass
    
    @abstractmethod
    async def set(self, entry: CacheEntry) -> bool:
        """Set a cache entry."""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete a cache entry by key."""
        pass
    
    @abstractmethod
    async def clear(self) -> bool:
        """Clear all cache entries."""
        pass
    
    @abstractmethod
    async def size(self) -> int:
        """Get the number of entries in the cache."""
        pass
    
    @abstractmethod
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        pass


class MemoryCacheLevel(CacheLevel):
    """In-memory cache level (L1)."""
    
    def __init__(self, max_size: int = 1000, max_memory_mb: int = 100,
                 policy: CachePolicy = CachePolicy.LRU):
        """
        Initialize memory cache level.
        
        Args:
            max_size: Maximum number of entries
            max_memory_mb: Maximum memory usage in MB
            policy: Eviction policy
        """
        self.max_size = max_size
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        self.policy = policy
        self._storage: Dict[str, CacheEntry] = {}
        self._lock = threading.RLock()
        
        # Statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'evictions': 0,
            'current_size': 0,
            'current_memory_bytes': 0
        }
    
    async def get(self, key: str) -> Optional[CacheEntry]:
        """Get a cache entry by key."""
        with self._lock:
            entry = self._storage.get(key)
            
            if entry:
                if entry.is_expired():
                    del self._storage[key]
                    self.stats['misses'] += 1
                    return None
                
                entry.access()
                self.stats['hits'] += 1
                return entry
            else:
                self.stats['misses'] += 1
                return None
    
    async def set(self, entry: CacheEntry) -> bool:
        """Set a cache entry."""
        with self._lock:
            # Check if we need to evict entries
            await self._ensure_capacity(entry.size_bytes)
            
            # Store the entry
            self._storage[entry.key] = entry
            self.stats['sets'] += 1
            self._update_stats()
            
            return True
    
    async def delete(self, key: str) -> bool:
        """Delete a cache entry by key."""
        with self._lock:
            if key in self._storage:
                del self._storage[key]
                self._update_stats()
                return True
            return False
    
    async def clear(self) -> bool:
        """Clear all cache entries."""
        with self._lock:
            self._storage.clear()
            self._update_stats()
            return True
    
    async def size(self) -> int:
        """Get the number of entries in the cache."""
        with self._lock:
            return len(self._storage)
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_requests = self.stats['hits'] + self.stats['misses']
            hit_rate = self.stats['hits'] / max(total_requests, 1)
            
            return {
                **self.stats,
                'hit_rate': hit_rate,
                'max_size': self.max_size,
                'max_memory_bytes': self.max_memory_bytes,
                'memory_usage_percent': (
                    self.stats['current_memory_bytes'] / self.max_memory_bytes * 100
                )
            }
    
    async def _ensure_capacity(self, required_bytes: int):
        """Ensure there's enough capacity for a new entry."""
        # Check size limit
        while len(self._storage) >= self.max_size:
            await self._evict_one()
        
        # Check memory limit
        while (self.stats['current_memory_bytes'] + required_bytes) > self.max_memory_bytes:
            if not await self._evict_one():
                break  # Can't evict more entries
    
    async def _evict_one(self) -> bool:
        """Evict one entry based on the policy."""
        if not self._storage:
            return False
        
        if self.policy == CachePolicy.LRU:
            key_to_evict = min(
                self._storage.keys(),
                key=lambda k: self._storage[k].last_access
            )
        elif self.policy == CachePolicy.LFU:
            key_to_evict = min(
                self._storage.keys(),
                key=lambda k: self._storage[k].access_count
            )
        elif self.policy == CachePolicy.FIFO:
            key_to_evict = min(
                self._storage.keys(),
                key=lambda k: self._storage[k].timestamp
            )
        else:  # TTL
            # Find expired entries first
            expired_keys = [
                k for k, v in self._storage.items() 
                if v.is_expired()
            ]
            if expired_keys:
                key_to_evict = expired_keys[0]
            else:
                # If no expired entries, use LRU as fallback
                key_to_evict = min(
                    self._storage.keys(),
                    key=lambda k: self._storage[k].last_access
                )
        
        del self._storage[key_to_evict]
        self.stats['evictions'] += 1
        self._update_stats()
        
        return True
    
    def _update_stats(self):
        """Update cache statistics."""
        self.stats['current_size'] = len(self._storage)
        self.stats['current_memory_bytes'] = sum(
            entry.size_bytes for entry in self._storage.values()
        )


class RedisCacheLevel(CacheLevel):
    """Redis-based cache level (L2)."""
    
    def __init__(self, redis_url: str = "redis://localhost:6379", 
                 prefix: str = "a2afabric_cache:", ttl_seconds: int = 3600):
        """
        Initialize Redis cache level.
        
        Args:
            redis_url: Redis connection URL
            prefix: Key prefix for cache entries
            ttl_seconds: Default TTL in seconds
        """
        try:
            import redis
            self.redis_client = redis.from_url(redis_url)
            self.prefix = prefix
            self.default_ttl = ttl_seconds
            self._test_connection()
        except ImportError:
            raise ImportError("redis package is required for RedisCacheLevel")
        
        # Statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0,
            'errors': 0
        }
    
    def _test_connection(self):
        """Test Redis connection."""
        try:
            self.redis_client.ping()
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Redis: {str(e)}")
    
    def _make_key(self, key: str) -> str:
        """Make a Redis key with prefix."""
        return f"{self.prefix}{key}"
    
    async def get(self, key: str) -> Optional[CacheEntry]:
        """Get a cache entry by key."""
        try:
            data = self.redis_client.get(self._make_key(key))
            if data:
                entry_dict = json.loads(data)
                entry = CacheEntry.from_dict(entry_dict)
                
                if entry.is_expired():
                    await self.delete(key)
                    self.stats['misses'] += 1
                    return None
                
                entry.access()
                self.stats['hits'] += 1
                return entry
            else:
                self.stats['misses'] += 1
                return None
                
        except Exception as e:
            self.stats['errors'] += 1
            logging.error(f"Error getting cache entry {key}: {str(e)}")
            return None
    
    async def set(self, entry: CacheEntry) -> bool:
        """Set a cache entry."""
        try:
            key = self._make_key(entry.key)
            data = json.dumps(entry.to_dict())
            
            # Use entry TTL or default TTL
            ttl_seconds = int(entry.ttl.total_seconds()) if entry.ttl else self.default_ttl
            
            self.redis_client.setex(key, ttl_seconds, data)
            self.stats['sets'] += 1
            return True
            
        except Exception as e:
            self.stats['errors'] += 1
            logging.error(f"Error setting cache entry {entry.key}: {str(e)}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete a cache entry by key."""
        try:
            result = self.redis_client.delete(self._make_key(key))
            if result > 0:
                self.stats['deletes'] += 1
                return True
            return False
            
        except Exception as e:
            self.stats['errors'] += 1
            logging.error(f"Error deleting cache entry {key}: {str(e)}")
            return False
    
    async def clear(self) -> bool:
        """Clear all cache entries."""
        try:
            keys = self.redis_client.keys(f"{self.prefix}*")
            if keys:
                self.redis_client.delete(*keys)
            return True
            
        except Exception as e:
            self.stats['errors'] += 1
            logging.error(f"Error clearing cache: {str(e)}")
            return False
    
    async def size(self) -> int:
        """Get the number of entries in the cache."""
        try:
            keys = self.redis_client.keys(f"{self.prefix}*")
            return len(keys)
        except Exception:
            return 0
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = self.stats['hits'] / max(total_requests, 1)
        
        return {
            **self.stats,
            'hit_rate': hit_rate,
            'current_size': await self.size()
        }


class FileCacheLevel(CacheLevel):
    """File-based cache level (L3)."""
    
    def __init__(self, cache_dir: str = "file_cache", max_files: int = 10000):
        """
        Initialize file cache level.
        
        Args:
            cache_dir: Directory for cache files
            max_files: Maximum number of cache files
        """
        self.cache_dir = cache_dir
        self.max_files = max_files
        self._lock = threading.RLock()
        
        # Create cache directory
        import os
        os.makedirs(cache_dir, exist_ok=True)
        
        # Statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0,
            'evictions': 0,
            'errors': 0
        }
    
    def _get_file_path(self, key: str) -> str:
        """Get file path for a cache key."""
        # Use hash to avoid filesystem issues
        key_hash = hashlib.md5(key.encode()).hexdigest()
        return f"{self.cache_dir}/{key_hash}.cache"
    
    async def get(self, key: str) -> Optional[CacheEntry]:
        """Get a cache entry by key."""
        file_path = self._get_file_path(key)
        
        try:
            if not os.path.exists(file_path):
                self.stats['misses'] += 1
                return None
            
            with open(file_path, 'r', encoding='utf-8') as f:
                entry_dict = json.load(f)
            
            entry = CacheEntry.from_dict(entry_dict)
            
            if entry.is_expired():
                await self.delete(key)
                self.stats['misses'] += 1
                return None
            
            entry.access()
            self.stats['hits'] += 1
            return entry
            
        except Exception as e:
            self.stats['errors'] += 1
            logging.error(f"Error getting cache entry {key}: {str(e)}")
            return None
    
    async def set(self, entry: CacheEntry) -> bool:
        """Set a cache entry."""
        file_path = self._get_file_path(entry.key)
        
        try:
            with self._lock:
                # Check if we need to evict files
                await self._ensure_capacity()
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(entry.to_dict(), f, indent=2)
                
                self.stats['sets'] += 1
                return True
                
        except Exception as e:
            self.stats['errors'] += 1
            logging.error(f"Error setting cache entry {entry.key}: {str(e)}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete a cache entry by key."""
        file_path = self._get_file_path(key)
        
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                self.stats['deletes'] += 1
                return True
            return False
            
        except Exception as e:
            self.stats['errors'] += 1
            logging.error(f"Error deleting cache entry {key}: {str(e)}")
            return False
    
    async def clear(self) -> bool:
        """Clear all cache entries."""
        try:
            import os
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.cache'):
                    os.remove(os.path.join(self.cache_dir, filename))
            return True
            
        except Exception as e:
            self.stats['errors'] += 1
            logging.error(f"Error clearing cache: {str(e)}")
            return False
    
    async def size(self) -> int:
        """Get the number of entries in the cache."""
        try:
            import os
            return len([f for f in os.listdir(self.cache_dir) if f.endswith('.cache')])
        except Exception:
            return 0
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = self.stats['hits'] / max(total_requests, 1)
        
        return {
            **self.stats,
            'hit_rate': hit_rate,
            'current_size': await self.size(),
            'max_files': self.max_files
        }
    
    async def _ensure_capacity(self):
        """Ensure there's enough capacity for new entries."""
        current_size = await self.size()
        
        while current_size >= self.max_files:
            if not await self._evict_one():
                break
            current_size -= 1
    
    async def _evict_one(self) -> bool:
        """Evict one cache file."""
        try:
            import os
            
            # Find oldest file
            oldest_file = None
            oldest_time = time.time()
            
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.cache'):
                    file_path = os.path.join(self.cache_dir, filename)
                    file_time = os.path.getmtime(file_path)
                    
                    if file_time < oldest_time:
                        oldest_time = file_time
                        oldest_file = file_path
            
            if oldest_file:
                os.remove(oldest_file)
                self.stats['evictions'] += 1
                return True
            
            return False
            
        except Exception as e:
            self.stats['errors'] += 1
            logging.error(f"Error evicting cache file: {str(e)}")
            return False


class CacheManager:
    """
    Multi-level cache manager for A2A Fabric.
    
    Features:
    - L1 (in-memory), L2 (Redis), L3 (file) cache levels
    - Intelligent promotion and eviction
    - Configurable policies and limits
    - Comprehensive metrics and monitoring
    - Automatic cleanup and maintenance
    """
    
    def __init__(self, l1_cache: Optional[MemoryCacheLevel] = None,
                 l2_cache: Optional[RedisCacheLevel] = None,
                 l3_cache: Optional[FileCacheLevel] = None,
                 promotion_enabled: bool = True):
        """
        Initialize CacheManager.
        
        Args:
            l1_cache: L1 (memory) cache level
            l2_cache: L2 (Redis) cache level
            l3_cache: L3 (file) cache level
            promotion_enabled: Enable cache promotion between levels
        """
        self.l1_cache = l1_cache or MemoryCacheLevel()
        self.l2_cache = l2_cache
        self.l3_cache = l3_cache
        self.promotion_enabled = promotion_enabled
        
        self.logger = logging.getLogger(__name__)
        
        # Global statistics
        self.global_stats = {
            'total_requests': 0,
            'l1_hits': 0,
            'l2_hits': 0,
            'l3_hits': 0,
            'total_misses': 0,
            'promotions': 0
        }
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get a value from cache with fallback through levels.
        
        Args:
            key: Cache key
            
        Returns:
            Optional[Any]: Cached value or None if not found
        """
        self.global_stats['total_requests'] += 1
        
        # Try L1 cache first
        entry = await self.l1_cache.get(key)
        if entry:
            self.global_stats['l1_hits'] += 1
            return entry.value
        
        # Try L2 cache
        if self.l2_cache:
            entry = await self.l2_cache.get(key)
            if entry:
                self.global_stats['l2_hits'] += 1
                
                # Promote to L1 if enabled
                if self.promotion_enabled:
                    await self.l1_cache.set(entry)
                    self.global_stats['promotions'] += 1
                
                return entry.value
        
        # Try L3 cache
        if self.l3_cache:
            entry = await self.l3_cache.get(key)
            if entry:
                self.global_stats['l3_hits'] += 1
                
                # Promote to higher levels if enabled
                if self.promotion_enabled:
                    if self.l2_cache:
                        await self.l2_cache.set(entry)
                    await self.l1_cache.set(entry)
                    self.global_stats['promotions'] += 1
                
                return entry.value
        
        # Not found in any level
        self.global_stats['total_misses'] += 1
        return None
    
    async def set(self, key: str, value: Any, ttl: Optional[timedelta] = None,
                  metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Set a value in cache with optional TTL and metadata.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live (optional)
            metadata: Additional metadata (optional)
            
        Returns:
            bool: True if successful
        """
        entry = CacheEntry(
            key=key,
            value=value,
            timestamp=datetime.now(),
            ttl=ttl,
            metadata=metadata or {}
        )
        
        # Set in all available levels
        success = True
        
        # Always set in L1
        success &= await self.l1_cache.set(entry)
        
        # Set in L2 if available
        if self.l2_cache:
            success &= await self.l2_cache.set(entry)
        
        # Set in L3 if available
        if self.l3_cache:
            success &= await self.l3_cache.set(entry)
        
        return success
    
    async def delete(self, key: str) -> bool:
        """
        Delete a value from all cache levels.
        
        Args:
            key: Cache key
            
        Returns:
            bool: True if deleted from at least one level
        """
        success = False
        
        # Delete from all levels
        if await self.l1_cache.delete(key):
            success = True
        
        if self.l2_cache and await self.l2_cache.delete(key):
            success = True
        
        if self.l3_cache and await self.l3_cache.delete(key):
            success = True
        
        return success
    
    async def clear(self) -> bool:
        """
        Clear all cache levels.
        
        Returns:
            bool: True if successful
        """
        success = True
        
        success &= await self.l1_cache.clear()
        
        if self.l2_cache:
            success &= await self.l2_cache.clear()
        
        if self.l3_cache:
            success &= await self.l3_cache.clear()
        
        return success
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive cache statistics.
        
        Returns:
            Dict[str, Any]: Statistics dictionary
        """
        stats = {
            'global_stats': self.global_stats.copy(),
            'levels': {}
        }
        
        # Add level-specific stats
        stats['levels']['l1'] = await self.l1_cache.get_stats()
        
        if self.l2_cache:
            stats['levels']['l2'] = await self.l2_cache.get_stats()
        
        if self.l3_cache:
            stats['levels']['l3'] = await self.l3_cache.get_stats()
        
        # Calculate global hit rate
        total_hits = (
            self.global_stats['l1_hits'] + 
            self.global_stats['l2_hits'] + 
            self.global_stats['l3_hits']
        )
        total_requests = self.global_stats['total_requests']
        stats['global_stats']['hit_rate'] = total_hits / max(total_requests, 1)
        
        return stats
    
    async def maintenance(self):
        """Perform cache maintenance tasks."""
        self.logger.info("Starting cache maintenance")
        
        # Clean up expired entries in all levels
        if hasattr(self.l1_cache, '_cleanup_expired'):
            await self.l1_cache._cleanup_expired()
        
        # File cache handles expiration automatically on access
        
        self.logger.info("Cache maintenance completed")
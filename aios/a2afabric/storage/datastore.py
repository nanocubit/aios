"""
A2A Fabric DataStore Implementation

DataStore provides persistent data storage and retrieval for the A2A Fabric system.
It supports multiple backends including file system, databases, and cloud storage.
"""

import asyncio
import json
import logging
import threading
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Union, Iterator
from dataclasses import dataclass, field
from pathlib import Path
import hashlib
import uuid


@dataclass
class DataRecord:
    """Represents a data record with metadata."""
    id: str
    data: Any
    timestamp: datetime
    data_type: str
    tags: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    checksum: Optional[str] = None
    size_bytes: int = 0
    
    def __post_init__(self):
        """Calculate checksum and size after initialization."""
        if self.checksum is None:
            self.checksum = self._calculate_checksum()
        if self.size_bytes == 0:
            self.size_bytes = self._calculate_size()
    
    def _calculate_checksum(self) -> str:
        """Calculate checksum of the data."""
        try:
            data_str = json.dumps(self.data, sort_keys=True)
            return hashlib.sha256(data_str.encode()).hexdigest()
        except Exception:
            # Fallback for non-serializable data
            return hashlib.sha256(str(self.data).encode()).hexdigest()
    
    def _calculate_size(self) -> int:
        """Calculate size of the data in bytes."""
        try:
            return len(json.dumps(self.data).encode('utf-8'))
        except Exception:
            return len(str(self.data).encode('utf-8'))
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert data record to dictionary."""
        return {
            'id': self.id,
            'data': self.data,
            'timestamp': self.timestamp.isoformat(),
            'data_type': self.data_type,
            'tags': self.tags,
            'metadata': self.metadata,
            'checksum': self.checksum,
            'size_bytes': self.size_bytes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DataRecord':
        """Create data record from dictionary."""
        return cls(
            id=data['id'],
            data=data['data'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            data_type=data['data_type'],
            tags=data['tags'],
            metadata=data['metadata'],
            checksum=data['checksum'],
            size_bytes=data['size_bytes']
        )


@dataclass
class QueryFilter:
    """Filter for querying data records."""
    data_type: Optional[str] = None
    tags: Dict[str, str] = field(default_factory=dict)
    timestamp_range: Optional[tuple] = None  # (start, end)
    metadata_filter: Optional[Dict[str, Any]] = None
    limit: Optional[int] = None
    offset: int = 0
    order_by: str = "timestamp"
    order_desc: bool = True


class DataBackend(ABC):
    """Abstract base class for data storage backends."""
    
    @abstractmethod
    async def store(self, record: DataRecord) -> bool:
        """Store a data record."""
        pass
    
    @abstractmethod
    async def retrieve(self, record_id: str) -> Optional[DataRecord]:
        """Retrieve a data record by ID."""
        pass
    
    @abstractmethod
    async def query(self, filter: QueryFilter) -> List[DataRecord]:
        """Query data records with filters."""
        pass
    
    @abstractmethod
    async def delete(self, record_id: str) -> bool:
        """Delete a data record by ID."""
        pass
    
    @abstractmethod
    async def update(self, record_id: str, data: Any) -> bool:
        """Update a data record."""
        pass
    
    @abstractmethod
    async def list_data_types(self) -> List[str]:
        """List all data types in storage."""
        pass
    
    @abstractmethod
    async def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        pass


class FileDataBackend(DataBackend):
    """File-based data storage backend."""
    
    def __init__(self, storage_path: str = "data_storage", 
                 index_file: str = "data_index.json"):
        """
        Initialize file backend.
        
        Args:
            storage_path: Directory path for data storage
            index_file: Name of the index file
        """
        self.storage_path = Path(storage_path)
        self.index_file = self.storage_path / index_file
        self._lock = threading.RLock()
        
        # Create storage directory
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Load or create index
        self._load_index()
    
    def _load_index(self):
        """Load data index from file."""
        if self.index_file.exists():
            try:
                with open(self.index_file, 'r', encoding='utf-8') as f:
                    self.index = json.load(f)
            except Exception as e:
                logging.error(f"Error loading data index: {str(e)}")
                self.index = {}
        else:
            self.index = {}
    
    def _save_index(self):
        """Save data index to file."""
        try:
            with open(self.index_file, 'w', encoding='utf-8') as f:
                json.dump(self.index, f, indent=2)
        except Exception as e:
            logging.error(f"Error saving data index: {str(e)}")
    
    def _get_file_path(self, record_id: str) -> Path:
        """Get file path for a record ID."""
        # Use subdirectories to avoid too many files in one directory
        prefix = record_id[:2]
        subdir = self.storage_path / prefix
        subdir.mkdir(exist_ok=True)
        return subdir / f"{record_id}.json"
    
    async def store(self, record: DataRecord) -> bool:
        """Store a data record."""
        try:
            file_path = self._get_file_path(record.id)
            
            with self._lock:
                # Store record data
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(record.to_dict(), f, indent=2)
                
                # Update index
                self.index[record.id] = {
                    'data_type': record.data_type,
                    'tags': record.tags,
                    'timestamp': record.timestamp.isoformat(),
                    'size_bytes': record.size_bytes,
                    'file_path': str(file_path.relative_to(self.storage_path))
                }
                
                self._save_index()
            
            return True
            
        except Exception as e:
            logging.error(f"Error storing record {record.id}: {str(e)}")
            return False
    
    async def retrieve(self, record_id: str) -> Optional[DataRecord]:
        """Retrieve a data record by ID."""
        try:
            file_path = self._get_file_path(record_id)
            
            if not file_path.exists():
                return None
            
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return DataRecord.from_dict(data)
            
        except Exception as e:
            logging.error(f"Error retrieving record {record_id}: {str(e)}")
            return None
    
    async def query(self, filter: QueryFilter) -> List[DataRecord]:
        """Query data records with filters."""
        try:
            results = []
            
            with self._lock:
                # Filter records from index
                filtered_ids = []
                
                for record_id, record_info in self.index.items():
                    if self._matches_filter(record_info, filter):
                        filtered_ids.append(record_id)
                
                # Sort records
                if filter.order_by == "timestamp":
                    filtered_ids.sort(
                        key=lambda rid: self.index[rid]['timestamp'],
                        reverse=filter.order_desc
                    )
                
                # Apply pagination
                start = filter.offset
                end = start + filter.limit if filter.limit else None
                paginated_ids = filtered_ids[start:end]
                
                # Load full records
                for record_id in paginated_ids:
                    record = await self.retrieve(record_id)
                    if record:
                        results.append(record)
            
            return results
            
        except Exception as e:
            logging.error(f"Error querying records: {str(e)}")
            return []
    
    def _matches_filter(self, record_info: Dict[str, Any], 
                       filter: QueryFilter) -> bool:
        """Check if a record matches the filter."""
        # Check data type
        if filter.data_type and record_info['data_type'] != filter.data_type:
            return False
        
        # Check tags
        for tag_key, tag_value in filter.tags.items():
            if record_info['tags'].get(tag_key) != tag_value:
                return False
        
        # Check timestamp range
        if filter.timestamp_range:
            record_time = datetime.fromisoformat(record_info['timestamp'])
            start_time, end_time = filter.timestamp_range
            if start_time and record_time < start_time:
                return False
            if end_time and record_time > end_time:
                return False
        
        return True
    
    async def delete(self, record_id: str) -> bool:
        """Delete a data record by ID."""
        try:
            file_path = self._get_file_path(record_id)
            
            with self._lock:
                # Delete file
                if file_path.exists():
                    file_path.unlink()
                
                # Remove from index
                if record_id in self.index:
                    del self.index[record_id]
                    self._save_index()
                
                return True
            
        except Exception as e:
            logging.error(f"Error deleting record {record_id}: {str(e)}")
            return False
    
    async def update(self, record_id: str, data: Any) -> bool:
        """Update a data record."""
        try:
            # Retrieve existing record
            record = await self.retrieve(record_id)
            if not record:
                return False
            
            # Update data and metadata
            record.data = data
            record.timestamp = datetime.now()
            record.checksum = record._calculate_checksum()
            record.size_bytes = record._calculate_size()
            
            # Store updated record
            return await self.store(record)
            
        except Exception as e:
            logging.error(f"Error updating record {record_id}: {str(e)}")
            return False
    
    async def list_data_types(self) -> List[str]:
        """List all data types in storage."""
        try:
            with self._lock:
                data_types = set()
                for record_info in self.index.values():
                    data_types.add(record_info['data_type'])
                return list(data_types)
        except Exception as e:
            logging.error(f"Error listing data types: {str(e)}")
            return []
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        try:
            with self._lock:
                total_records = len(self.index)
                total_size = sum(info['size_bytes'] for info in self.index.values())
                
                data_type_counts = {}
                for info in self.index.values():
                    data_type = info['data_type']
                    data_type_counts[data_type] = data_type_counts.get(data_type, 0) + 1
                
                return {
                    'total_records': total_records,
                    'total_size_bytes': total_size,
                    'data_type_counts': data_type_counts,
                    'storage_path': str(self.storage_path)
                }
        except Exception as e:
            logging.error(f"Error getting stats: {str(e)}")
            return {}


class MemoryDataBackend(DataBackend):
    """In-memory data storage backend."""
    
    def __init__(self):
        """Initialize in-memory backend."""
        self._storage: Dict[str, DataRecord] = {}
        self._lock = threading.RLock()
    
    async def store(self, record: DataRecord) -> bool:
        """Store a data record."""
        with self._lock:
            self._storage[record.id] = record
            return True
    
    async def retrieve(self, record_id: str) -> Optional[DataRecord]:
        """Retrieve a data record by ID."""
        with self._lock:
            return self._storage.get(record_id)
    
    async def query(self, filter: QueryFilter) -> List[DataRecord]:
        """Query data records with filters."""
        with self._lock:
            # Filter records
            filtered_records = []
            
            for record in self._storage.values():
                if self._matches_filter(record, filter):
                    filtered_records.append(record)
            
            # Sort records
            if filter.order_by == "timestamp":
                filtered_records.sort(
                    key=lambda r: r.timestamp,
                    reverse=filter.order_desc
                )
            
            # Apply pagination
            start = filter.offset
            end = start + filter.limit if filter.limit else None
            
            return filtered_records[start:end]
    
    def _matches_filter(self, record: DataRecord, 
                       filter: QueryFilter) -> bool:
        """Check if a record matches the filter."""
        # Check data type
        if filter.data_type and record.data_type != filter.data_type:
            return False
        
        # Check tags
        for tag_key, tag_value in filter.tags.items():
            if record.tags.get(tag_key) != tag_value:
                return False
        
        # Check timestamp range
        if filter.timestamp_range:
            start_time, end_time = filter.timestamp_range
            if start_time and record.timestamp < start_time:
                return False
            if end_time and record.timestamp > end_time:
                return False
        
        return True
    
    async def delete(self, record_id: str) -> bool:
        """Delete a data record by ID."""
        with self._lock:
            if record_id in self._storage:
                del self._storage[record_id]
                return True
            return False
    
    async def update(self, record_id: str, data: Any) -> bool:
        """Update a data record."""
        with self._lock:
            if record_id not in self._storage:
                return False
            
            record = self._storage[record_id]
            record.data = data
            record.timestamp = datetime.now()
            record.checksum = record._calculate_checksum()
            record.size_bytes = record._calculate_size()
            
            return True
    
    async def list_data_types(self) -> List[str]:
        """List all data types in storage."""
        with self._lock:
            data_types = set()
            for record in self._storage.values():
                data_types.add(record.data_type)
            return list(data_types)
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        with self._lock:
            total_records = len(self._storage)
            total_size = sum(record.size_bytes for record in self._storage.values())
            
            data_type_counts = {}
            for record in self._storage.values():
                data_type = record.data_type
                data_type_counts[data_type] = data_type_counts.get(data_type, 0) + 1
            
            return {
                'total_records': total_records,
                'total_size_bytes': total_size,
                'data_type_counts': data_type_counts,
                'backend_type': 'memory'
            }


class DataStore:
    """
    DataStore provides a unified interface for data storage in A2A Fabric.
    
    Features:
    - Multiple backend support (File, Memory, Database)
    - Flexible querying with filters
    - Data integrity with checksums
    - Metadata and tagging support
    - Statistics and monitoring
    """
    
    def __init__(self, backend: Optional[DataBackend] = None):
        """
        Initialize DataStore.
        
        Args:
            backend: Data storage backend (defaults to MemoryBackend)
        """
        self.backend = backend or MemoryDataBackend()
        self.logger = logging.getLogger(__name__)
        
        # Statistics
        self.stats = {
            'stores': 0,
            'retrieves': 0,
            'queries': 0,
            'deletes': 0,
            'updates': 0,
            'errors': 0
        }
    
    async def store(self, data: Any, data_type: str, 
                   tags: Optional[Dict[str, str]] = None,
                   metadata: Optional[Dict[str, Any]] = None,
                   record_id: Optional[str] = None) -> str:
        """
        Store data with metadata.
        
        Args:
            data: Data to store
            data_type: Type of the data
            tags: Tags for categorization (optional)
            metadata: Additional metadata (optional)
            record_id: Custom record ID (optional)
            
        Returns:
            str: Record ID
        """
        try:
            if record_id is None:
                record_id = str(uuid.uuid4())
            
            record = DataRecord(
                id=record_id,
                data=data,
                timestamp=datetime.now(),
                data_type=data_type,
                tags=tags or {},
                metadata=metadata or {}
            )
            
            success = await self.backend.store(record)
            
            if success:
                self.stats['stores'] += 1
                return record_id
            else:
                self.stats['errors'] += 1
                raise Exception("Failed to store data")
                
        except Exception as e:
            self.stats['errors'] += 1
            self.logger.error(f"Error storing data: {str(e)}")
            raise
    
    async def retrieve(self, record_id: str) -> Optional[DataRecord]:
        """
        Retrieve data by record ID.
        
        Args:
            record_id: Record ID
            
        Returns:
            Optional[DataRecord]: Data record or None if not found
        """
        try:
            self.stats['retrieves'] += 1
            return await self.backend.retrieve(record_id)
        except Exception as e:
            self.stats['errors'] += 1
            self.logger.error(f"Error retrieving record {record_id}: {str(e)}")
            return None
    
    async def query(self, data_type: Optional[str] = None,
                   tags: Optional[Dict[str, str]] = None,
                   timestamp_range: Optional[tuple] = None,
                   limit: Optional[int] = None,
                   offset: int = 0,
                   order_by: str = "timestamp",
                   order_desc: bool = True) -> List[DataRecord]:
        """
        Query data records with filters.
        
        Args:
            data_type: Filter by data type (optional)
            tags: Filter by tags (optional)
            timestamp_range: Filter by timestamp range (optional)
            limit: Maximum number of results (optional)
            offset: Offset for pagination (optional)
            order_by: Field to order by (optional)
            order_desc: Order direction (optional)
            
        Returns:
            List[DataRecord]: List of matching records
        """
        try:
            self.stats['queries'] += 1
            
            filter_obj = QueryFilter(
                data_type=data_type,
                tags=tags or {},
                timestamp_range=timestamp_range,
                limit=limit,
                offset=offset,
                order_by=order_by,
                order_desc=order_desc
            )
            
            return await self.backend.query(filter_obj)
            
        except Exception as e:
            self.stats['errors'] += 1
            self.logger.error(f"Error querying data: {str(e)}")
            return []
    
    async def delete(self, record_id: str) -> bool:
        """
        Delete a data record by ID.
        
        Args:
            record_id: Record ID
            
        Returns:
            bool: True if deleted
        """
        try:
            self.stats['deletes'] += 1
            return await self.backend.delete(record_id)
        except Exception as e:
            self.stats['errors'] += 1
            self.logger.error(f"Error deleting record {record_id}: {str(e)}")
            return False
    
    async def update(self, record_id: str, data: Any) -> bool:
        """
        Update a data record.
        
        Args:
            record_id: Record ID
            data: New data
            
        Returns:
            bool: True if updated
        """
        try:
            self.stats['updates'] += 1
            return await self.backend.update(record_id, data)
        except Exception as e:
            self.stats['errors'] += 1
            self.logger.error(f"Error updating record {record_id}: {str(e)}")
            return False
    
    async def list_data_types(self) -> List[str]:
        """
        List all data types in storage.
        
        Returns:
            List[str]: List of data types
        """
        return await self.backend.list_data_types()
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive statistics.
        
        Returns:
            Dict[str, Any]: Statistics dictionary
        """
        backend_stats = await self.backend.get_stats()
        
        return {
            'operation_stats': self.stats.copy(),
            'backend_stats': backend_stats,
            'total_operations': sum(self.stats.values())
        }
    
    async def export_data(self, file_path: str, 
                         data_type: Optional[str] = None) -> int:
        """
        Export data to a file.
        
        Args:
            file_path: Path to export file
            data_type: Filter by data type (optional)
            
        Returns:
            int: Number of records exported
        """
        try:
            records = await self.query(data_type=data_type)
            
            export_data = {
                'export_timestamp': datetime.now().isoformat(),
                'record_count': len(records),
                'records': [record.to_dict() for record in records]
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2)
            
            return len(records)
            
        except Exception as e:
            self.logger.error(f"Error exporting data: {str(e)}")
            return 0
    
    async def import_data(self, file_path: str) -> int:
        """
        Import data from a file.
        
        Args:
            file_path: Path to import file
            
        Returns:
            int: Number of records imported
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            imported_count = 0
            
            for record_dict in import_data.get('records', []):
                record = DataRecord.from_dict(record_dict)
                success = await self.backend.store(record)
                if success:
                    imported_count += 1
            
            return imported_count
            
        except Exception as e:
            self.logger.error(f"Error importing data: {str(e)}")
            return 0
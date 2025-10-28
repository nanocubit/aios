"""
A2A Fabric TaskManager Implementation

TaskManager provides task management and execution capabilities for the A2A Fabric system.
It handles task queuing, scheduling, and execution with various strategies.
"""

import asyncio
import logging
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import heapq
import threading

from .workflowscheduler import Task, TaskStatus, TaskExecutor


class TaskPriority(Enum):
    """Task priority levels."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class QueuedTask:
    """Represents a task in the execution queue."""
    task: Task
    priority: TaskPriority
    queue_time: datetime
    execution_context: Dict[str, Any] = field(default_factory=dict)
    retry_count: int = 0
    max_retries: int = 3
    
    def __lt__(self, other):
        """Compare for priority queue (higher priority first)."""
        if self.priority.value != other.priority.value:
            return self.priority.value > other.priority.value
        return self.queue_time < other.queue_time


@dataclass
class WorkerInfo:
    """Information about a task worker."""
    worker_id: str
    worker_type: str
    status: str  # idle, busy, offline
    current_task: Optional[str] = None
    tasks_completed: int = 0
    tasks_failed: int = 0
    last_heartbeat: datetime = field(default_factory=datetime.now)
    capabilities: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class TaskQueue:
    """Priority-based task queue."""
    
    def __init__(self, max_size: int = 1000):
        """
        Initialize task queue.
        
        Args:
            max_size: Maximum queue size
        """
        self.max_size = max_size
        self._queue = []
        self._queue_lock = threading.RLock()
        self._task_lookup = {}  # task_id -> QueuedTask
    
    def put(self, queued_task: QueuedTask) -> bool:
        """
        Add a task to the queue.
        
        Args:
            queued_task: Task to queue
            
        Returns:
            bool: True if added successfully
        """
        with self._queue_lock:
            if len(self._queue) >= self.max_size:
                return False
            
            heapq.heappush(self._queue, queued_task)
            self._task_lookup[queued_task.task.id] = queued_task
            return True
    
    def get(self) -> Optional[QueuedTask]:
        """
        Get the next task from the queue.
        
        Returns:
            Optional[QueuedTask]: Next task or None if empty
        """
        with self._queue_lock:
            if not self._queue:
                return None
            
            queued_task = heapq.heappop(self._queue)
            self._task_lookup.pop(queued_task.task.id, None)
            return queued_task
    
    def remove(self, task_id: str) -> bool:
        """
        Remove a task from the queue.
        
        Args:
            task_id: Task ID to remove
            
        Returns:
            bool: True if removed
        """
        with self._queue_lock:
            if task_id not in self._task_lookup:
                return False
            
            # Mark as removed (lazy deletion)
            queued_task = self._task_lookup[task_id]
            queued_task.task.id = f"removed_{task_id}"
            self._task_lookup.pop(task_id)
            return True
    
    def size(self) -> int:
        """Get queue size."""
        with self._queue_lock:
            return len(self._queue)
    
    def peek(self) -> Optional[QueuedTask]:
        """Peek at the next task without removing it."""
        with self._queue_lock:
            if not self._queue:
                return None
            
            # Skip removed tasks
            while self._queue and self._queue[0].task.id.startswith("removed_"):
                heapq.heappop(self._queue)
            
            return self._queue[0] if self._queue else None
    
    def get_tasks_by_priority(self) -> Dict[TaskPriority, int]:
        """Get count of tasks by priority."""
        with self._queue_lock:
            counts = {priority: 0 for priority in TaskPriority}
            
            for queued_task in self._queue:
                if not queued_task.task.id.startswith("removed_"):
                    counts[queued_task.priority] += 1
            
            return counts


class LoadBalancingStrategy(ABC):
    """Abstract base class for load balancing strategies."""
    
    @abstractmethod
    def select_worker(self, workers: List[WorkerInfo], 
                    task: Task) -> Optional[WorkerInfo]:
        """
        Select a worker for task execution.
        
        Args:
            workers: List of available workers
            task: Task to execute
            
        Returns:
            Optional[WorkerInfo]: Selected worker or None
        """
        pass


class RoundRobinStrategy(LoadBalancingStrategy):
    """Round-robin load balancing strategy."""
    
    def __init__(self):
        """Initialize round-robin strategy."""
        self._last_worker_index = -1
    
    def select_worker(self, workers: List[WorkerInfo], 
                    task: Task) -> Optional[WorkerInfo]:
        """Select worker using round-robin."""
        available_workers = [
            w for w in workers 
            if w.status == "idle" and task.task_type in w.capabilities
        ]
        
        if not available_workers:
            return None
        
        self._last_worker_index = (self._last_worker_index + 1) % len(available_workers)
        return available_workers[self._last_worker_index]


class LeastLoadedStrategy(LoadBalancingStrategy):
    """Least-loaded load balancing strategy."""
    
    def select_worker(self, workers: List[WorkerInfo], 
                    task: Task) -> Optional[WorkerInfo]:
        """Select worker with least load."""
        available_workers = [
            w for w in workers 
            if w.status == "idle" and task.task_type in w.capabilities
        ]
        
        if not available_workers:
            return None
        
        # Sort by tasks completed (fewer = less loaded)
        available_workers.sort(key=lambda w: w.tasks_completed)
        return available_workers[0]


class TaskManager:
    """
    TaskManager provides comprehensive task management and execution.
    
    Features:
    - Priority-based task queuing
    - Multiple load balancing strategies
    - Worker management and monitoring
    - Task retry and error handling
    - Performance metrics and monitoring
    """
    
    def __init__(self, max_concurrent_tasks: int = 10,
                 load_balancing_strategy: LoadBalancingStrategy = None):
        """
        Initialize TaskManager.
        
        Args:
            max_concurrent_tasks: Maximum concurrent tasks
            load_balancing_strategy: Load balancing strategy
        """
        self.max_concurrent_tasks = max_concurrent_tasks
        self.load_balancing_strategy = load_balancing_strategy or LeastLoadedStrategy()
        
        # Task management
        self.task_queue = TaskQueue()
        self.active_tasks: Dict[str, QueuedTask] = {}
        self.task_executors: Dict[str, TaskExecutor] = {}
        
        # Worker management
        self.workers: Dict[str, WorkerInfo] = {}
        self.worker_tasks: Dict[str, str] = {}  # worker_id -> task_id
        
        # Execution control
        self.semaphore = asyncio.Semaphore(max_concurrent_tasks)
        self.running = False
        self.scheduler_task: Optional[asyncio.Task] = None
        
        # Logging
        self.logger = logging.getLogger(__name__)
        
        # Statistics
        self.stats = {
            'tasks_queued': 0,
            'tasks_started': 0,
            'tasks_completed': 0,
            'tasks_failed': 0,
            'tasks_retried': 0,
            'average_execution_time': 0.0,
            'queue_size': 0,
            'active_workers': 0
        }
    
    def register_task_executor(self, task_type: str, executor: TaskExecutor):
        """
        Register a task executor.
        
        Args:
            task_type: Task type
            executor: Task executor instance
        """
        self.task_executors[task_type] = executor
        self.logger.info(f"Registered task executor for type: {task_type}")
    
    def register_worker(self, worker_info: WorkerInfo):
        """
        Register a worker.
        
        Args:
            worker_info: Worker information
        """
        self.workers[worker_info.worker_id] = worker_info
        self.logger.info(f"Registered worker: {worker_info.worker_id}")
    
    def unregister_worker(self, worker_id: str):
        """
        Unregister a worker.
        
        Args:
            worker_id: Worker ID
        """
        if worker_id in self.workers:
            # Cancel any active task
            if worker_id in self.worker_tasks:
                task_id = self.worker_tasks[worker_id]
                if task_id in self.active_tasks:
                    # Mark task as failed
                    self.active_tasks[task_id].task.id = f"failed_{task_id}"
            
            del self.workers[worker_id]
            self.worker_tasks.pop(worker_id, None)
            self.logger.info(f"Unregistered worker: {worker_id}")
    
    async def submit_task(self, task: Task, 
                        priority: TaskPriority = TaskPriority.NORMAL,
                        execution_context: Optional[Dict[str, Any]] = None,
                        max_retries: int = 3) -> str:
        """
        Submit a task for execution.
        
        Args:
            task: Task to execute
            priority: Task priority
            execution_context: Execution context
            max_retries: Maximum retry attempts
            
        Returns:
            str: Task ID
        """
        queued_task = QueuedTask(
            task=task,
            priority=priority,
            queue_time=datetime.now(),
            execution_context=execution_context or {},
            max_retries=max_retries
        )
        
        success = self.task_queue.put(queued_task)
        if not success:
            raise Exception("Task queue is full")
        
        self.stats['tasks_queued'] += 1
        
        self.logger.info(f"Submitted task {task.id} with priority {priority.name}")
        
        return task.id
    
    async def start(self):
        """Start the task manager."""
        if self.running:
            return
        
        self.running = True
        self.scheduler_task = asyncio.create_task(self._scheduler_loop())
        
        self.logger.info("TaskManager started")
    
    async def stop(self):
        """Stop the task manager."""
        if not self.running:
            return
        
        self.running = False
        
        # Cancel scheduler task
        if self.scheduler_task:
            self.scheduler_task.cancel()
            try:
                await self.scheduler_task
            except asyncio.CancelledError:
                pass
        
        # Wait for active tasks to complete
        while self.active_tasks:
            await asyncio.sleep(0.1)
        
        self.logger.info("TaskManager stopped")
    
    async def _scheduler_loop(self):
        """Main scheduler loop."""
        while self.running:
            try:
                # Get next task from queue
                queued_task = self.task_queue.get()
                if not queued_task:
                    await asyncio.sleep(0.1)
                    continue
                
                # Select worker
                worker = self.load_balancing_strategy.select_worker(
                    list(self.workers.values()), queued_task.task
                )
                
                if not worker:
                    # No available worker, put task back
                    self.task_queue.put(queued_task)
                    await asyncio.sleep(0.5)
                    continue
                
                # Execute task
                asyncio.create_task(self._execute_task(queued_task, worker))
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in scheduler loop: {str(e)}")
                await asyncio.sleep(1.0)
    
    async def _execute_task(self, queued_task: QueuedTask, worker: WorkerInfo):
        """
        Execute a task on a worker.
        
        Args:
            queued_task: Queued task
            worker: Worker to execute on
        """
        async with self.semaphore:
            task_id = queued_task.task.id
            
            try:
                # Update worker status
                worker.status = "busy"
                worker.current_task = task_id
                self.worker_tasks[worker.worker_id] = task_id
                
                # Add to active tasks
                self.active_tasks[task_id] = queued_task
                self.stats['tasks_started'] += 1
                
                # Get task executor
                executor = self.task_executors.get(queued_task.task.task_type)
                if not executor:
                    raise Exception(f"No executor found for task type: {queued_task.task.task_type}")
                
                # Execute task
                start_time = datetime.now()
                
                if queued_task.task.timeout_seconds:
                    result = await asyncio.wait_for(
                        executor.execute(queued_task.task, queued_task.execution_context),
                        timeout=queued_task.task.timeout_seconds
                    )
                else:
                    result = await executor.execute(queued_task.task, queued_task.execution_context)
                
                execution_time = (datetime.now() - start_time).total_seconds()
                
                # Update statistics
                self.stats['tasks_completed'] += 1
                self._update_average_execution_time(execution_time)
                
                # Update worker stats
                worker.tasks_completed += 1
                worker.status = "idle"
                worker.current_task = None
                self.worker_tasks.pop(worker.worker_id, None)
                
                # Remove from active tasks
                self.active_tasks.pop(task_id, None)
                
                self.logger.info(f"Task {task_id} completed successfully in {execution_time:.2f}s")
                
            except Exception as e:
                # Handle task failure
                self.logger.error(f"Task {task_id} failed: {str(e)}")
                
                # Update worker stats
                worker.tasks_failed += 1
                worker.status = "idle"
                worker.current_task = None
                self.worker_tasks.pop(worker.worker_id, None)
                
                # Retry logic
                if queued_task.retry_count < queued_task.max_retries:
                    queued_task.retry_count += 1
                    queued_task.queue_time = datetime.now() + timedelta(seconds=queued_task.task.retry_delay_seconds)
                    
                    # Re-queue task
                    self.task_queue.put(queued_task)
                    self.stats['tasks_retried'] += 1
                    
                    self.logger.info(f"Retrying task {task_id} (attempt {queued_task.retry_count})")
                else:
                    # Max retries exceeded
                    self.stats['tasks_failed'] += 1
                    self.active_tasks.pop(task_id, None)
                    
                    self.logger.error(f"Task {task_id} failed after {queued_task.max_retries} retries")
    
    def _update_average_execution_time(self, execution_time: float):
        """Update average execution time metric."""
        total_completed = self.stats['tasks_completed']
        if total_completed == 1:
            self.stats['average_execution_time'] = execution_time
        else:
            current_avg = self.stats['average_execution_time']
            self.stats['average_execution_time'] = (
                (current_avg * (total_completed - 1) + execution_time) / total_completed
            )
    
    async def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        Get status of a task.
        
        Args:
            task_id: Task ID
            
        Returns:
            Optional[Dict[str, Any]]: Task status or None if not found
        """
        # Check active tasks
        if task_id in self.active_tasks:
            queued_task = self.active_tasks[task_id]
            return {
                'task_id': task_id,
                'status': 'running',
                'priority': queued_task.priority.name,
                'queue_time': queued_task.queue_time.isoformat(),
                'retry_count': queued_task.retry_count,
                'max_retries': queued_task.max_retries
            }
        
        # Check if task is in queue
        for queued_task in self.task_queue._queue:
            if queued_task.task.id == task_id:
                return {
                    'task_id': task_id,
                    'status': 'queued',
                    'priority': queued_task.priority.name,
                    'queue_time': queued_task.queue_time.isoformat(),
                    'retry_count': queued_task.retry_count,
                    'max_retries': queued_task.max_retries
                }
        
        return None
    
    async def cancel_task(self, task_id: str) -> bool:
        """
        Cancel a task.
        
        Args:
            task_id: Task ID
            
        Returns:
            bool: True if cancelled
        """
        # Remove from queue
        if self.task_queue.remove(task_id):
            self.logger.info(f"Cancelled queued task {task_id}")
            return True
        
        # Cancel active task (not implemented for now)
        if task_id in self.active_tasks:
            self.logger.warning(f"Cannot cancel active task {task_id}")
            return False
        
        return False
    
    def get_queue_status(self) -> Dict[str, Any]:
        """
        Get queue status.
        
        Returns:
            Dict[str, Any]: Queue status
        """
        priority_counts = self.task_queue.get_tasks_by_priority()
        
        return {
            'queue_size': self.task_queue.size(),
            'max_size': self.task_queue.max_size,
            'priority_counts': {priority.name: count for priority, count in priority_counts.items()},
            'active_tasks': len(self.active_tasks),
            'max_concurrent_tasks': self.max_concurrent_tasks
        }
    
    def get_worker_status(self) -> Dict[str, Any]:
        """
        Get worker status.
        
        Returns:
            Dict[str, Any]: Worker status
        """
        worker_stats = {
            'total_workers': len(self.workers),
            'idle_workers': sum(1 for w in self.workers.values() if w.status == "idle"),
            'busy_workers': sum(1 for w in self.workers.values() if w.status == "busy"),
            'offline_workers': sum(1 for w in self.workers.values() if w.status == "offline"),
            'workers': []
        }
        
        for worker in self.workers.values():
            worker_stats['workers'].append({
                'worker_id': worker.worker_id,
                'worker_type': worker.worker_type,
                'status': worker.status,
                'current_task': worker.current_task,
                'tasks_completed': worker.tasks_completed,
                'tasks_failed': worker.tasks_failed,
                'capabilities': worker.capabilities,
                'last_heartbeat': worker.last_heartbeat.isoformat()
            })
        
        return worker_stats
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get task manager statistics.
        
        Returns:
            Dict[str, Any]: Statistics
        """
        self.stats['queue_size'] = self.task_queue.size()
        self.stats['active_workers'] = sum(1 for w in self.workers.values() if w.status == "busy")
        
        return {
            **self.stats,
            'registered_workers': len(self.workers),
            'registered_executors': len(self.task_executors),
            'success_rate': (
                self.stats['tasks_completed'] / 
                max(self.stats['tasks_started'], 1)
            )
        }
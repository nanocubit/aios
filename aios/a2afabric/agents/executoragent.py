"""
A2A Fabric ExecutorAgent Implementation

ExecutorAgent is responsible for executing tasks in the A2A Fabric system.
It handles different types of tasks, manages resources, and reports execution results.
"""

import asyncio
import logging
import time
import traceback
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import json
import uuid
import psutil

from ..core.agentbase import Agent, AgentMetadata, AgentConfig
from ..core.a2abus import Event
from ..orchestration.workflowscheduler import Task, TaskExecutor


class TaskType(Enum):
    """Supported task types."""
    DATA_PROCESSING = "data_processing"
    ANALYSIS = "analysis"
    MODEL_TRAINING = "model_training"
    VALIDATION = "validation"
    REPORT_GENERATION = "report_generation"
    GENERIC = "generic"


class ExecutionStatus(Enum):
    """Task execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskExecution:
    """Represents a task execution instance."""
    execution_id: str
    task: Task
    status: ExecutionStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    resource_usage: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, Any] = field(default_factory=dict)
    plan_id: Optional[str] = None
    
    def duration(self) -> Optional[float]:
        """Get execution duration in seconds."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert execution to dictionary."""
        return {
            'execution_id': self.execution_id,
            'task_id': self.task.id,
            'task_type': self.task.task_type,
            'status': self.status.value,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'duration': self.duration(),
            'result': self.result,
            'error': self.error,
            'resource_usage': self.resource_usage,
            'metrics': self.metrics,
            'plan_id': self.plan_id
        }


class ResourceMonitor:
    """Monitor resource usage during task execution."""
    
    def __init__(self):
        """Initialize resource monitor."""
        self.process = psutil.Process()
        self.start_cpu_percent = 0
        self.start_memory_mb = 0
        self.start_time = None
        self.peak_memory_mb = 0
        self.total_cpu_time = 0
    
    def start_monitoring(self):
        """Start resource monitoring."""
        self.start_time = time.time()
        self.start_cpu_percent = self.process.cpu_percent()
        self.start_memory_mb = self.process.memory_info().rss / 1024 / 1024
        self.peak_memory_mb = self.start_memory_mb
        self.total_cpu_time = 0
    
    def update(self):
        """Update resource monitoring."""
        if self.start_time is None:
            return
        
        # Update memory usage
        current_memory_mb = self.process.memory_info().rss / 1024 / 1024
        self.peak_memory_mb = max(self.peak_memory_mb, current_memory_mb)
        
        # Update CPU time
        current_cpu_percent = self.process.cpu_percent()
        self.total_cpu_time += current_cpu_percent
    
    def stop_monitoring(self) -> Dict[str, Any]:
        """Stop monitoring and return resource usage."""
        if self.start_time is None:
            return {}
        
        end_time = time.time()
        duration = end_time - self.start_time
        
        # Get final resource usage
        end_memory_mb = self.process.memory_info().rss / 1024 / 1024
        
        return {
            'duration_seconds': duration,
            'peak_memory_mb': self.peak_memory_mb,
            'start_memory_mb': self.start_memory_mb,
            'end_memory_mb': end_memory_mb,
            'memory_delta_mb': end_memory_mb - self.start_memory_mb,
            'average_cpu_percent': self.total_cpu_time / max(duration, 1),
            'total_cpu_time': self.total_cpu_time
        }


class ExecutorAgent(Agent, TaskExecutor):
    """
    ExecutorAgent for task execution in A2A Fabric.
    
    Features:
    - Multiple task type support
    - Resource monitoring
    - Parallel execution with limits
    - Error handling and retries
    - Performance metrics
    """
    
    def __init__(self, name: str = "executor", bus=None, 
                 config: Optional[AgentConfig] = None,
                 max_concurrent_tasks: int = 5):
        """
        Initialize ExecutorAgent.
        
        Args:
            name: Agent name
            bus: EventBus instance
            config: Agent configuration
            max_concurrent_tasks: Maximum concurrent tasks
        """
        metadata = AgentMetadata(
            name=name,
            version="1.0.0",
            description="Task execution agent for A2A Fabric",
            capabilities=[
                "data_processing",
                "analysis",
                "model_training",
                "validation",
                "report_generation",
                "generic_execution"
            ],
            dependencies=[],
            tags={
                "type": "executor",
                "category": "execution"
            }
        )
        
        # Update config with max concurrent tasks
        if config is None:
            config = AgentConfig()
        config.max_concurrent_tasks = max_concurrent_tasks
        
        super().__init__(name, bus, metadata, config)
        
        # Execution state
        self.active_executions: Dict[str, TaskExecution] = {}
        self.completed_executions: Dict[str, TaskExecution] = {}
        self.failed_executions: Dict[str, TaskExecution] = {}
        
        # Task handlers
        self.task_handlers = {
            TaskType.DATA_PROCESSING.value: self._execute_data_processing,
            TaskType.ANALYSIS.value: self._execute_analysis,
            TaskType.MODEL_TRAINING.value: self._execute_model_training,
            TaskType.VALIDATION.value: self._execute_validation,
            TaskType.REPORT_GENERATION.value: self._execute_report_generation,
            TaskType.GENERIC.value: self._execute_generic
        }
        
        # Execution control
        self.execution_semaphore = asyncio.Semaphore(max_concurrent_tasks)
        self.resource_monitors: Dict[str, ResourceMonitor] = {}
        
        # Statistics
        self.execution_stats = {
            'tasks_executed': 0,
            'tasks_completed': 0,
            'tasks_failed': 0,
            'total_execution_time': 0.0,
            'average_execution_time': 0.0,
            'peak_memory_usage': 0.0,
            'total_cpu_time': 0.0,
            'task_type_counts': {task_type.value: 0 for task_type in TaskType}
        }
    
    async def on_initialize(self):
        """Initialize executor-specific components."""
        # Subscribe to execution-related events
        await self.bus.subscribe("executor", self._handle_execution_event)
        await self.bus.subscribe("task_cancel_request", self._handle_cancel_request)
        
        self.logger.info("ExecutorAgent initialized")
    
    async def onevent(self, event: Event):
        """
        Handle incoming events.
        
        Args:
            event: Event to handle
        """
        try:
            if event.topic == self.name:
                await self._handle_executor_event(event)
            else:
                self.logger.debug(f"Received event on topic {event.topic}")
                
        except Exception as e:
            self.logger.error(f"Error handling event {event.event_id}: {str(e)}")
    
    async def execute(self, task: Task, context: Dict[str, Any]) -> Any:
        """
        Execute a task (implements TaskExecutor interface).
        
        Args:
            task: Task to execute
            context: Execution context
            
        Returns:
            Any: Task result
        """
        execution_id = str(uuid.uuid4())
        
        # Create task execution
        execution = TaskExecution(
            execution_id=execution_id,
            task=task,
            status=ExecutionStatus.PENDING,
            start_time=datetime.now(),
            plan_id=context.get('plan_id')
        )
        
        self.active_executions[execution_id] = execution
        
        try:
            # Execute with semaphore to limit concurrency
            async with self.execution_semaphore:
                return await self._execute_task_with_monitoring(execution, context)
                
        except Exception as e:
            execution.status = ExecutionStatus.FAILED
            execution.error = str(e)
            execution.end_time = datetime.now()
            
            # Move to failed executions
            self.failed_executions[execution_id] = self.active_executions.pop(execution_id)
            self.execution_stats['tasks_failed'] += 1
            
            # Emit task failure event
            await self.emit("task_failed", {
                'execution_id': execution_id,
                'task_id': task.id,
                'task_type': task.task_type,
                'error': str(e),
                'plan_id': execution.plan_id,
                'traceback': traceback.format_exc()
            })
            
            raise
    
    async def _execute_task_with_monitoring(self, execution: TaskExecution, 
                                        context: Dict[str, Any]) -> Any:
        """
        Execute a task with resource monitoring.
        
        Args:
            execution: Task execution instance
            context: Execution context
            
        Returns:
            Any: Task result
        """
        # Start resource monitoring
        monitor = ResourceMonitor()
        monitor.start_monitoring()
        self.resource_monitors[execution.execution_id] = monitor
        
        try:
            # Update execution status
            execution.status = ExecutionStatus.RUNNING
            
            # Get task handler
            handler = self.task_handlers.get(
                execution.task.task_type, 
                self._execute_generic
            )
            
            # Execute task
            result = await handler(execution.task, context, monitor)
            
            # Update execution with result
            execution.result = result
            execution.status = ExecutionStatus.COMPLETED
            execution.end_time = datetime.now()
            
            # Get resource usage
            execution.resource_usage = monitor.stop_monitoring()
            
            # Move to completed executions
            self.completed_executions[execution.execution_id] = self.active_executions.pop(execution.execution_id)
            self.execution_stats['tasks_completed'] += 1
            
            # Update statistics
            self._update_execution_stats(execution)
            
            # Emit task completion event
            await self.emit("task_completed", {
                'execution_id': execution.execution_id,
                'task_id': execution.task.id,
                'task_type': execution.task.task_type,
                'result': result,
                'resource_usage': execution.resource_usage,
                'plan_id': execution.plan_id
            })
            
            return result
            
        finally:
            # Clean up monitor
            self.resource_monitors.pop(execution.execution_id, None)
    
    async def _execute_data_processing(self, task: Task, context: Dict[str, Any], 
                                   monitor: ResourceMonitor) -> Any:
        """Execute data processing task."""
        self.logger.info(f"Executing data processing task: {task.id}")
        
        # Simulate data processing
        data_size = task.parameters.get('data_size', 1000)
        processing_time = min(data_size / 100, 10)  # Max 10 seconds
        
        for i in range(int(processing_time * 10)):  # Update every 0.1 seconds
            await asyncio.sleep(0.1)
            monitor.update()
        
        # Simulate processing result
        result = {
            'processed_records': data_size,
            'processing_time': processing_time,
            'output_size': data_size * 1.2,  # Simulate data growth
            'quality_score': 0.95
        }
        
        return result
    
    async def _execute_analysis(self, task: Task, context: Dict[str, Any], 
                           monitor: ResourceMonitor) -> Any:
        """Execute analysis task."""
        self.logger.info(f"Executing analysis task: {task.id}")
        
        # Simulate analysis
        complexity = task.parameters.get('complexity', 'medium')
        complexity_times = {
            'low': 20,
            'medium': 60,
            'high': 120
        }
        analysis_time = complexity_times.get(complexity, 60)
        
        for i in range(int(analysis_time * 10)):  # Update every 0.1 seconds
            await asyncio.sleep(0.1)
            monitor.update()
        
        # Simulate analysis result
        result = {
            'analysis_type': task.parameters.get('analysis_type', 'general'),
            'complexity': complexity,
            'insights': [
                'Pattern detected in data',
                'Anomaly found at position 42',
                'Trend indicates upward movement'
            ],
            'confidence': 0.87,
            'recommendations': [
                'Investigate anomaly further',
                'Monitor trend closely'
            ]
        }
        
        return result
    
    async def _execute_model_training(self, task: Task, context: Dict[str, Any], 
                                  monitor: ResourceMonitor) -> Any:
        """Execute model training task."""
        self.logger.info(f"Executing model training task: {task.id}")
        
        # Simulate model training
        epochs = task.parameters.get('epochs', 100)
        batch_size = task.parameters.get('batch_size', 32)
        
        training_time = min(epochs * batch_size / 1000, 300)  # Max 5 minutes
        
        for i in range(int(training_time * 10)):  # Update every 0.1 seconds
            await asyncio.sleep(0.1)
            monitor.update()
        
        # Simulate training result
        result = {
            'model_type': task.parameters.get('model_type', 'neural_network'),
            'epochs_completed': epochs,
            'final_loss': 0.0234,
            'accuracy': 0.945,
            'validation_accuracy': 0.921,
            'training_time': training_time,
            'model_size_mb': 45.6
        }
        
        return result
    
    async def _execute_validation(self, task: Task, context: Dict[str, Any], 
                              monitor: ResourceMonitor) -> Any:
        """Execute validation task."""
        self.logger.info(f"Executing validation task: {task.id}")
        
        # Simulate validation
        validation_type = task.parameters.get('validation_type', 'data_quality')
        validation_time = 15  # Fixed 15 seconds
        
        for i in range(int(validation_time * 10)):  # Update every 0.1 seconds
            await asyncio.sleep(0.1)
            monitor.update()
        
        # Simulate validation result
        result = {
            'validation_type': validation_type,
            'passed': True,
            'score': 0.92,
            'issues_found': 2,
            'warnings': 1,
            'recommendations': [
                'Fix data format inconsistencies',
                'Add more validation rules'
            ]
        }
        
        return result
    
    async def _execute_report_generation(self, task: Task, context: Dict[str, Any], 
                                     monitor: ResourceMonitor) -> Any:
        """Execute report generation task."""
        self.logger.info(f"Executing report generation task: {task.id}")
        
        # Simulate report generation
        report_type = task.parameters.get('report_type', 'summary')
        report_time = 45  # Fixed 45 seconds
        
        for i in range(int(report_time * 10)):  # Update every 0.1 seconds
            await asyncio.sleep(0.1)
            monitor.update()
        
        # Simulate report result
        result = {
            'report_type': report_type,
            'format': 'pdf',
            'pages': 12,
            'charts': 5,
            'tables': 3,
            'file_size_kb': 245,
            'generation_time': report_time
        }
        
        return result
    
    async def _execute_generic(self, task: Task, context: Dict[str, Any], 
                           monitor: ResourceMonitor) -> Any:
        """Execute generic task."""
        self.logger.info(f"Executing generic task: {task.id}")
        
        # Simulate generic execution
        execution_time = task.parameters.get('duration', 60)
        
        for i in range(int(execution_time * 10)):  # Update every 0.1 seconds
            await asyncio.sleep(0.1)
            monitor.update()
        
        # Simulate generic result
        result = {
            'task_type': 'generic',
            'parameters': task.parameters,
            'execution_time': execution_time,
            'status': 'completed',
            'output': f"Generic task {task.id} completed successfully"
        }
        
        return result
    
    async def _handle_execution_event(self, event: Event):
        """
        Handle execution-specific events.
        
        Args:
            event: Execution event
        """
        event_type = event.payload.get('type')
        
        if event_type == 'execute_task':
            await self._execute_task_from_event(event)
        elif event_type == 'get_execution_status':
            await self._get_execution_status_from_event(event)
        elif event_type == 'cancel_task':
            await self._cancel_task_from_event(event)
    
    async def _handle_executor_event(self, event: Event):
        """Handle executor-specific events."""
        # This can be used for executor-specific communication
        pass
    
    async def _handle_cancel_request(self, event: Event):
        """
        Handle task cancellation requests.
        
        Args:
            event: Cancellation request event
        """
        execution_id = event.payload.get('execution_id')
        if execution_id and execution_id in self.active_executions:
            await self._cancel_execution(execution_id)
    
    async def _execute_task_from_event(self, event: Event):
        """Execute task from event."""
        try:
            task_data = event.payload.get('task')
            if not task_data:
                return
            
            # Create task object
            task = Task(
                id=task_data['id'],
                name=task_data['name'],
                task_type=task_data['type'],
                parameters=task_data.get('parameters', {}),
                timeout_seconds=task_data.get('timeout_seconds'),
                retry_count=task_data.get('retry_count', 3),
                retry_delay_seconds=task_data.get('retry_delay_seconds', 1.0)
            )
            
            # Create execution context
            context = {
                'plan_id': event.payload.get('plan_id'),
                'plan_strategy': event.payload.get('plan_strategy'),
                'request_id': event.payload.get('request_id')
            }
            
            # Execute task
            result = await self.execute(task, context)
            
            # Send response
            await self.emit("task_execution_response", {
                'execution_id': self.active_executions.get(task.id, {}).get('execution_id'),
                'task_id': task.id,
                'result': result,
                'request_id': event.payload.get('request_id')
            })
            
        except Exception as e:
            self.logger.error(f"Error executing task from event: {str(e)}")
            await self.emit("task_execution_response", {
                'error': str(e),
                'request_id': event.payload.get('request_id')
            })
    
    async def _get_execution_status_from_event(self, event: Event):
        """Get execution status from event."""
        execution_id = event.payload.get('execution_id')
        if not execution_id:
            return
        
        status = await self.get_execution_status(execution_id)
        
        await self.emit("execution_status_response", {
            'execution_id': execution_id,
            'status': status,
            'request_id': event.payload.get('request_id')
        })
    
    async def _cancel_task_from_event(self, event: Event):
        """Cancel task from event."""
        execution_id = event.payload.get('execution_id')
        if execution_id:
            await self._cancel_execution(execution_id)
    
    async def _cancel_execution(self, execution_id: str) -> bool:
        """
        Cancel a task execution.
        
        Args:
            execution_id: Execution ID to cancel
            
        Returns:
            bool: True if cancelled successfully
        """
        if execution_id not in self.active_executions:
            return False
        
        execution = self.active_executions[execution_id]
        execution.status = ExecutionStatus.CANCELLED
        execution.end_time = datetime.now()
        
        # Move to failed executions (cancelled is a type of failure)
        self.failed_executions[execution_id] = self.active_executions.pop(execution_id)
        
        # Clean up resource monitor
        if execution_id in self.resource_monitors:
            monitor = self.resource_monitors.pop(execution_id)
            execution.resource_usage = monitor.stop_monitoring()
        
        self.logger.info(f"Cancelled execution {execution_id}")
        
        # Emit cancellation event
        await self.emit("task_cancelled", {
            'execution_id': execution_id,
            'task_id': execution.task.id,
            'plan_id': execution.plan_id
        })
        
        return True
    
    async def get_execution_status(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """
        Get status of a task execution.
        
        Args:
            execution_id: Execution ID
            
        Returns:
            Optional[Dict[str, Any]]: Execution status or None if not found
        """
        # Check active executions
        if execution_id in self.active_executions:
            execution = self.active_executions[execution_id]
            status = "active"
        
        # Check completed executions
        elif execution_id in self.completed_executions:
            execution = self.completed_executions[execution_id]
            status = "completed"
        
        # Check failed executions
        elif execution_id in self.failed_executions:
            execution = self.failed_executions[execution_id]
            status = "failed"
        
        else:
            return None
        
        return execution.to_dict()
    
    def _update_execution_stats(self, execution: TaskExecution):
        """
        Update execution statistics.
        
        Args:
            execution: Completed execution
        """
        self.execution_stats['tasks_executed'] += 1
        
        # Update execution time
        duration = execution.duration() or 0
        self.execution_stats['total_execution_time'] += duration
        
        total_tasks = self.execution_stats['tasks_executed']
        if total_tasks == 1:
            self.execution_stats['average_execution_time'] = duration
        else:
            current_avg = self.execution_stats['average_execution_time']
            self.execution_stats['average_execution_time'] = (
                (current_avg * (total_tasks - 1) + duration) / total_tasks
            )
        
        # Update resource usage stats
        if execution.resource_usage:
            peak_memory = execution.resource_usage.get('peak_memory_mb', 0)
            self.execution_stats['peak_memory_usage'] = max(
                self.execution_stats['peak_memory_usage'], 
                peak_memory
            )
            
            cpu_time = execution.resource_usage.get('total_cpu_time', 0)
            self.execution_stats['total_cpu_time'] += cpu_time
        
        # Update task type counts
        task_type = execution.task.task_type
        if task_type in self.execution_stats['task_type_counts']:
            self.execution_stats['task_type_counts'][task_type] += 1
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """
        Get execution statistics.
        
        Returns:
            Dict[str, Any]: Execution statistics
        """
        return {
            **self.execution_stats,
            'active_executions': len(self.active_executions),
            'completed_executions': len(self.completed_executions),
            'failed_executions': len(self.failed_executions),
            'success_rate': (
                self.execution_stats['tasks_completed'] / 
                max(self.execution_stats['tasks_executed'], 1)
            ),
            'current_concurrency': self.config.max_concurrent_tasks - self.execution_semaphore._value
        }
    
    def get_supported_task_types(self) -> List[str]:
        """
        Get list of supported task types.
        
        Returns:
            List[str]: Supported task types
        """
        return list(self.task_handlers.keys())
    
    async def cleanup_old_executions(self, max_age_hours: int = 24):
        """
        Clean up old execution records.
        
        Args:
            max_age_hours: Maximum age in hours
        """
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        # Clean up completed executions
        to_remove = []
        for execution_id, execution in self.completed_executions.items():
            if execution.end_time and execution.end_time < cutoff_time:
                to_remove.append(execution_id)
        
        for execution_id in to_remove:
            del self.completed_executions[execution_id]
        
        # Clean up failed executions
        to_remove = []
        for execution_id, execution in self.failed_executions.items():
            if execution.end_time and execution.end_time < cutoff_time:
                to_remove.append(execution_id)
        
        for execution_id in to_remove:
            del self.failed_executions[execution_id]
        
        if to_remove:
            self.logger.info(f"Cleaned up {len(to_remove)} old execution records")
"""
A2A Fabric WorkflowScheduler Implementation

WorkflowScheduler provides workflow orchestration and scheduling for the A2A Fabric system.
It supports complex workflows with dependencies, parallel execution, and error handling.
"""

import asyncio
import logging
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import json

from ..core.a2abus import EventBus, Event


class WorkflowStatus(Enum):
    """Workflow execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class TaskStatus(Enum):
    """Task execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"


@dataclass
class Task:
    """Represents a workflow task."""
    id: str
    name: str
    task_type: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    timeout_seconds: Optional[int] = None
    retry_count: int = 3
    retry_delay_seconds: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert task to dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'task_type': self.task_type,
            'parameters': self.parameters,
            'dependencies': self.dependencies,
            'timeout_seconds': self.timeout_seconds,
            'retry_count': self.retry_count,
            'retry_delay_seconds': self.retry_delay_seconds,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Task':
        """Create task from dictionary."""
        return cls(
            id=data['id'],
            name=data['name'],
            task_type=data['task_type'],
            parameters=data.get('parameters', {}),
            dependencies=data.get('dependencies', []),
            timeout_seconds=data.get('timeout_seconds'),
            retry_count=data.get('retry_count', 3),
            retry_delay_seconds=data.get('retry_delay_seconds', 1.0),
            metadata=data.get('metadata', {})
        )


@dataclass
class TaskExecution:
    """Represents a task execution instance."""
    task_id: str
    execution_id: str
    status: TaskStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    retry_attempt: int = 0
    worker_id: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert task execution to dictionary."""
        return {
            'task_id': self.task_id,
            'execution_id': self.execution_id,
            'status': self.status.value,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'result': self.result,
            'error': self.error,
            'retry_attempt': self.retry_attempt,
            'worker_id': self.worker_id,
            'metrics': self.metrics
        }


@dataclass
class Workflow:
    """Represents a workflow definition."""
    id: str
    name: str
    description: str
    tasks: List[Task]
    parameters: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timeout_seconds: Optional[int] = None
    max_parallel_tasks: int = 10
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert workflow to dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'tasks': [task.to_dict() for task in self.tasks],
            'parameters': self.parameters,
            'metadata': self.metadata,
            'timeout_seconds': self.timeout_seconds,
            'max_parallel_tasks': self.max_parallel_tasks
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Workflow':
        """Create workflow from dictionary."""
        return cls(
            id=data['id'],
            name=data['name'],
            description=data['description'],
            tasks=[Task.from_dict(task_data) for task_data in data['tasks']],
            parameters=data.get('parameters', {}),
            metadata=data.get('metadata', {}),
            timeout_seconds=data.get('timeout_seconds'),
            max_parallel_tasks=data.get('max_parallel_tasks', 10)
        )


@dataclass
class WorkflowExecution:
    """Represents a workflow execution instance."""
    workflow_id: str
    execution_id: str
    status: WorkflowStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    task_executions: Dict[str, TaskExecution] = field(default_factory=dict)
    result: Optional[Any] = None
    error: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert workflow execution to dictionary."""
        return {
            'workflow_id': self.workflow_id,
            'execution_id': self.execution_id,
            'status': self.status.value,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'task_executions': {
                task_id: execution.to_dict() 
                for task_id, execution in self.task_executions.items()
            },
            'result': self.result,
            'error': self.error,
            'parameters': self.parameters,
            'metrics': self.metrics
        }


class TaskExecutor(ABC):
    """Abstract base class for task executors."""
    
    @abstractmethod
    async def execute(self, task: Task, context: Dict[str, Any]) -> Any:
        """
        Execute a task.
        
        Args:
            task: Task to execute
            context: Execution context
            
        Returns:
            Any: Task result
        """
        pass
    
    @abstractmethod
    def get_supported_task_types(self) -> List[str]:
        """
        Get list of supported task types.
        
        Returns:
            List[str]: Supported task types
        """
        pass


class WorkflowScheduler:
    """
    WorkflowScheduler provides workflow orchestration and scheduling.
    
    Features:
    - DAG-based workflow execution
    - Parallel task execution
    - Dependency management
    - Error handling and retries
    - Progress tracking and metrics
    """
    
    def __init__(self, event_bus: Optional[EventBus] = None):
        """
        Initialize WorkflowScheduler.
        
        Args:
            event_bus: EventBus for communication
        """
        self.event_bus = event_bus
        self.workflows: Dict[str, Workflow] = {}
        self.workflow_executions: Dict[str, WorkflowExecution] = {}
        self.task_executors: Dict[str, TaskExecutor] = {}
        
        # Execution state
        self.running_executions: Dict[str, asyncio.Task] = {}
        self.task_semaphore = asyncio.Semaphore(50)  # Limit concurrent tasks
        
        # Logging
        self.logger = logging.getLogger(__name__)
        
        # Statistics
        self.stats = {
            'workflows_created': 0,
            'workflows_started': 0,
            'workflows_completed': 0,
            'workflows_failed': 0,
            'tasks_executed': 0,
            'tasks_failed': 0,
            'total_execution_time': 0.0
        }
    
    def register_task_executor(self, task_type: str, executor: TaskExecutor):
        """
        Register a task executor for a specific task type.
        
        Args:
            task_type: Task type
            executor: Task executor instance
        """
        self.task_executors[task_type] = executor
        self.logger.info(f"Registered task executor for type: {task_type}")
    
    def register_workflow(self, workflow: Workflow) -> bool:
        """
        Register a workflow definition.
        
        Args:
            workflow: Workflow to register
            
        Returns:
            bool: True if registered successfully
        """
        try:
            # Validate workflow
            if not self._validate_workflow(workflow):
                return False
            
            self.workflows[workflow.id] = workflow
            self.stats['workflows_created'] += 1
            
            self.logger.info(f"Registered workflow: {workflow.name} ({workflow.id})")
            
            # Emit workflow registered event
            if self.event_bus:
                asyncio.create_task(self.event_bus.publish("workflow", {
                    'type': 'workflow_registered',
                    'workflow_id': workflow.id,
                    'workflow_name': workflow.name,
                    'timestamp': datetime.now().isoformat()
                }, source="workflow_scheduler"))
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register workflow {workflow.id}: {str(e)}")
            return False
    
    async def start_workflow(self, workflow_id: str, 
                           parameters: Optional[Dict[str, Any]] = None) -> str:
        """
        Start a workflow execution.
        
        Args:
            workflow_id: ID of the workflow to start
            parameters: Workflow parameters (optional)
            
        Returns:
            str: Execution ID
        """
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow = self.workflows[workflow_id]
        execution_id = str(uuid.uuid4())
        
        # Create workflow execution
        execution = WorkflowExecution(
            workflow_id=workflow_id,
            execution_id=execution_id,
            status=WorkflowStatus.PENDING,
            start_time=datetime.now(),
            parameters=parameters or {}
        )
        
        self.workflow_executions[execution_id] = execution
        
        # Start execution in background
        execution_task = asyncio.create_task(
            self._execute_workflow(workflow, execution)
        )
        self.running_executions[execution_id] = execution_task
        
        self.stats['workflows_started'] += 1
        
        self.logger.info(f"Started workflow execution: {execution_id}")
        
        # Emit workflow started event
        if self.event_bus:
            await self.event_bus.publish("workflow", {
                'type': 'workflow_started',
                'workflow_id': workflow_id,
                'execution_id': execution_id,
                'timestamp': datetime.now().isoformat()
            }, source="workflow_scheduler")
        
        return execution_id
    
    async def get_workflow_execution(self, execution_id: str) -> Optional[WorkflowExecution]:
        """
        Get a workflow execution by ID.
        
        Args:
            execution_id: Execution ID
            
        Returns:
            Optional[WorkflowExecution]: Workflow execution or None if not found
        """
        return self.workflow_executions.get(execution_id)
    
    async def cancel_workflow_execution(self, execution_id: str) -> bool:
        """
        Cancel a workflow execution.
        
        Args:
            execution_id: Execution ID
            
        Returns:
            bool: True if cancelled successfully
        """
        if execution_id not in self.workflow_executions:
            return False
        
        execution = self.workflow_executions[execution_id]
        
        if execution.status in [WorkflowStatus.COMPLETED, WorkflowStatus.FAILED, WorkflowStatus.CANCELLED]:
            return False
        
        # Cancel execution task
        if execution_id in self.running_executions:
            self.running_executions[execution_id].cancel()
            del self.running_executions[execution_id]
        
        # Update status
        execution.status = WorkflowStatus.CANCELLED
        execution.end_time = datetime.now()
        
        self.logger.info(f"Cancelled workflow execution: {execution_id}")
        
        # Emit workflow cancelled event
        if self.event_bus:
            await self.event_bus.publish("workflow", {
                'type': 'workflow_cancelled',
                'execution_id': execution_id,
                'timestamp': datetime.now().isoformat()
            }, source="workflow_scheduler")
        
        return True
    
    async def _execute_workflow(self, workflow: Workflow, execution: WorkflowExecution):
        """
        Execute a workflow.
        
        Args:
            workflow: Workflow to execute
            execution: Workflow execution instance
        """
        try:
            execution.status = WorkflowStatus.RUNNING
            
            # Build dependency graph
            task_graph = self._build_task_graph(workflow.tasks)
            
            # Execute tasks
            await self._execute_tasks(workflow, execution, task_graph)
            
            # Check if all tasks completed successfully
            all_completed = all(
                exec_task.status == TaskStatus.COMPLETED 
                for exec_task in execution.task_executions.values()
            )
            
            if all_completed:
                execution.status = WorkflowStatus.COMPLETED
                self.stats['workflows_completed'] += 1
            else:
                execution.status = WorkflowStatus.FAILED
                self.stats['workflows_failed'] += 1
            
        except Exception as e:
            execution.status = WorkflowStatus.FAILED
            execution.error = str(e)
            self.stats['workflows_failed'] += 1
            self.logger.error(f"Workflow execution failed: {execution_id}, Error: {str(e)}")
        
        finally:
            execution.end_time = datetime.now()
            execution.metrics['total_duration'] = (
                execution.end_time - execution.start_time
            ).total_seconds()
            
            # Update statistics
            self.stats['total_execution_time'] += execution.metrics['total_duration']
            
            # Remove from running executions
            if execution.execution_id in self.running_executions:
                del self.running_executions[execution.execution_id]
            
            # Emit workflow completed event
            if self.event_bus:
                await self.event_bus.publish("workflow", {
                    'type': 'workflow_completed',
                    'execution_id': execution.execution_id,
                    'status': execution.status.value,
                    'duration': execution.metrics['total_duration'],
                    'timestamp': datetime.now().isoformat()
                }, source="workflow_scheduler")
    
    def _build_task_graph(self, tasks: List[Task]) -> Dict[str, List[str]]:
        """
        Build task dependency graph.
        
        Args:
            tasks: List of tasks
            
        Returns:
            Dict[str, List[str]]: Task dependency graph
        """
        graph = {}
        
        for task in tasks:
            graph[task.id] = task.dependencies.copy()
        
        return graph
    
    async def _execute_tasks(self, workflow: Workflow, 
                           execution: WorkflowExecution, 
                           task_graph: Dict[str, List[str]]):
        """
        Execute tasks with dependency resolution.
        
        Args:
            workflow: Workflow definition
            execution: Workflow execution instance
            task_graph: Task dependency graph
        """
        # Create task lookup
        task_lookup = {task.id: task for task in workflow.tasks}
        
        # Track completed tasks
        completed_tasks = set()
        running_tasks = {}
        
        while len(completed_tasks) < len(workflow.tasks):
            # Find tasks ready to execute
            ready_tasks = []
            
            for task_id, dependencies in task_graph.items():
                if (task_id not in completed_tasks and 
                    task_id not in running_tasks and
                    all(dep in completed_tasks for dep in dependencies)):
                    ready_tasks.append(task_id)
            
            # Execute ready tasks (with parallel limit)
            semaphore = asyncio.Semaphore(workflow.max_parallel_tasks)
            
            async def execute_task(task_id):
                async with semaphore:
                    task = task_lookup[task_id]
                    await self._execute_single_task(task, execution)
                    return task_id
            
            # Execute tasks in parallel
            if ready_tasks:
                tasks_to_execute = [
                    execute_task(task_id) for task_id in ready_tasks
                ]
                
                # Wait for tasks to complete
                completed_task_ids = await asyncio.gather(*tasks_to_execute, return_exceptions=True)
                
                # Update completed tasks
                for task_id in completed_task_ids:
                    if isinstance(task_id, str):
                        completed_tasks.add(task_id)
                    else:
                        # Handle task execution error
                        self.logger.error(f"Task execution error: {task_id}")
                        # Add to completed to avoid infinite loop
                        # but mark as failed in execution
            else:
                # No tasks ready to execute, check if we're stuck
                if running_tasks:
                    # Wait for running tasks to complete
                    await asyncio.sleep(0.1)
                else:
                    # No tasks running and none ready - likely a dependency issue
                    break
    
    async def _execute_single_task(self, task: Task, execution: WorkflowExecution):
        """
        Execute a single task.
        
        Args:
            task: Task to execute
            execution: Workflow execution instance
        """
        task_execution_id = str(uuid.uuid4())
        
        # Create task execution
        task_execution = TaskExecution(
            task_id=task.id,
            execution_id=task_execution_id,
            status=TaskStatus.PENDING,
            start_time=datetime.now()
        )
        
        execution.task_executions[task.id] = task_execution
        
        # Get task executor
        executor = self.task_executors.get(task.task_type)
        if not executor:
            task_execution.status = TaskStatus.FAILED
            task_execution.error = f"No executor found for task type: {task.task_type}"
            task_execution.end_time = datetime.now()
            self.stats['tasks_failed'] += 1
            return
        
        # Execute task with retries
        for attempt in range(task.retry_count + 1):
            try:
                task_execution.status = TaskStatus.RUNNING
                task_execution.retry_attempt = attempt
                
                # Prepare execution context
                context = {
                    'workflow_execution_id': execution.execution_id,
                    'workflow_parameters': execution.parameters,
                    'task_parameters': task.parameters,
                    'task_metadata': task.metadata
                }
                
                # Execute with timeout
                if task.timeout_seconds:
                    result = await asyncio.wait_for(
                        executor.execute(task, context),
                        timeout=task.timeout_seconds
                    )
                else:
                    result = await executor.execute(task, context)
                
                # Task completed successfully
                task_execution.status = TaskStatus.COMPLETED
                task_execution.result = result
                task_execution.end_time = datetime.now()
                
                self.stats['tasks_executed'] += 1
                
                # Emit task completed event
                if self.event_bus:
                    await self.event_bus.publish("workflow", {
                        'type': 'task_completed',
                        'execution_id': execution.execution_id,
                        'task_id': task.id,
                        'task_execution_id': task_execution_id,
                        'result': result,
                        'timestamp': datetime.now().isoformat()
                    }, source="workflow_scheduler")
                
                break
                
            except asyncio.TimeoutError:
                error_msg = f"Task {task.id} timed out after {task.timeout_seconds} seconds"
                task_execution.error = error_msg
                
                if attempt < task.retry_count:
                    await asyncio.sleep(task.retry_delay_seconds)
                else:
                    task_execution.status = TaskStatus.FAILED
                    task_execution.end_time = datetime.now()
                    self.stats['tasks_failed'] += 1
                    
                    # Emit task failed event
                    if self.event_bus:
                        await self.event_bus.publish("workflow", {
                            'type': 'task_failed',
                            'execution_id': execution.execution_id,
                            'task_id': task.id,
                            'task_execution_id': task_execution_id,
                            'error': error_msg,
                            'timestamp': datetime.now().isoformat()
                        }, source="workflow_scheduler")
                
            except Exception as e:
                error_msg = f"Task {task.id} failed: {str(e)}"
                task_execution.error = error_msg
                
                if attempt < task.retry_count:
                    await asyncio.sleep(task.retry_delay_seconds)
                else:
                    task_execution.status = TaskStatus.FAILED
                    task_execution.end_time = datetime.now()
                    self.stats['tasks_failed'] += 1
                    
                    # Emit task failed event
                    if self.event_bus:
                        await self.event_bus.publish("workflow", {
                            'type': 'task_failed',
                            'execution_id': execution.execution_id,
                            'task_id': task.id,
                            'task_execution_id': task_execution_id,
                            'error': error_msg,
                            'timestamp': datetime.now().isoformat()
                        }, source="workflow_scheduler")
    
    def _validate_workflow(self, workflow: Workflow) -> bool:
        """
        Validate a workflow definition.
        
        Args:
            workflow: Workflow to validate
            
        Returns:
            bool: True if valid
        """
        try:
            # Check for duplicate task IDs
            task_ids = [task.id for task in workflow.tasks]
            if len(task_ids) != len(set(task_ids)):
                self.logger.error("Workflow contains duplicate task IDs")
                return False
            
            # Check dependencies
            task_lookup = {task.id: task for task in workflow.tasks}
            
            for task in workflow.tasks:
                for dep in task.dependencies:
                    if dep not in task_lookup:
                        self.logger.error(f"Task {task.id} depends on non-existent task {dep}")
                        return False
            
            # Check for circular dependencies
            if self._has_circular_dependencies(workflow.tasks):
                self.logger.error("Workflow contains circular dependencies")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error validating workflow: {str(e)}")
            return False
    
    def _has_circular_dependencies(self, tasks: List[Task]) -> bool:
        """
        Check for circular dependencies using DFS.
        
        Args:
            tasks: List of tasks
            
        Returns:
            bool: True if circular dependencies exist
        """
        # Build adjacency list
        graph = {}
        for task in tasks:
            graph[task.id] = task.dependencies
        
        # DFS to detect cycles
        visited = set()
        rec_stack = set()
        
        def has_cycle(node):
            visited.add(node)
            rec_stack.add(node)
            
            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    if has_cycle(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True
            
            rec_stack.remove(node)
            return False
        
        for task_id in graph:
            if task_id not in visited:
                if has_cycle(task_id):
                    return True
        
        return False
    
    async def get_workflow_status(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the status of a workflow execution.
        
        Args:
            execution_id: Execution ID
            
        Returns:
            Optional[Dict[str, Any]]: Workflow status or None if not found
        """
        execution = self.workflow_executions.get(execution_id)
        if not execution:
            return None
        
        # Calculate task statistics
        task_stats = {
            'total': len(execution.task_executions),
            'pending': sum(1 for t in execution.task_executions.values() if t.status == TaskStatus.PENDING),
            'running': sum(1 for t in execution.task_executions.values() if t.status == TaskStatus.RUNNING),
            'completed': sum(1 for t in execution.task_executions.values() if t.status == TaskStatus.COMPLETED),
            'failed': sum(1 for t in execution.task_executions.values() if t.status == TaskStatus.FAILED)
        }
        
        return {
            'execution_id': execution_id,
            'workflow_id': execution.workflow_id,
            'status': execution.status.value,
            'start_time': execution.start_time.isoformat(),
            'end_time': execution.end_time.isoformat() if execution.end_time else None,
            'task_stats': task_stats,
            'error': execution.error,
            'metrics': execution.metrics
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get workflow scheduler statistics.
        
        Returns:
            Dict[str, Any]: Statistics dictionary
        """
        return {
            **self.stats,
            'workflows_registered': len(self.workflows),
            'active_executions': len(self.running_executions),
            'total_executions': len(self.workflow_executions),
            'supported_task_types': list(self.task_executors.keys())
        }
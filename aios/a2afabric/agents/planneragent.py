"""
A2A Fabric PlannerAgent Implementation

PlannerAgent is responsible for planning and coordinating tasks in the A2A Fabric system.
It analyzes goals, creates execution plans, and delegates tasks to appropriate executors.
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import json
import uuid

from ..core.agentbase import Agent, AgentMetadata, AgentConfig
from ..core.a2abus import Event


class PlanningStrategy(Enum):
    """Planning strategies for different types of goals."""
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    PRIORITY_BASED = "priority_based"
    RESOURCE_OPTIMIZED = "resource_optimized"


@dataclass
class Plan:
    """Represents an execution plan."""
    plan_id: str
    goal: str
    strategy: PlanningStrategy
    tasks: List[Dict[str, Any]]
    dependencies: Dict[str, List[str]] = field(default_factory=dict)
    estimated_duration: Optional[timedelta] = None
    priority: int = 5  # 1-10, where 10 is highest
    created_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert plan to dictionary."""
        return {
            'plan_id': self.plan_id,
            'goal': self.goal,
            'strategy': self.strategy.value,
            'tasks': self.tasks,
            'dependencies': self.dependencies,
            'estimated_duration': self.estimated_duration.total_seconds() if self.estimated_duration else None,
            'priority': self.priority,
            'created_at': self.created_at.isoformat(),
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Plan':
        """Create plan from dictionary."""
        return cls(
            plan_id=data['plan_id'],
            goal=data['goal'],
            strategy=PlanningStrategy(data['strategy']),
            tasks=data['tasks'],
            dependencies=data.get('dependencies', {}),
            estimated_duration=timedelta(seconds=data['estimated_duration']) if data.get('estimated_duration') else None,
            priority=data.get('priority', 5),
            created_at=datetime.fromisoformat(data['created_at']),
            metadata=data.get('metadata', {})
        )


@dataclass
class PlanningContext:
    """Context for planning operations."""
    goal: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    constraints: Dict[str, Any] = field(default_factory=dict)
    available_resources: List[str] = field(default_factory=list)
    deadline: Optional[datetime] = None
    priority: int = 5
    metadata: Dict[str, Any] = field(default_factory=dict)


class PlannerAgent(Agent):
    """
    PlannerAgent for task planning and coordination.
    
    Features:
    - Goal analysis and decomposition
    - Multiple planning strategies
    - Resource optimization
    - Plan execution monitoring
    - Adaptive planning based on feedback
    """
    
    def __init__(self, name: str = "planner", bus=None, 
                 config: Optional[AgentConfig] = None):
        """
        Initialize PlannerAgent.
        
        Args:
            name: Agent name
            bus: EventBus instance
            config: Agent configuration
        """
        metadata = AgentMetadata(
            name=name,
            version="1.0.0",
            description="Planning and coordination agent for A2A Fabric",
            capabilities=[
                "goal_analysis",
                "plan_generation",
                "resource_optimization",
                "plan_monitoring"
            ],
            dependencies=["executor"],
            tags={
                "type": "planner",
                "category": "coordination"
            }
        )
        
        super().__init__(name, bus, metadata, config)
        
        # Planning state
        self.active_plans: Dict[str, Plan] = {}
        self.completed_plans: Dict[str, Plan] = {}
        self.failed_plans: Dict[str, Plan] = {}
        
        # Planning strategies
        self.strategy_handlers = {
            PlanningStrategy.SEQUENTIAL: self._plan_sequential,
            PlanningStrategy.PARALLEL: self._plan_parallel,
            PlanningStrategy.PRIORITY_BASED: self._plan_priority_based,
            PlanningStrategy.RESOURCE_OPTIMIZED: self._plan_resource_optimized
        }
        
        # Task templates
        self.task_templates = {
            "data_processing": {
                "type": "process_data",
                "estimated_duration": 30,
                "required_resources": ["cpu", "memory"]
            },
            "analysis": {
                "type": "analyze",
                "estimated_duration": 60,
                "required_resources": ["cpu", "memory", "gpu"]
            },
            "model_training": {
                "type": "train_model",
                "estimated_duration": 300,
                "required_resources": ["gpu", "memory", "storage"]
            },
            "validation": {
                "type": "validate",
                "estimated_duration": 15,
                "required_resources": ["cpu", "memory"]
            },
            "report_generation": {
                "type": "generate_report",
                "estimated_duration": 45,
                "required_resources": ["cpu", "memory"]
            }
        }
        
        # Statistics
        self.planning_stats = {
            'plans_created': 0,
            'plans_completed': 0,
            'plans_failed': 0,
            'tasks_planned': 0,
            'average_planning_time': 0.0,
            'strategy_usage': {strategy.value: 0 for strategy in PlanningStrategy}
        }
    
    async def on_initialize(self):
        """Initialize planner-specific components."""
        # Subscribe to planning-related events
        await self.bus.subscribe("planning_request", self._handle_planning_request)
        await self.bus.subscribe("plan_status_request", self._handle_status_request)
        await self.bus.subscribe("task_completed", self._handle_task_completion)
        await self.bus.subscribe("task_failed", self._handle_task_failure)
        
        self.logger.info("PlannerAgent initialized")
    
    async def onevent(self, event: Event):
        """
        Handle incoming events.
        
        Args:
            event: Event to handle
        """
        try:
            if event.topic == self.name:
                await self._handle_planning_event(event)
            else:
                self.logger.debug(f"Received event on topic {event.topic}")
                
        except Exception as e:
            self.logger.error(f"Error handling event {event.event_id}: {str(e)}")
    
    async def _handle_planning_event(self, event: Event):
        """
        Handle planning-specific events.
        
        Args:
            event: Planning event
        """
        event_type = event.payload.get('type')
        
        if event_type == 'create_plan':
            await self._create_plan_from_event(event)
        elif event_type == 'execute_plan':
            await self._execute_plan_from_event(event)
        elif event_type == 'cancel_plan':
            await self._cancel_plan_from_event(event)
    
    async def _handle_planning_request(self, event: Event):
        """
        Handle external planning requests.
        
        Args:
            event: Planning request event
        """
        try:
            goal = event.payload.get('goal')
            if not goal:
                await self.emit("planning_response", {
                    'type': 'error',
                    'message': 'No goal specified in planning request',
                    'request_id': event.payload.get('request_id')
                })
                return
            
            # Create planning context
            context = PlanningContext(
                goal=goal,
                parameters=event.payload.get('parameters', {}),
                constraints=event.payload.get('constraints', {}),
                available_resources=event.payload.get('available_resources', []),
                deadline=datetime.fromisoformat(event.payload['deadline']) if event.payload.get('deadline') else None,
                priority=event.payload.get('priority', 5),
                metadata=event.payload.get('metadata', {})
            )
            
            # Generate plan
            plan = await self.create_plan(context)
            
            # Send response
            await self.emit("planning_response", {
                'type': 'plan_created',
                'plan': plan.to_dict(),
                'request_id': event.payload.get('request_id')
            })
            
        except Exception as e:
            self.logger.error(f"Error handling planning request: {str(e)}")
            await self.emit("planning_response", {
                'type': 'error',
                'message': str(e),
                'request_id': event.payload.get('request_id')
            })
    
    async def _handle_status_request(self, event: Event):
        """
        Handle plan status requests.
        
        Args:
            event: Status request event
        """
        try:
            plan_id = event.payload.get('plan_id')
            if not plan_id:
                return
            
            status = await self.get_plan_status(plan_id)
            
            await self.emit("plan_status_response", {
                'plan_id': plan_id,
                'status': status,
                'request_id': event.payload.get('request_id')
            })
            
        except Exception as e:
            self.logger.error(f"Error handling status request: {str(e)}")
    
    async def _handle_task_completion(self, event: Event):
        """
        Handle task completion events.
        
        Args:
            event: Task completion event
        """
        try:
            task_id = event.payload.get('task_id')
            plan_id = event.payload.get('plan_id')
            
            if plan_id and plan_id in self.active_plans:
                await self._update_plan_progress(plan_id, task_id, 'completed')
                
        except Exception as e:
            self.logger.error(f"Error handling task completion: {str(e)}")
    
    async def _handle_task_failure(self, event: Event):
        """
        Handle task failure events.
        
        Args:
            event: Task failure event
        """
        try:
            task_id = event.payload.get('task_id')
            plan_id = event.payload.get('plan_id')
            
            if plan_id and plan_id in self.active_plans:
                await self._update_plan_progress(plan_id, task_id, 'failed')
                
        except Exception as e:
            self.logger.error(f"Error handling task failure: {str(e)}")
    
    async def create_plan(self, context: PlanningContext) -> Plan:
        """
        Create an execution plan for a given goal.
        
        Args:
            context: Planning context
            
        Returns:
            Plan: Generated execution plan
        """
        start_time = datetime.now()
        
        try:
            # Analyze goal and determine strategy
            strategy = await self._determine_strategy(context)
            
            # Generate plan using selected strategy
            plan = await self.strategy_handlers[strategy](context)
            
            # Optimize plan
            plan = await self._optimize_plan(plan, context)
            
            # Store plan
            self.active_plans[plan.plan_id] = plan
            
            # Update statistics
            self.planning_stats['plans_created'] += 1
            self.planning_stats['strategy_usage'][strategy.value] += 1
            self.planning_stats['tasks_planned'] += len(plan.tasks)
            
            planning_time = (datetime.now() - start_time).total_seconds()
            self._update_average_planning_time(planning_time)
            
            self.logger.info(f"Created plan {plan.plan_id} for goal: {context.goal}")
            
            return plan
            
        except Exception as e:
            self.logger.error(f"Error creating plan: {str(e)}")
            raise
    
    async def _determine_strategy(self, context: PlanningContext) -> PlanningStrategy:
        """
        Determine the best planning strategy based on context.
        
        Args:
            context: Planning context
            
        Returns:
            PlanningStrategy: Selected strategy
        """
        # Check for explicit strategy preference
        if 'strategy' in context.parameters:
            strategy_name = context.parameters['strategy']
            try:
                return PlanningStrategy(strategy_name)
            except ValueError:
                self.logger.warning(f"Unknown strategy: {strategy_name}, using default")
        
        # Determine strategy based on constraints and resources
        if context.deadline:
            # Has deadline - use priority-based or parallel
            if len(context.available_resources) > 1:
                return PlanningStrategy.PARALLEL
            else:
                return PlanningStrategy.PRIORITY_BASED
        
        elif context.constraints.get('resource_optimization', False):
            return PlanningStrategy.RESOURCE_OPTIMIZED
        
        elif context.constraints.get('sequential_execution', False):
            return PlanningStrategy.SEQUENTIAL
        
        else:
            # Default to parallel if resources available
            if len(context.available_resources) > 1:
                return PlanningStrategy.PARALLEL
            else:
                return PlanningStrategy.PRIORITY_BASED
    
    async def _plan_sequential(self, context: PlanningContext) -> Plan:
        """Create a sequential execution plan."""
        tasks = await self._decompose_goal(context.goal)
        
        # Add sequential dependencies
        dependencies = {}
        for i in range(1, len(tasks)):
            dependencies[tasks[i]['id']] = [tasks[i-1]['id']]
        
        # Estimate duration
        total_duration = sum(task.get('estimated_duration', 0) for task in tasks)
        
        return Plan(
            plan_id=str(uuid.uuid4()),
            goal=context.goal,
            strategy=PlanningStrategy.SEQUENTIAL,
            tasks=tasks,
            dependencies=dependencies,
            estimated_duration=timedelta(seconds=total_duration),
            priority=context.priority,
            metadata={
                'created_by': self.name,
                'context': context.parameters
            }
        )
    
    async def _plan_parallel(self, context: PlanningContext) -> Plan:
        """Create a parallel execution plan."""
        tasks = await self._decompose_goal(context.goal)
        
        # No dependencies for parallel execution
        dependencies = {}
        
        # Estimate duration (longest task)
        max_duration = max(task.get('estimated_duration', 0) for task in tasks) if tasks else 0
        
        return Plan(
            plan_id=str(uuid.uuid4()),
            goal=context.goal,
            strategy=PlanningStrategy.PARALLEL,
            tasks=tasks,
            dependencies=dependencies,
            estimated_duration=timedelta(seconds=max_duration),
            priority=context.priority,
            metadata={
                'created_by': self.name,
                'context': context.parameters,
                'parallel_execution': True
            }
        )
    
    async def _plan_priority_based(self, context: PlanningContext) -> Plan:
        """Create a priority-based execution plan."""
        tasks = await self._decompose_goal(context.goal)
        
        # Sort tasks by priority
        tasks.sort(key=lambda t: t.get('priority', 5), reverse=True)
        
        # Add dependencies based on priority
        dependencies = {}
        for i in range(1, len(tasks)):
            # Only depend on higher priority tasks if they share resources
            prev_task = tasks[i-1]
            curr_task = tasks[i]
            
            if (set(prev_task.get('required_resources', [])) & 
                set(curr_task.get('required_resources', []))):
                dependencies[curr_task['id']] = [prev_task['id']]
        
        # Estimate duration (considering dependencies)
        total_duration = sum(task.get('estimated_duration', 0) for task in tasks)
        
        return Plan(
            plan_id=str(uuid.uuid4()),
            goal=context.goal,
            strategy=PlanningStrategy.PRIORITY_BASED,
            tasks=tasks,
            dependencies=dependencies,
            estimated_duration=timedelta(seconds=total_duration),
            priority=context.priority,
            metadata={
                'created_by': self.name,
                'context': context.parameters,
                'priority_based': True
            }
        )
    
    async def _plan_resource_optimized(self, context: PlanningContext) -> Plan:
        """Create a resource-optimized execution plan."""
        tasks = await self._decompose_goal(context.goal)
        
        # Group tasks by resource requirements
        resource_groups = {}
        for task in tasks:
            resources = tuple(sorted(task.get('required_resources', [])))
            if resources not in resource_groups:
                resource_groups[resources] = []
            resource_groups[resources].append(task)
        
        # Create dependencies between resource groups
        dependencies = {}
        group_order = list(resource_groups.keys())
        
        for i in range(1, len(group_order)):
            current_group = resource_groups[group_order[i]]
            prev_group = resource_groups[group_order[i-1]]
            
            # Last task of previous group depends on first task of current group
            if current_group and prev_group:
                dependencies[current_group[0]['id']] = [prev_group[-1]['id']]
        
        # Flatten tasks
        optimized_tasks = []
        for group in resource_groups.values():
            optimized_tasks.extend(group)
        
        # Estimate duration
        total_duration = sum(task.get('estimated_duration', 0) for task in optimized_tasks)
        
        return Plan(
            plan_id=str(uuid.uuid4()),
            goal=context.goal,
            strategy=PlanningStrategy.RESOURCE_OPTIMIZED,
            tasks=optimized_tasks,
            dependencies=dependencies,
            estimated_duration=timedelta(seconds=total_duration),
            priority=context.priority,
            metadata={
                'created_by': self.name,
                'context': context.parameters,
                'resource_optimized': True,
                'resource_groups': len(resource_groups)
            }
        )
    
    async def _decompose_goal(self, goal: str) -> List[Dict[str, Any]]:
        """
        Decompose a goal into executable tasks.
        
        Args:
            goal: Goal to decompose
            
        Returns:
            List[Dict[str, Any]]: List of tasks
        """
        # Simple goal decomposition based on keywords
        tasks = []
        
        if "analyze" in goal.lower() or "analysis" in goal.lower():
            tasks.append({
                'id': str(uuid.uuid4()),
                'name': 'Data Analysis',
                'type': 'analysis',
                'priority': 8,
                'estimated_duration': 60,
                'required_resources': ['cpu', 'memory', 'gpu'],
                'parameters': {'goal': goal}
            })
        
        if "process" in goal.lower() or "processing" in goal.lower():
            tasks.append({
                'id': str(uuid.uuid4()),
                'name': 'Data Processing',
                'type': 'data_processing',
                'priority': 7,
                'estimated_duration': 30,
                'required_resources': ['cpu', 'memory'],
                'parameters': {'goal': goal}
            })
        
        if "train" in goal.lower() or "training" in goal.lower():
            tasks.append({
                'id': str(uuid.uuid4()),
                'name': 'Model Training',
                'type': 'model_training',
                'priority': 9,
                'estimated_duration': 300,
                'required_resources': ['gpu', 'memory', 'storage'],
                'parameters': {'goal': goal}
            })
        
        if "validate" in goal.lower() or "validation" in goal.lower():
            tasks.append({
                'id': str(uuid.uuid4()),
                'name': 'Validation',
                'type': 'validation',
                'priority': 6,
                'estimated_duration': 15,
                'required_resources': ['cpu', 'memory'],
                'parameters': {'goal': goal}
            })
        
        if "report" in goal.lower() or "reporting" in goal.lower():
            tasks.append({
                'id': str(uuid.uuid4()),
                'name': 'Report Generation',
                'type': 'report_generation',
                'priority': 5,
                'estimated_duration': 45,
                'required_resources': ['cpu', 'memory'],
                'parameters': {'goal': goal}
            })
        
        # If no specific tasks identified, create a generic task
        if not tasks:
            tasks.append({
                'id': str(uuid.uuid4()),
                'name': f'Execute: {goal}',
                'type': 'generic',
                'priority': 5,
                'estimated_duration': 60,
                'required_resources': ['cpu', 'memory'],
                'parameters': {'goal': goal}
            })
        
        return tasks
    
    async def _optimize_plan(self, plan: Plan, context: PlanningContext) -> Plan:
        """
        Optimize a plan based on context constraints.
        
        Args:
            plan: Plan to optimize
            context: Planning context
            
        Returns:
            Plan: Optimized plan
        """
        # Apply deadline optimization
        if context.deadline:
            plan = await self._optimize_for_deadline(plan, context.deadline)
        
        # Apply resource optimization
        if context.available_resources:
            plan = await self._optimize_for_resources(plan, context.available_resources)
        
        return plan
    
    async def _optimize_for_deadline(self, plan: Plan, deadline: datetime) -> Plan:
        """Optimize plan to meet deadline."""
        time_available = (deadline - datetime.now()).total_seconds()
        
        if plan.estimated_duration and plan.estimated_duration.total_seconds() > time_available:
            # Increase task priorities to encourage faster execution
            for task in plan.tasks:
                task['priority'] = min(task.get('priority', 5) + 2, 10)
            
            # Reduce estimated durations (optimistic)
            reduction_factor = time_available / plan.estimated_duration.total_seconds()
            for task in plan.tasks:
                task['estimated_duration'] = int(task.get('estimated_duration', 60) * reduction_factor)
            
            # Update plan duration
            plan.estimated_duration = timedelta(seconds=time_available)
            
            plan.metadata['deadline_optimization'] = True
            plan.metadata['original_duration'] = plan.estimated_duration.total_seconds() / reduction_factor
        
        return plan
    
    async def _optimize_for_resources(self, plan: Plan, available_resources: List[str]) -> Plan:
        """Optimize plan for available resources."""
        # Filter tasks that require unavailable resources
        optimized_tasks = []
        
        for task in plan.tasks:
            required_resources = task.get('required_resources', [])
            
            # Check if all required resources are available
            if all(resource in available_resources for resource in required_resources):
                optimized_tasks.append(task)
            else:
                # Mark task as requiring additional resources
                task['requires_additional_resources'] = True
                task['missing_resources'] = [
                    resource for resource in required_resources 
                    if resource not in available_resources
                ]
                optimized_tasks.append(task)
        
        plan.tasks = optimized_tasks
        plan.metadata['resource_optimization'] = True
        plan.metadata['available_resources'] = available_resources
        
        return plan
    
    async def execute_plan(self, plan_id: str) -> bool:
        """
        Execute a plan by delegating tasks to executors.
        
        Args:
            plan_id: Plan ID to execute
            
        Returns:
            bool: True if execution started successfully
        """
        if plan_id not in self.active_plans:
            self.logger.error(f"Plan {plan_id} not found")
            return False
        
        plan = self.active_plans[plan_id]
        
        try:
            # Send tasks to executor
            for task in plan.tasks:
                await self.emit("executor", {
                    'type': 'execute_task',
                    'task': task,
                    'plan_id': plan_id,
                    'plan_strategy': plan.strategy.value
                })
            
            self.logger.info(f"Started execution of plan {plan_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error executing plan {plan_id}: {str(e)}")
            return False
    
    async def _update_plan_progress(self, plan_id: str, task_id: str, status: str):
        """
        Update plan progress based on task status.
        
        Args:
            plan_id: Plan ID
            task_id: Task ID
            status: Task status
        """
        if plan_id not in self.active_plans:
            return
        
        plan = self.active_plans[plan_id]
        
        # Update task status in plan metadata
        if 'task_status' not in plan.metadata:
            plan.metadata['task_status'] = {}
        
        plan.metadata['task_status'][task_id] = {
            'status': status,
            'timestamp': datetime.now().isoformat()
        }
        
        # Check if plan is complete
        completed_tasks = sum(
            1 for task_status in plan.metadata['task_status'].values()
            if task_status['status'] == 'completed'
        )
        
        if completed_tasks == len(plan.tasks):
            # Move to completed plans
            self.completed_plans[plan_id] = self.active_plans.pop(plan_id)
            self.planning_stats['plans_completed'] += 1
            
            self.logger.info(f"Plan {plan_id} completed successfully")
            
            # Emit plan completion event
            await self.emit("plan_completed", {
                'plan_id': plan_id,
                'goal': plan.goal,
                'strategy': plan.strategy.value,
                'duration': (datetime.now() - plan.created_at).total_seconds()
            })
    
    async def get_plan_status(self, plan_id: str) -> Optional[Dict[str, Any]]:
        """
        Get status of a plan.
        
        Args:
            plan_id: Plan ID
            
        Returns:
            Optional[Dict[str, Any]]: Plan status or None if not found
        """
        # Check active plans
        if plan_id in self.active_plans:
            plan = self.active_plans[plan_id]
            status = "active"
        
        # Check completed plans
        elif plan_id in self.completed_plans:
            plan = self.completed_plans[plan_id]
            status = "completed"
        
        # Check failed plans
        elif plan_id in self.failed_plans:
            plan = self.failed_plans[plan_id]
            status = "failed"
        
        else:
            return None
        
        # Calculate progress
        task_status = plan.metadata.get('task_status', {})
        completed_tasks = sum(
            1 for ts in task_status.values() 
            if ts['status'] == 'completed'
        )
        failed_tasks = sum(
            1 for ts in task_status.values() 
            if ts['status'] == 'failed'
        )
        
        progress = (completed_tasks / len(plan.tasks)) * 100 if plan.tasks else 0
        
        return {
            'plan_id': plan_id,
            'goal': plan.goal,
            'strategy': plan.strategy.value,
            'status': status,
            'progress': progress,
            'total_tasks': len(plan.tasks),
            'completed_tasks': completed_tasks,
            'failed_tasks': failed_tasks,
            'created_at': plan.created_at.isoformat(),
            'estimated_duration': plan.estimated_duration.total_seconds() if plan.estimated_duration else None,
            'priority': plan.priority,
            'metadata': plan.metadata
        }
    
    def _update_average_planning_time(self, planning_time: float):
        """Update average planning time metric."""
        total_plans = self.planning_stats['plans_created']
        if total_plans == 1:
            self.planning_stats['average_planning_time'] = planning_time
        else:
            current_avg = self.planning_stats['average_planning_time']
            self.planning_stats['average_planning_time'] = (
                (current_avg * (total_plans - 1) + planning_time) / total_plans
            )
    
    def get_planning_stats(self) -> Dict[str, Any]:
        """
        Get planning statistics.
        
        Returns:
            Dict[str, Any]: Planning statistics
        """
        return {
            **self.planning_stats,
            'active_plans': len(self.active_plans),
            'completed_plans': len(self.completed_plans),
            'failed_plans': len(self.failed_plans),
            'success_rate': (
                self.planning_stats['plans_completed'] / 
                max(self.planning_stats['plans_created'], 1)
            )
        }
    
    async def _create_plan_from_event(self, event: Event):
        """Create plan from event."""
        goal = event.payload.get('goal')
        if not goal:
            return
        
        context = PlanningContext(
            goal=goal,
            parameters=event.payload.get('parameters', {}),
            constraints=event.payload.get('constraints', {}),
            available_resources=event.payload.get('available_resources', []),
            priority=event.payload.get('priority', 5)
        )
        
        plan = await self.create_plan(context)
        
        await self.emit("plan_created", {
            'plan': plan.to_dict(),
            'request_id': event.payload.get('request_id')
        })
    
    async def _execute_plan_from_event(self, event: Event):
        """Execute plan from event."""
        plan_id = event.payload.get('plan_id')
        if plan_id:
            await self.execute_plan(plan_id)
    
    async def _cancel_plan_from_event(self, event: Event):
        """Cancel plan from event."""
        plan_id = event.payload.get('plan_id')
        if plan_id and plan_id in self.active_plans:
            # Move to failed plans
            plan = self.active_plans.pop(plan_id)
            plan.metadata['cancelled'] = True
            plan.metadata['cancelled_at'] = datetime.now().isoformat()
            self.failed_plans[plan_id] = plan
            
            self.logger.info(f"Cancelled plan {plan_id}")
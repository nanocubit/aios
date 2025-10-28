"""
A2A Fabric DAGExecutor Implementation

DAGExecutor provides Directed Acyclic Graph execution capabilities for A2A Fabric system.
It handles complex dependency graphs, parallel execution, and optimization.
"""

import asyncio
import logging
from typing import Dict, List, Set, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import networkx as nx
import matplotlib.pyplot as plt
import io
import base64

from .workflowscheduler import Task, TaskStatus, TaskExecutor


class NodeStatus(Enum):
    """DAG node execution status."""
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"


@dataclass
class DAGNode:
    """Represents a node in the DAG."""
    id: str
    task: Task
    status: NodeStatus = NodeStatus.PENDING
    dependencies: Set[str] = field(default_factory=set)
    dependents: Set[str] = field(default_factory=set)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    retry_count: int = 0
    execution_context: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Initialize dependencies from task."""
        self.dependencies = set(self.task.dependencies)
    
    def is_ready(self) -> bool:
        """Check if node is ready for execution."""
        return self.status == NodeStatus.READY or (
            self.status == NodeStatus.PENDING and 
            not self.dependencies
        )
    
    def can_execute(self, completed_nodes: Set[str]) -> bool:
        """Check if node can be executed based on completed nodes."""
        return (
            self.status in [NodeStatus.PENDING, NodeStatus.READY] and
            self.dependencies.issubset(completed_nodes)
        )
    
    def duration(self) -> Optional[float]:
        """Get execution duration in seconds."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None


@dataclass
class DAGExecution:
    """Represents a DAG execution instance."""
    dag_id: str
    execution_id: str
    nodes: Dict[str, DAGNode]
    start_time: datetime
    end_time: Optional[datetime] = None
    status: NodeStatus = NodeStatus.PENDING
    completed_nodes: Set[str] = field(default_factory=set)
    failed_nodes: Set[str] = field(default_factory=set)
    running_nodes: Set[str] = field(default_factory=set)
    max_parallel_nodes: int = 10
    execution_context: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, Any] = field(default_factory=dict)
    
    def get_ready_nodes(self) -> List[str]:
        """Get list of nodes ready for execution."""
        ready_nodes = []
        
        for node_id, node in self.nodes.items():
            if node.can_execute(self.completed_nodes):
                ready_nodes.append(node_id)
        
        return ready_nodes
    
    def is_complete(self) -> bool:
        """Check if DAG execution is complete."""
        return (
            len(self.completed_nodes) + len(self.failed_nodes) == 
            len(self.nodes)
        )
    
    def get_critical_path(self) -> List[str]:
        """Get critical path through the DAG."""
        try:
            # Build NetworkX graph
            G = nx.DiGraph()
            
            for node_id, node in self.nodes.items():
                G.add_node(node_id, weight=node.duration() or 0)
                
                for dep in node.dependencies:
                    G.add_edge(dep, node_id)
            
            # Find critical path
            critical_path = nx.dag_longest_path(G, weight='weight')
            return critical_path
            
        except Exception:
            # Fallback to simple path
            return list(self.nodes.keys())


class DAGOptimizer:
    """Optimizes DAG execution for better performance."""
    
    @staticmethod
    def optimize_execution_order(nodes: Dict[str, DAGNode]) -> List[str]:
        """
        Optimize execution order for maximum parallelism.
        
        Args:
            nodes: DAG nodes
            
        Returns:
            List[str]: Optimized execution order
        """
        try:
            # Build NetworkX graph
            G = nx.DiGraph()
            
            for node_id, node in nodes.items():
                G.add_node(node_id)
                
                for dep in node.dependencies:
                    G.add_edge(dep, node_id)
            
            # Get topological levels
            levels = {}
            for node_id in nx.topological_sort(G):
                if not G.pred[node_id]:  # No predecessors
                    levels[node_id] = 0
                else:
                    levels[node_id] = max(levels[pred] for pred in G.pred[node_id]) + 1
            
            # Group by levels and sort within each level
            level_groups = {}
            for node_id, level in levels.items():
                if level not in level_groups:
                    level_groups[level] = []
                level_groups[level].append(node_id)
            
            # Sort nodes within each level by estimated duration (longest first)
            execution_order = []
            for level in sorted(level_groups.keys()):
                level_nodes = level_groups[level]
                # Sort by task timeout or estimated duration
                level_nodes.sort(
                    key=lambda nid: nodes[nid].task.timeout_seconds or 0,
                    reverse=True
                )
                execution_order.extend(level_nodes)
            
            return execution_order
            
        except Exception as e:
            logging.error(f"Error optimizing execution order: {str(e)}")
            # Fallback to simple topological sort
            return list(nodes.keys())
    
    @staticmethod
    def identify_parallel_opportunities(nodes: Dict[str, DAGNode]) -> List[Set[str]]:
        """
        Identify opportunities for parallel execution.
        
        Args:
            nodes: DAG nodes
            
        Returns:
            List[Set[str]]: Groups of nodes that can be executed in parallel
        """
        try:
            # Build NetworkX graph
            G = nx.DiGraph()
            
            for node_id, node in nodes.items():
                G.add_node(node_id)
                
                for dep in node.dependencies:
                    G.add_edge(dep, node_id)
            
            # Find levels using topological sort
            levels = {}
            for node_id in nx.topological_sort(G):
                if not G.pred[node_id]:
                    levels[node_id] = 0
                else:
                    levels[node_id] = max(levels[pred] for pred in G.pred[node_id]) + 1
            
            # Group nodes by level
            level_groups = {}
            for node_id, level in levels.items():
                if level not in level_groups:
                    level_groups[level] = set()
                level_groups[level].add(node_id)
            
            return list(level_groups.values())
            
        except Exception as e:
            logging.error(f"Error identifying parallel opportunities: {str(e)}")
            return [set(nodes.keys())]


class DAGExecutor:
    """
    DAGExecutor provides Directed Acyclic Graph execution capabilities.
    
    Features:
    - Complex dependency graph execution
    - Parallel execution optimization
    - Critical path analysis
    - Visual DAG representation
    - Performance monitoring and metrics
    """
    
    def __init__(self, task_executors: Dict[str, TaskExecutor],
                 max_parallel_nodes: int = 10):
        """
        Initialize DAGExecutor.
        
        Args:
            task_executors: Dictionary of task executors
            max_parallel_nodes: Maximum parallel node execution
        """
        self.task_executors = task_executors
        self.max_parallel_nodes = max_parallel_nodes
        
        # Execution state
        self.executions: Dict[str, DAGExecution] = {}
        self.running_tasks: Dict[str, asyncio.Task] = {}
        
        # Logging
        self.logger = logging.getLogger(__name__)
        
        # Statistics
        self.stats = {
            'dags_executed': 0,
            'dags_completed': 0,
            'dags_failed': 0,
            'nodes_executed': 0,
            'nodes_failed': 0,
            'total_execution_time': 0.0,
            'parallel_efficiency': 0.0
        }
    
    async def execute_dag(self, dag_id: str, nodes: Dict[str, DAGNode],
                         execution_context: Optional[Dict[str, Any]] = None) -> str:
        """
        Execute a DAG.
        
        Args:
            dag_id: DAG identifier
            nodes: DAG nodes
            execution_context: Execution context
            
        Returns:
            str: Execution ID
        """
        execution_id = f"dag_exec_{datetime.now().timestamp()}"
        
        # Create DAG execution
        execution = DAGExecution(
            dag_id=dag_id,
            execution_id=execution_id,
            nodes=nodes.copy(),
            start_time=datetime.now(),
            max_parallel_nodes=self.max_parallel_nodes,
            execution_context=execution_context or {}
        )
        
        self.executions[execution_id] = execution
        self.stats['dags_executed'] += 1
        
        # Optimize execution order
        optimized_order = DAGOptimizer.optimize_execution_order(nodes)
        
        # Start execution
        execution_task = asyncio.create_task(
            self._execute_dag(execution, optimized_order)
        )
        self.running_tasks[execution_id] = execution_task
        
        self.logger.info(f"Started DAG execution: {execution_id}")
        
        return execution_id
    
    async def _execute_dag(self, execution: DAGExecution, 
                          execution_order: List[str]):
        """
        Execute DAG with optimized order.
        
        Args:
            execution: DAG execution instance
            execution_order: Optimized execution order
        """
        try:
            execution.status = NodeStatus.RUNNING
            
            # Execute nodes in order with parallelism
            semaphore = asyncio.Semaphore(execution.max_parallel_nodes)
            
            async def execute_node(node_id: str):
                async with semaphore:
                    return await self._execute_node(execution, node_id)
            
            # Continue execution until all nodes are processed
            while not execution.is_complete():
                # Get ready nodes
                ready_nodes = execution.get_ready_nodes()
                
                if not ready_nodes:
                    # Check if we're stuck (circular dependency or failed dependencies)
                    if execution.running_nodes:
                        # Wait for running nodes to complete
                        await asyncio.sleep(0.1)
                        continue
                    else:
                        # No nodes ready and none running - likely a dependency issue
                        break
                
                # Execute ready nodes in parallel
                tasks = [execute_node(node_id) for node_id in ready_nodes]
                
                # Wait for at least one task to complete
                done, pending = await asyncio.wait(
                    tasks, 
                    return_when=asyncio.FIRST_COMPLETED
                )
                
                # Cancel pending tasks (they'll be rescheduled)
                for task in pending:
                    task.cancel()
                
                # Process completed tasks
                for task in done:
                    try:
                        node_id = await task
                        if node_id:
                            execution.completed_nodes.add(node_id)
                    except Exception as e:
                        self.logger.error(f"Error in node execution: {str(e)}")
            
            # Determine final status
            if execution.failed_nodes:
                execution.status = NodeStatus.FAILED
                self.stats['dags_failed'] += 1
            else:
                execution.status = NodeStatus.COMPLETED
                self.stats['dags_completed'] += 1
            
        except Exception as e:
            execution.status = NodeStatus.FAILED
            self.logger.error(f"DAG execution failed: {execution.execution_id}, Error: {str(e)}")
            self.stats['dags_failed'] += 1
        
        finally:
            execution.end_time = datetime.now()
            execution.metrics['total_duration'] = (
                execution.end_time - execution.start_time
            ).total_seconds()
            
            # Update statistics
            self.stats['total_execution_time'] += execution.metrics['total_duration']
            self.stats['nodes_executed'] += len(execution.completed_nodes)
            self.stats['nodes_failed'] += len(execution.failed_nodes)
            
            # Calculate parallel efficiency
            self._calculate_parallel_efficiency(execution)
            
            # Remove from running tasks
            self.running_tasks.pop(execution.execution_id, None)
            
            self.logger.info(f"DAG execution completed: {execution.execution_id}, "
                           f"Status: {execution.status.value}")
    
    async def _execute_node(self, execution: DAGExecution, 
                          node_id: str) -> Optional[str]:
        """
        Execute a single DAG node.
        
        Args:
            execution: DAG execution instance
            node_id: Node ID to execute
            
        Returns:
            Optional[str]: Node ID if successful, None if failed
        """
        node = execution.nodes[node_id]
        
        if node.status in [NodeStatus.COMPLETED, NodeStatus.FAILED]:
            return node_id if node.status == NodeStatus.COMPLETED else None
        
        try:
            # Update node status
            node.status = NodeStatus.RUNNING
            node.start_time = datetime.now()
            execution.running_nodes.add(node_id)
            
            # Get task executor
            executor = self.task_executors.get(node.task.task_type)
            if not executor:
                raise Exception(f"No executor found for task type: {node.task.task_type}")
            
            # Prepare execution context
            context = {
                **execution.execution_context,
                'dag_execution_id': execution.execution_id,
                'node_id': node_id,
                'node_dependencies': list(node.dependencies),
                'retry_count': node.retry_count
            }
            
            # Execute task
            if node.task.timeout_seconds:
                result = await asyncio.wait_for(
                    executor.execute(node.task, context),
                    timeout=node.task.timeout_seconds
                )
            else:
                result = await executor.execute(node.task, context)
            
            # Update node with result
            node.status = NodeStatus.COMPLETED
            node.end_time = datetime.now()
            node.result = result
            
            self.logger.debug(f"Node {node_id} completed successfully")
            
            return node_id
            
        except Exception as e:
            # Handle node failure
            node.status = NodeStatus.FAILED
            node.end_time = datetime.now()
            node.error = str(e)
            
            execution.failed_nodes.add(node_id)
            
            self.logger.error(f"Node {node_id} failed: {str(e)}")
            
            # Retry logic
            if node.retry_count < node.task.retry_count:
                node.retry_count += 1
                node.status = NodeStatus.PENDING
                node.start_time = None
                node.end_time = None
                node.error = None
                
                # Schedule retry
                await asyncio.sleep(node.task.retry_delay_seconds)
                
                self.logger.info(f"Retrying node {node_id} (attempt {node.retry_count})")
                return await self._execute_node(execution, node_id)
            
            return None
        
        finally:
            execution.running_nodes.discard(node_id)
    
    def _calculate_parallel_efficiency(self, execution: DAGExecution):
        """Calculate parallel execution efficiency."""
        try:
            if not execution.nodes:
                return
            
            # Calculate total sequential time
            total_sequential_time = sum(
                node.duration() or 0 for node in execution.nodes.values()
            )
            
            # Calculate actual execution time
            actual_time = execution.metrics['total_duration']
            
            # Calculate efficiency
            if total_sequential_time > 0:
                efficiency = min(total_sequential_time / actual_time, 
                               execution.max_parallel_nodes) / execution.max_parallel_nodes
                execution.metrics['parallel_efficiency'] = efficiency
                
                # Update global stats
                self.stats['parallel_efficiency'] = (
                    (self.stats['parallel_efficiency'] * (self.stats['dags_executed'] - 1) + 
                     efficiency) / self.stats['dags_executed']
                )
            
        except Exception as e:
            self.logger.error(f"Error calculating parallel efficiency: {str(e)}")
    
    async def get_execution_status(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """
        Get status of a DAG execution.
        
        Args:
            execution_id: Execution ID
            
        Returns:
            Optional[Dict[str, Any]]: Execution status or None if not found
        """
        execution = self.executions.get(execution_id)
        if not execution:
            return None
        
        # Calculate node statistics
        node_stats = {
            'total': len(execution.nodes),
            'pending': sum(1 for n in execution.nodes.values() if n.status == NodeStatus.PENDING),
            'ready': sum(1 for n in execution.nodes.values() if n.status == NodeStatus.READY),
            'running': sum(1 for n in execution.nodes.values() if n.status == NodeStatus.RUNNING),
            'completed': len(execution.completed_nodes),
            'failed': len(execution.failed_nodes)
        }
        
        # Get critical path
        critical_path = execution.get_critical_path()
        
        return {
            'execution_id': execution_id,
            'dag_id': execution.dag_id,
            'status': execution.status.value,
            'start_time': execution.start_time.isoformat(),
            'end_time': execution.end_time.isoformat() if execution.end_time else None,
            'node_stats': node_stats,
            'critical_path': critical_path,
            'metrics': execution.metrics
        }
    
    async def cancel_execution(self, execution_id: str) -> bool:
        """
        Cancel a DAG execution.
        
        Args:
            execution_id: Execution ID
            
        Returns:
            bool: True if cancelled successfully
        """
        execution = self.executions.get(execution_id)
        if not execution:
            return False
        
        if execution.status in [NodeStatus.COMPLETED, NodeStatus.FAILED, NodeStatus.CANCELLED]:
            return False
        
        # Cancel execution task
        if execution_id in self.running_tasks:
            self.running_tasks[execution_id].cancel()
            del self.running_tasks[execution_id]
        
        # Update status
        execution.status = NodeStatus.CANCELLED
        execution.end_time = datetime.now()
        
        # Cancel running nodes
        for node_id in execution.running_nodes:
            node = execution.nodes[node_id]
            node.status = NodeStatus.CANCELLED
            node.end_time = datetime.now()
        
        self.logger.info(f"Cancelled DAG execution: {execution_id}")
        
        return True
    
    def visualize_dag(self, execution_id: str) -> Optional[str]:
        """
        Generate a visual representation of the DAG.
        
        Args:
            execution_id: Execution ID
            
        Returns:
            Optional[str]: Base64 encoded image or None if not found
        """
        execution = self.executions.get(execution_id)
        if not execution:
            return None
        
        try:
            # Build NetworkX graph
            G = nx.DiGraph()
            
            for node_id, node in execution.nodes.items():
                # Color based on status
                color_map = {
                    NodeStatus.PENDING: 'gray',
                    NodeStatus.READY: 'lightblue',
                    NodeStatus.RUNNING: 'yellow',
                    NodeStatus.COMPLETED: 'green',
                    NodeStatus.FAILED: 'red',
                    NodeStatus.SKIPPED: 'orange',
                    NodeStatus.CANCELLED: 'purple'
                }
                
                G.add_node(
                    node_id, 
                    color=color_map.get(node.status, 'gray'),
                    label=f"{node_id}\n{node.status.value}"
                )
                
                for dep in node.dependencies:
                    G.add_edge(dep, node_id)
            
            # Create visualization
            plt.figure(figsize=(12, 8))
            pos = nx.spring_layout(G)
            
            # Draw nodes with colors
            node_colors = [G.nodes[n]['color'] for n in G.nodes()]
            nx.draw_networkx_nodes(G, pos, node_color=node_colors, 
                               node_size=1000, alpha=0.8)
            
            # Draw edges
            nx.draw_networkx_edges(G, pos, edge_color='black', 
                               arrows=True, arrowsize=20)
            
            # Draw labels
            nx.draw_networkx_labels(G, pos, font_size=8)
            
            plt.title(f"DAG Execution: {execution_id}")
            plt.axis('off')
            
            # Convert to base64
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
            buffer.seek(0)
            
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            plt.close()
            
            return image_base64
            
        except Exception as e:
            self.logger.error(f"Error visualizing DAG: {str(e)}")
            return None
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get DAG executor statistics.
        
        Returns:
            Dict[str, Any]: Statistics dictionary
        """
        return {
            **self.stats,
            'active_executions': len(self.running_tasks),
            'total_executions': len(self.executions),
            'success_rate': (
                self.stats['dags_completed'] / 
                max(self.stats['dags_executed'], 1)
            ),
            'average_execution_time': (
                self.stats['total_execution_time'] / 
                max(self.stats['dags_executed'], 1)
            )
        }
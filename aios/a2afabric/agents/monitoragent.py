"""
A2A Fabric MonitorAgent Implementation

MonitorAgent is responsible for monitoring and metrics collection in A2A Fabric system.
It tracks system performance, agent health, and provides observability.
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import json
import uuid
import psutil

from ..core.agentbase import Agent, AgentMetadata, AgentConfig
from ..core.a2abus import Event


class MetricType(Enum):
    """Types of metrics collected."""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMER = "timer"


class AlertLevel(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class Metric:
    """Represents a metric data point."""
    name: str
    value: float
    metric_type: MetricType
    timestamp: datetime
    labels: Dict[str, str] = field(default_factory=dict)
    unit: Optional[str] = None
    description: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert metric to dictionary."""
        return {
            'name': self.name,
            'value': self.value,
            'type': self.metric_type.value,
            'timestamp': self.timestamp.isoformat(),
            'labels': self.labels,
            'unit': self.unit,
            'description': self.description
        }


@dataclass
class Alert:
    """Represents an alert."""
    alert_id: str
    level: AlertLevel
    message: str
    source: str
    timestamp: datetime
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert alert to dictionary."""
        return {
            'alert_id': self.alert_id,
            'level': self.level.value,
            'message': self.message,
            'source': self.source,
            'timestamp': self.timestamp.isoformat(),
            'resolved': self.resolved,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'metadata': self.metadata
        }


@dataclass
class HealthCheck:
    """Represents a health check result."""
    component: str
    status: str  # healthy, unhealthy, degraded
    message: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    metrics: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert health check to dictionary."""
        return {
            'component': self.component,
            'status': self.status,
            'message': self.message,
            'timestamp': self.timestamp.isoformat(),
            'metrics': self.metrics
        }


class MonitorAgent(Agent):
    """
    MonitorAgent for system monitoring and metrics collection.
    
    Features:
    - System resource monitoring
    - Agent health checking
    - Metrics collection and aggregation
    - Alert generation and management
    - Performance analysis
    """
    
    def __init__(self, name: str = "monitor", bus=None, 
                 config: Optional[AgentConfig] = None):
        """
        Initialize MonitorAgent.
        
        Args:
            name: Agent name
            bus: EventBus instance
            config: Agent configuration
        """
        metadata = AgentMetadata(
            name=name,
            version="1.0.0",
            description="Monitoring and metrics agent for A2A Fabric",
            capabilities=[
                "system_monitoring",
                "agent_health_checking",
                "metrics_collection",
                "alert_generation",
                "performance_analysis"
            ],
            dependencies=[],
            tags={
                "type": "monitor",
                "category": "observability"
            }
        )
        
        super().__init__(name, bus, metadata, config)
        
        # Monitoring state
        self.metrics: Dict[str, List[Metric]] = {}
        self.alerts: Dict[str, Alert] = {}
        self.health_checks: Dict[str, HealthCheck] = {}
        
        # Monitoring configuration
        self.monitoring_interval = 30.0  # seconds
        self.health_check_interval = 60.0  # seconds
        self.metrics_retention_hours = 24
        self.alert_retention_hours = 168  # 1 week
        
        # System metrics
        self.system_metrics = {
            'cpu_percent': 0.0,
            'memory_percent': 0.0,
            'disk_usage_percent': 0.0,
            'network_bytes_sent': 0,
            'network_bytes_recv': 0,
            'process_count': 0
        }
        
        # Alert thresholds
        self.alert_thresholds = {
            'cpu_percent': 80.0,
            'memory_percent': 85.0,
            'disk_usage_percent': 90.0,
            'agent_response_time': 5.0,  # seconds
            'error_rate': 0.05  # 5%
        }
        
        # Background tasks
        self.monitoring_task: Optional[asyncio.Task] = None
        self.health_check_task: Optional[asyncio.Task] = None
        self.cleanup_task: Optional[asyncio.Task] = None
        
        # Statistics
        self.monitoring_stats = {
            'metrics_collected': 0,
            'alerts_generated': 0,
            'health_checks_performed': 0,
            'average_response_time': 0.0,
            'uptime_seconds': 0.0
        }
    
    async def on_initialize(self):
        """Initialize monitor-specific components."""
        # Subscribe to monitoring-related events
        await self.bus.subscribe("monitoring_request", self._handle_monitoring_request)
        await self.bus.subscribe("health_check_request", self._handle_health_check_request)
        await self.bus.subscribe("metrics_request", self._handle_metrics_request)
        await self.bus.subscribe("alert_request", self._handle_alert_request)
        
        # Start background monitoring
        await self._start_monitoring()
        
        self.logger.info("MonitorAgent initialized")
    
    async def on_shutdown(self):
        """Shutdown monitor-specific components."""
        # Stop background tasks
        await self._stop_monitoring()
        
        self.logger.info("MonitorAgent shutdown complete")
    
    async def onevent(self, event: Event):
        """
        Handle incoming events.
        
        Args:
            event: Event to handle
        """
        try:
            if event.topic == self.name:
                await self._handle_monitor_event(event)
            else:
                self.logger.debug(f"Received event on topic {event.topic}")
                
        except Exception as e:
            self.logger.error(f"Error handling event {event.event_id}: {str(e)}")
    
    async def _start_monitoring(self):
        """Start background monitoring tasks."""
        # System monitoring task
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        
        # Health check task
        self.health_check_task = asyncio.create_task(self._health_check_loop())
        
        # Cleanup task
        self.cleanup_task = asyncio.create_task(self._cleanup_loop())
        
        self.logger.info("Started background monitoring tasks")
    
    async def _stop_monitoring(self):
        """Stop background monitoring tasks."""
        # Cancel background tasks
        tasks = [
            self.monitoring_task,
            self.health_check_task,
            self.cleanup_task
        ]
        
        for task in tasks:
            if task and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        
        self.logger.info("Stopped background monitoring tasks")
    
    async def _monitoring_loop(self):
        """Main monitoring loop for system metrics."""
        while self.state.value in ['ready', 'busy']:
            try:
                await self._collect_system_metrics()
                await self._check_alerts()
                await asyncio.sleep(self.monitoring_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {str(e)}")
                await asyncio.sleep(5.0)
    
    async def _health_check_loop(self):
        """Main health check loop."""
        while self.state.value in ['ready', 'busy']:
            try:
                await self._perform_health_checks()
                await asyncio.sleep(self.health_check_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in health check loop: {str(e)}")
                await asyncio.sleep(10.0)
    
    async def _cleanup_loop(self):
        """Cleanup loop for old data."""
        while self.state.value in ['ready', 'busy']:
            try:
                await self._cleanup_old_data()
                # Run cleanup every hour
                await asyncio.sleep(3600.0)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in cleanup loop: {str(e)}")
                await asyncio.sleep(300.0)
    
    async def _collect_system_metrics(self):
        """Collect system-level metrics."""
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            self.system_metrics['cpu_percent'] = cpu_percent
            
            # Memory metrics
            memory = psutil.virtual_memory()
            self.system_metrics['memory_percent'] = memory.percent
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            self.system_metrics['disk_usage_percent'] = (
                disk.used / disk.total * 100
            )
            
            # Network metrics
            network = psutil.net_io_counters()
            self.system_metrics['network_bytes_sent'] = network.bytes_sent
            self.system_metrics['network_bytes_recv'] = network.bytes_recv
            
            # Process metrics
            self.system_metrics['process_count'] = len(psutil.pids())
            
            # Store metrics
            timestamp = datetime.now()
            
            for metric_name, value in self.system_metrics.items():
                metric = Metric(
                    name=f"system_{metric_name}",
                    value=value,
                    metric_type=MetricType.GAUGE,
                    timestamp=timestamp,
                    labels={'source': 'system'},
                    unit='percent' if 'percent' in metric_name else 'count'
                )
                
                await self._store_metric(metric)
            
            self.monitoring_stats['metrics_collected'] += len(self.system_metrics)
            
        except Exception as e:
            self.logger.error(f"Error collecting system metrics: {str(e)}")
    
    async def _perform_health_checks(self):
        """Perform health checks on various components."""
        try:
            # System health check
            system_health = await self._check_system_health()
            self.health_checks['system'] = system_health
            
            # Event bus health check
            if self.bus:
                bus_health = await self._check_event_bus_health()
                self.health_checks['event_bus'] = bus_health
            
            # Agent health checks
            agent_health = await self._check_agents_health()
            self.health_checks['agents'] = agent_health
            
            self.monitoring_stats['health_checks_performed'] += 1
            
            # Emit health check results
            await self.emit("health_check_results", {
                'health_checks': {
                    name: check.to_dict() 
                    for name, check in self.health_checks.items()
                },
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            self.logger.error(f"Error performing health checks: {str(e)}")
    
    async def _check_system_health(self) -> HealthCheck:
        """Check system health."""
        try:
            # Check CPU usage
            cpu_status = "healthy"
            if self.system_metrics['cpu_percent'] > 90:
                cpu_status = "unhealthy"
            elif self.system_metrics['cpu_percent'] > 70:
                cpu_status = "degraded"
            
            # Check memory usage
            memory_status = "healthy"
            if self.system_metrics['memory_percent'] > 90:
                memory_status = "unhealthy"
            elif self.system_metrics['memory_percent'] > 80:
                memory_status = "degraded"
            
            # Check disk usage
            disk_status = "healthy"
            if self.system_metrics['disk_usage_percent'] > 95:
                disk_status = "unhealthy"
            elif self.system_metrics['disk_usage_percent'] > 85:
                disk_status = "degraded"
            
            # Overall status
            if any(status == "unhealthy" for status in [cpu_status, memory_status, disk_status]):
                overall_status = "unhealthy"
            elif any(status == "degraded" for status in [cpu_status, memory_status, disk_status]):
                overall_status = "degraded"
            else:
                overall_status = "healthy"
            
            return HealthCheck(
                component="system",
                status=overall_status,
                message=f"System status: {overall_status}",
                metrics={
                    'cpu_percent': self.system_metrics['cpu_percent'],
                    'memory_percent': self.system_metrics['memory_percent'],
                    'disk_usage_percent': self.system_metrics['disk_usage_percent']
                }
            )
            
        except Exception as e:
            return HealthCheck(
                component="system",
                status="unhealthy",
                message=f"Health check failed: {str(e)}"
            )
    
    async def _check_event_bus_health(self) -> HealthCheck:
        """Check event bus health."""
        try:
            # Test event bus by sending a ping event
            start_time = time.time()
            
            await self.emit("monitor_ping", {
                'timestamp': datetime.now().isoformat(),
                'source': self.name
            })
            
            response_time = time.time() - start_time
            
            # Check response time
            if response_time > self.alert_thresholds['agent_response_time']:
                status = "degraded"
                message = f"Event bus response time: {response_time:.2f}s (threshold: {self.alert_thresholds['agent_response_time']}s)"
            else:
                status = "healthy"
                message = f"Event bus response time: {response_time:.2f}s"
            
            return HealthCheck(
                component="event_bus",
                status=status,
                message=message,
                metrics={'response_time': response_time}
            )
            
        except Exception as e:
            return HealthCheck(
                component="event_bus",
                status="unhealthy",
                message=f"Event bus health check failed: {str(e)}"
            )
    
    async def _check_agents_health(self) -> HealthCheck:
        """Check health of other agents."""
        try:
            # This would typically check other agents
            # For now, we'll simulate a basic check
            return HealthCheck(
                component="agents",
                status="healthy",
                message="Agent health checks not implemented",
                metrics={'agent_count': 0}
            )
            
        except Exception as e:
            return HealthCheck(
                component="agents",
                status="unhealthy",
                message=f"Agent health check failed: {str(e)}"
            )
    
    async def _check_alerts(self):
        """Check for alert conditions."""
        try:
            # CPU alert
            if self.system_metrics['cpu_percent'] > self.alert_thresholds['cpu_percent']:
                await self._create_alert(
                    level=AlertLevel.WARNING,
                    message=f"High CPU usage: {self.system_metrics['cpu_percent']:.1f}%",
                    source="system_monitor",
                    metadata={'metric': 'cpu_percent', 'value': self.system_metrics['cpu_percent']}
                )
            
            # Memory alert
            if self.system_metrics['memory_percent'] > self.alert_thresholds['memory_percent']:
                await self._create_alert(
                    level=AlertLevel.WARNING,
                    message=f"High memory usage: {self.system_metrics['memory_percent']:.1f}%",
                    source="system_monitor",
                    metadata={'metric': 'memory_percent', 'value': self.system_metrics['memory_percent']}
                )
            
            # Disk alert
            if self.system_metrics['disk_usage_percent'] > self.alert_thresholds['disk_usage_percent']:
                await self._create_alert(
                    level=AlertLevel.ERROR,
                    message=f"High disk usage: {self.system_metrics['disk_usage_percent']:.1f}%",
                    source="system_monitor",
                    metadata={'metric': 'disk_usage_percent', 'value': self.system_metrics['disk_usage_percent']}
                )
            
        except Exception as e:
            self.logger.error(f"Error checking alerts: {str(e)}")
    
    async def _create_alert(self, level: AlertLevel, message: str, 
                          source: str, metadata: Optional[Dict[str, Any]] = None):
        """
        Create and store an alert.
        
        Args:
            level: Alert level
            message: Alert message
            source: Alert source
            metadata: Additional metadata
        """
        alert_id = str(uuid.uuid4())
        
        alert = Alert(
            alert_id=alert_id,
            level=level,
            message=message,
            source=source,
            timestamp=datetime.now(),
            metadata=metadata or {}
        )
        
        self.alerts[alert_id] = alert
        self.monitoring_stats['alerts_generated'] += 1
        
        # Emit alert event
        await self.emit("alert", alert.to_dict())
        
        self.logger.warning(f"Alert generated: {level.value} - {message}")
    
    async def _store_metric(self, metric: Metric):
        """
        Store a metric.
        
        Args:
            metric: Metric to store
        """
        if metric.name not in self.metrics:
            self.metrics[metric.name] = []
        
        self.metrics[metric.name].append(metric)
        
        # Limit metrics in memory
        max_metrics = 1000
        if len(self.metrics[metric.name]) > max_metrics:
            self.metrics[metric.name] = self.metrics[metric.name][-max_metrics:]
    
    async def _cleanup_old_data(self):
        """Clean up old metrics and alerts."""
        try:
            cutoff_time = datetime.now() - timedelta(hours=self.metrics_retention_hours)
            
            # Clean up old metrics
            for metric_name in self.metrics:
                self.metrics[metric_name] = [
                    metric for metric in self.metrics[metric_name]
                    if metric.timestamp > cutoff_time
                ]
            
            # Clean up old alerts
            alert_cutoff_time = datetime.now() - timedelta(hours=self.alert_retention_hours)
            old_alerts = [
                alert_id for alert_id, alert in self.alerts.items()
                if alert.timestamp < alert_cutoff_time
            ]
            
            for alert_id in old_alerts:
                del self.alerts[alert_id]
            
            if old_alerts:
                self.logger.info(f"Cleaned up {len(old_alerts)} old alerts")
            
        except Exception as e:
            self.logger.error(f"Error cleaning up old data: {str(e)}")
    
    async def _handle_monitor_event(self, event: Event):
        """Handle monitor-specific events."""
        event_type = event.payload.get('type')
        
        if event_type == 'get_system_metrics':
            await self._send_system_metrics(event.payload.get('request_id'))
        elif event_type == 'get_health_status':
            await self._send_health_status(event.payload.get('request_id'))
        elif event_type == 'get_alerts':
            await self._send_alerts(event.payload.get('request_id'))
    
    async def _handle_monitoring_request(self, event: Event):
        """Handle external monitoring requests."""
        request_type = event.payload.get('type')
        
        if request_type == 'system_metrics':
            await self._send_system_metrics(event.payload.get('request_id'))
        elif request_type == 'health_status':
            await self._send_health_status(event.payload.get('request_id'))
        elif request_type == 'alerts':
            await self._send_alerts(event.payload.get('request_id'))
        elif request_type == 'metrics':
            await self._send_metrics(event.payload.get('request_id'), event.payload.get('metric_name'))
    
    async def _handle_health_check_request(self, event: Event):
        """Handle health check requests."""
        component = event.payload.get('component')
        
        if component and component in self.health_checks:
            health_check = self.health_checks[component]
        else:
            # Perform fresh health check
            if component == 'system':
                health_check = await self._check_system_health()
            elif component == 'event_bus':
                health_check = await self._check_event_bus_health()
            elif component == 'agents':
                health_check = await self._check_agents_health()
            else:
                health_check = HealthCheck(
                    component=component or 'unknown',
                    status='unknown',
                    message=f'Unknown component: {component}'
                )
        
        await self.emit("health_check_response", {
            'health_check': health_check.to_dict(),
            'request_id': event.payload.get('request_id')
        })
    
    async def _handle_metrics_request(self, event: Event):
        """Handle metrics requests."""
        metric_name = event.payload.get('metric_name')
        await self._send_metrics(event.payload.get('request_id'), metric_name)
    
    async def _handle_alert_request(self, event: Event):
        """Handle alert requests."""
        request_type = event.payload.get('type')
        
        if request_type == 'create_alert':
            await self._create_alert_from_event(event)
        elif request_type == 'resolve_alert':
            await self._resolve_alert_from_event(event)
        elif request_type == 'get_alerts':
            await self._send_alerts(event.payload.get('request_id'))
    
    async def _create_alert_from_event(self, event: Event):
        """Create alert from event."""
        level_str = event.payload.get('level')
        if level_str:
            try:
                level = AlertLevel(level_str)
            except ValueError:
                level = AlertLevel.INFO
        else:
            level = AlertLevel.INFO
        
        await self._create_alert(
            level=level,
            message=event.payload.get('message', 'Alert from event'),
            source=event.payload.get('source', 'event'),
            metadata=event.payload.get('metadata')
        )
    
    async def _resolve_alert_from_event(self, event: Event):
        """Resolve alert from event."""
        alert_id = event.payload.get('alert_id')
        if alert_id and alert_id in self.alerts:
            alert = self.alerts[alert_id]
            alert.resolved = True
            alert.resolved_at = datetime.now()
            
            # Emit alert resolved event
            await self.emit("alert_resolved", {
                'alert_id': alert_id,
                'resolved_at': alert.resolved_at.isoformat()
            })
            
            self.logger.info(f"Resolved alert: {alert_id}")
    
    async def _send_system_metrics(self, request_id: Optional[str]):
        """Send current system metrics."""
        await self.emit("monitoring_response", {
            'type': 'system_metrics',
            'metrics': self.system_metrics.copy(),
            'timestamp': datetime.now().isoformat(),
            'request_id': request_id
        })
    
    async def _send_health_status(self, request_id: Optional[str]):
        """Send current health status."""
        health_status = {
            name: check.to_dict() 
            for name, check in self.health_checks.items()
        }
        
        await self.emit("monitoring_response", {
            'type': 'health_status',
            'health_status': health_status,
            'timestamp': datetime.now().isoformat(),
            'request_id': request_id
        })
    
    async def _send_alerts(self, request_id: Optional[str]):
        """Send current alerts."""
        alerts_data = {
            alert_id: alert.to_dict() 
            for alert_id, alert in self.alerts.items()
        }
        
        await self.emit("monitoring_response", {
            'type': 'alerts',
            'alerts': alerts_data,
            'timestamp': datetime.now().isoformat(),
            'request_id': request_id
        })
    
    async def _send_metrics(self, request_id: Optional[str], metric_name: Optional[str]):
        """Send metrics data."""
        if metric_name and metric_name in self.metrics:
            metrics_data = {
                metric_name: [metric.to_dict() for metric in self.metrics[metric_name]]
            }
        else:
            metrics_data = {
                name: [metric.to_dict() for metric in metrics]
                for name, metrics in self.metrics.items()
            }
        
        await self.emit("monitoring_response", {
            'type': 'metrics',
            'metrics': metrics_data,
            'timestamp': datetime.now().isoformat(),
            'request_id': request_id
        })
    
    def get_monitoring_stats(self) -> Dict[str, Any]:
        """
        Get monitoring statistics.
        
        Returns:
            Dict[str, Any]: Monitoring statistics
        """
        # Calculate uptime
        if hasattr(self, 'start_time'):
            uptime = (datetime.now() - self.start_time).total_seconds()
            self.monitoring_stats['uptime_seconds'] = uptime
        
        return {
            **self.monitoring_stats,
            'active_metrics': len(self.metrics),
            'total_metrics_points': sum(len(metrics) for metrics in self.metrics.values()),
            'active_alerts': len(self.alerts),
            'unresolved_alerts': sum(1 for alert in self.alerts.values() if not alert.resolved),
            'health_checks': len(self.health_checks),
            'monitoring_interval': self.monitoring_interval,
            'health_check_interval': self.health_check_interval
        }
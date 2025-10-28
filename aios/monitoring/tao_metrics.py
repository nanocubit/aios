"""
TAO Metrics

Метрики для мониторинга TAO Toolkit в AIOS.
"""

from typing import Dict, Any, Optional
import time
import logging
from datetime import datetime
from dataclasses import dataclass

try:
    from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, generate_latest
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    logging.warning("Prometheus client not available. Metrics will be logged only.")

logger = logging.getLogger(__name__)

@dataclass
class TAOTaskMetrics:
    """Метрики задачи TAO"""
    task_id: str
    task_type: str
    model_architecture: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration: Optional[float] = None
    status: str = "running"
    accuracy: Optional[float] = None
    gpu_utilization: Optional[float] = None
    memory_usage: Optional[float] = None
    model_size_before: Optional[int] = None
    model_size_after: Optional[int] = None

class TAOMetrics:
    """
    Метрики для мониторинга TAO Toolkit в AIOS
    """
    
    def __init__(self, registry=None):
        self.registry = registry or CollectorRegistry() if PROMETHEUS_AVAILABLE else None
        self.task_metrics: Dict[str, TAOTaskMetrics] = {}
        
        if PROMETHEUS_AVAILABLE:
            self._setup_prometheus_metrics()
        else:
            logger.info("Prometheus metrics disabled. Using logging fallback.")
    
    def _setup_prometheus_metrics(self):
        """Настройка Prometheus метрик"""
        
        # Метрики обучения
        self.training_requests = Counter(
            'tao_training_requests_total',
            'Total training requests',
            ['model_architecture', 'status'],
            registry=self.registry
        )
        
        self.training_duration = Histogram(
            'tao_training_duration_seconds',
            'Training duration distribution',
            ['model_architecture'],
            buckets=[300, 600, 1800, 3600, 7200, 14400, 28800],  # 5min to 8 hours
            registry=self.registry
        )
        
        self.model_accuracy = Gauge(
            'tao_model_accuracy',
            'Model accuracy after training',
            ['model_architecture', 'dataset'],
            registry=self.registry
        )
        
        self.training_loss = Gauge(
            'tao_training_loss',
            'Current training loss',
            ['model_architecture', 'epoch'],
            registry=self.registry
        )
        
        # Метрики оптимизации
        self.optimization_requests = Counter(
            'tao_optimization_requests_total',
            'Total optimization requests',
            ['model_architecture', 'optimization_method', 'status'],
            registry=self.registry
        )
        
        self.model_size_reduction = Gauge(
            'tao_model_size_reduction_ratio',
            'Model size reduction after optimization',
            ['model_architecture', 'optimization_method'],
            registry=self.registry
        )
        
        self.inference_speedup = Gauge(
            'tao_inference_speedup_ratio', 
            'Inference speedup after optimization',
            ['model_architecture', 'target_device', 'optimization_method'],
            registry=self.registry
        )
        
        # Метрики экспорта
        self.export_requests = Counter(
            'tao_export_requests_total',
            'Total export requests',
            ['model_architecture', 'export_format', 'target_device', 'status'],
            registry=self.registry
        )
        
        self.export_duration = Histogram(
            'tao_export_duration_seconds',
            'Export duration distribution',
            ['model_architecture', 'export_format', 'target_device'],
            buckets=[60, 300, 600, 1800, 3600],  # 1min to 1 hour
            registry=self.registry
        )
        
        # Системные метрики
        self.gpu_utilization = Gauge(
            'tao_gpu_utilization_percent',
            'GPU utilization during TAO operations',
            ['gpu_id', 'operation_type', 'task_id'],
            registry=self.registry
        )
        
        self.memory_usage = Gauge(
            'tao_memory_usage_bytes',
            'Memory usage during TAO operations',
            ['operation_type', 'task_id'],
            registry=self.registry
        )
        
        self.active_tasks = Gauge(
            'tao_active_tasks',
            'Number of active TAO tasks',
            ['task_type'],
            registry=self.registry
        )
        
        self.task_queue_size = Gauge(
            'tao_task_queue_size',
            'Number of tasks in queue',
            registry=self.registry
        )
        
        # Метрики производительности
        self.inference_latency = Histogram(
            'tao_inference_latency_seconds',
            'Model inference latency',
            ['model_architecture', 'target_device', 'batch_size'],
            buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5],
            registry=self.registry
        )
        
        self.throughput = Gauge(
            'tao_inference_throughput_fps',
            'Model inference throughput in frames per second',
            ['model_architecture', 'target_device', 'batch_size'],
            registry=self.registry
        )
        
        # Метрики ошибок
        self.error_counter = Counter(
            'tao_errors_total',
            'Total number of errors',
            ['error_type', 'operation_type', 'model_architecture'],
            registry=self.registry
        )
        
        # Метрики workflow
        self.workflow_duration = Histogram(
            'tao_workflow_duration_seconds',
            'MLOps workflow duration',
            ['workflow_type'],
            buckets=[600, 1800, 3600, 7200, 14400, 28800, 43200],  # 10min to 12 hours
            registry=self.registry
        )
        
        self.workflow_success_rate = Gauge(
            'tao_workflow_success_rate',
            'MLOps workflow success rate',
            ['workflow_type'],
            registry=self.registry
        )
        
        logger.info("Prometheus metrics initialized for TAO Toolkit")
    
    def record_training_start(self, task_id: str, model_architecture: str):
        """Запись начала обучения"""
        
        if PROMETHEUS_AVAILABLE:
            self.training_requests.labels(
                model_architecture=model_architecture,
                status='started'
            ).inc()
            
            self.active_tasks.labels(task_type='training').inc()
        
        # Сохранение метрик задачи
        self.task_metrics[task_id] = TAOTaskMetrics(
            task_id=task_id,
            task_type="training",
            model_architecture=model_architecture,
            started_at=datetime.now()
        )
        
        logger.info(f"Training started for task {task_id}, architecture {model_architecture}")
    
    def record_training_progress(self, task_id: str, epoch: int, loss: float, accuracy: Optional[float] = None):
        """Запись прогресса обучения"""
        
        if PROMETHEUS_AVAILABLE:
            self.training_loss.labels(
                model_architecture=self.task_metrics[task_id].model_architecture,
                epoch=str(epoch)
            ).set(loss)
            
            if accuracy is not None:
                self.model_accuracy.labels(
                    model_architecture=self.task_metrics[task_id].model_architecture,
                    dataset="training"
                ).set(accuracy)
        
        # Обновление метрик задачи
        if task_id in self.task_metrics:
            self.task_metrics[task_id].accuracy = accuracy
        
        logger.debug(f"Training progress for task {task_id}: epoch {epoch}, loss {loss}, accuracy {accuracy}")
    
    def record_training_completion(self, task_id: str, duration: float, accuracy: float, 
                              final_loss: float, model_size: Optional[int] = None):
        """Запись завершения обучения"""
        
        if task_id not in self.task_metrics:
            logger.warning(f"Task {task_id} not found in metrics")
            return
        
        task_metrics = self.task_metrics[task_id]
        model_architecture = task_metrics.model_architecture
        
        if PROMETHEUS_AVAILABLE:
            self.training_requests.labels(
                model_architecture=model_architecture,
                status='completed'
            ).inc()
            
            self.training_duration.labels(
                model_architecture=model_architecture
            ).observe(duration)
            
            self.model_accuracy.labels(
                model_architecture=model_architecture,
                dataset="validation"
            ).set(accuracy)
            
            self.active_tasks.labels(task_type='training').dec()
        
        # Обновление метрик задачи
        task_metrics.completed_at = datetime.now()
        task_metrics.duration = duration
        task_metrics.status = "completed"
        task_metrics.accuracy = accuracy
        task_metrics.model_size_after = model_size
        
        logger.info(f"Training completed for task {task_id}: duration {duration:.1f}s, accuracy {accuracy:.4f}")
    
    def record_training_failure(self, task_id: str, error_type: str, error_message: str):
        """Запись ошибки обучения"""
        
        if task_id not in self.task_metrics:
            logger.warning(f"Task {task_id} not found in metrics")
            return
        
        task_metrics = self.task_metrics[task_id]
        model_architecture = task_metrics.model_architecture
        
        if PROMETHEUS_AVAILABLE:
            self.training_requests.labels(
                model_architecture=model_architecture,
                status='failed'
            ).inc()
            
            self.error_counter.labels(
                error_type=error_type,
                operation_type='training',
                model_architecture=model_architecture
            ).inc()
            
            self.active_tasks.labels(task_type='training').dec()
        
        # Обновление метрик задачи
        task_metrics.completed_at = datetime.now()
        task_metrics.duration = (task_metrics.completed_at - task_metrics.started_at).total_seconds()
        task_metrics.status = "failed"
        
        logger.error(f"Training failed for task {task_id}: {error_type} - {error_message}")
    
    def record_optimization_start(self, task_id: str, model_architecture: str, optimization_method: str):
        """Запись начала оптимизации"""
        
        if PROMETHEUS_AVAILABLE:
            self.optimization_requests.labels(
                model_architecture=model_architecture,
                optimization_method=optimization_method,
                status='started'
            ).inc()
            
            self.active_tasks.labels(task_type='optimization').inc()
        
        logger.info(f"Optimization started for task {task_id}, method {optimization_method}")
    
    def record_optimization_completion(self, task_id: str, model_architecture: str, 
                                  optimization_method: str, size_before: int, size_after: int,
                                  speedup: Optional[float] = None, target_device: Optional[str] = None):
        """Запись завершения оптимизации"""
        
        if PROMETHEUS_AVAILABLE:
            self.optimization_requests.labels(
                model_architecture=model_architecture,
                optimization_method=optimization_method,
                status='completed'
            ).inc()
            
            size_reduction_ratio = (size_before - size_after) / size_before
            self.model_size_reduction.labels(
                model_architecture=model_architecture,
                optimization_method=optimization_method
            ).set(size_reduction_ratio)
            
            if speedup is not None and target_device is not None:
                self.inference_speedup.labels(
                    model_architecture=model_architecture,
                    target_device=target_device,
                    optimization_method=optimization_method
                ).set(speedup)
            
            self.active_tasks.labels(task_type='optimization').dec()
        
        logger.info(f"Optimization completed for task {task_id}: size reduction {((size_before - size_after) / size_before * 100):.1f}%")
    
    def record_export_start(self, task_id: str, model_architecture: str, export_format: str, target_device: str):
        """Запись начала экспорта"""
        
        if PROMETHEUS_AVAILABLE:
            self.export_requests.labels(
                model_architecture=model_architecture,
                export_format=export_format,
                target_device=target_device,
                status='started'
            ).inc()
            
            self.active_tasks.labels(task_type='export').inc()
        
        logger.info(f"Export started for task {task_id}: {model_architecture} -> {export_format} for {target_device}")
    
    def record_export_completion(self, task_id: str, model_architecture: str, 
                             export_format: str, target_device: str, duration: float):
        """Запись завершения экспорта"""
        
        if PROMETHEUS_AVAILABLE:
            self.export_requests.labels(
                model_architecture=model_architecture,
                export_format=export_format,
                target_device=target_device,
                status='completed'
            ).inc()
            
            self.export_duration.labels(
                model_architecture=model_architecture,
                export_format=export_format,
                target_device=target_device
            ).observe(duration)
            
            self.active_tasks.labels(task_type='export').dec()
        
        logger.info(f"Export completed for task {task_id}: {export_format} for {target_device} in {duration:.1f}s")
    
    def record_gpu_utilization(self, task_id: str, gpu_id: int, utilization: float, operation_type: str):
        """Запись утилизации GPU"""
        
        if PROMETHEUS_AVAILABLE:
            self.gpu_utilization.labels(
                gpu_id=str(gpu_id),
                operation_type=operation_type,
                task_id=task_id
            ).set(utilization)
        
        # Обновление метрик задачи
        if task_id in self.task_metrics:
            self.task_metrics[task_id].gpu_utilization = utilization
    
    def record_memory_usage(self, task_id: str, memory_bytes: int, operation_type: str):
        """Запись использования памяти"""
        
        if PROMETHEUS_AVAILABLE:
            self.memory_usage.labels(
                operation_type=operation_type,
                task_id=task_id
            ).set(memory_bytes)
        
        # Обновление метрик задачи
        if task_id in self.task_metrics:
            self.task_metrics[task_id].memory_usage = memory_bytes
    
    def record_inference_metrics(self, model_architecture: str, target_device: str, 
                             batch_size: int, latency: float, throughput: float):
        """Запись метрик инференса"""
        
        if PROMETHEUS_AVAILABLE:
            self.inference_latency.labels(
                model_architecture=model_architecture,
                target_device=target_device,
                batch_size=str(batch_size)
            ).observe(latency)
            
            self.throughput.labels(
                model_architecture=model_architecture,
                target_device=target_device,
                batch_size=str(batch_size)
            ).set(throughput)
        
        logger.debug(f"Inference metrics for {model_architecture} on {target_device}: latency {latency:.3f}s, throughput {throughput:.1f} fps")
    
    def record_workflow_start(self, workflow_type: str):
        """Запись начала workflow"""
        
        if PROMETHEUS_AVAILABLE:
            self.active_tasks.labels(task_type='workflow').inc()
        
        logger.info(f"Workflow started: {workflow_type}")
    
    def record_workflow_completion(self, workflow_type: str, duration: float, success: bool):
        """Запись завершения workflow"""
        
        if PROMETHEUS_AVAILABLE:
            self.workflow_duration.labels(
                workflow_type=workflow_type
            ).observe(duration)
            
            # Обновление success rate (скользящее среднее)
            current_rate = self.workflow_success_rate.labels(workflow_type=workflow_type)._value._value
            if current_rate == 0:
                new_rate = 1.0 if success else 0.0
            else:
                # Экспоненциальное скользящее среднее с alpha=0.1
                alpha = 0.1
                new_rate = alpha * (1.0 if success else 0.0) + (1 - alpha) * current_rate
            
            self.workflow_success_rate.labels(workflow_type=workflow_type).set(new_rate)
            self.active_tasks.labels(task_type='workflow').dec()
        
        logger.info(f"Workflow completed: {workflow_type} in {duration:.1f}s, success: {success}")
    
    def update_task_queue_size(self, queue_size: int):
        """Обновление размера очереди задач"""
        
        if PROMETHEUS_AVAILABLE:
            self.task_queue_size.set(queue_size)
    
    def get_task_metrics(self, task_id: str) -> Optional[TAOTaskMetrics]:
        """Получение метрик задачи"""
        return self.task_metrics.get(task_id)
    
    def get_all_task_metrics(self) -> Dict[str, TAOTaskMetrics]:
        """Получение всех метрик задач"""
        return self.task_metrics.copy()
    
    def clear_completed_tasks(self, older_than_hours: int = 24):
        """Очистка завершенных задач старше указанного времени"""
        
        cutoff_time = datetime.now().timestamp() - (older_than_hours * 3600)
        
        tasks_to_remove = []
        for task_id, metrics in self.task_metrics.items():
            if (metrics.status in ["completed", "failed"] and 
                metrics.completed_at and 
                metrics.completed_at.timestamp() < cutoff_time):
                tasks_to_remove.append(task_id)
        
        for task_id in tasks_to_remove:
            del self.task_metrics[task_id]
        
        logger.info(f"Cleared {len(tasks_to_remove)} completed task metrics")
    
    def get_prometheus_metrics(self) -> Optional[str]:
        """Получение метрик в формате Prometheus"""
        
        if PROMETHEUS_AVAILABLE:
            return generate_latest(self.registry).decode('utf-8')
        else:
            return None
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """Получение сводной статистики"""
        
        total_tasks = len(self.task_metrics)
        active_tasks = len([t for t in self.task_metrics.values() if t.status == "running"])
        completed_tasks = len([t for t in self.task_metrics.values() if t.status == "completed"])
        failed_tasks = len([t for t in self.task_metrics.values() if t.status == "failed"])
        
        # Средняя точность по завершенным задачам
        completed_with_accuracy = [t for t in self.task_metrics.values() 
                                if t.status == "completed" and t.accuracy is not None]
        avg_accuracy = sum(t.accuracy for t in completed_with_accuracy) / len(completed_with_accuracy) if completed_with_accuracy else 0
        
        # Средняя длительность обучения
        training_tasks = [t for t in self.task_metrics.values() if t.task_type == "training" and t.duration]
        avg_training_duration = sum(t.duration for t in training_tasks) / len(training_tasks) if training_tasks else 0
        
        return {
            "total_tasks": total_tasks,
            "active_tasks": active_tasks,
            "completed_tasks": completed_tasks,
            "failed_tasks": failed_tasks,
            "success_rate": completed_tasks / total_tasks if total_tasks > 0 else 0,
            "average_accuracy": avg_accuracy,
            "average_training_duration": avg_training_duration,
            "prometheus_enabled": PROMETHEUS_AVAILABLE
        }
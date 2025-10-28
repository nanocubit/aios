"""
NVIDIA Stack Monitoring

Мониторинг NVIDIA стека: GPU, TAO Toolkit, DeepStream, TensorRT.
"""

import asyncio
import json
import logging
import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import aiohttp
import psutil

logger = logging.getLogger(__name__)

@dataclass
class GPUMetrics:
    """Метрики GPU"""
    gpu_id: int
    name: str
    utilization_percent: float
    memory_used_mb: float
    memory_total_mb: float
    temperature_celsius: float
    power_usage_watts: float
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class TAOMetrics:
    """Метрики TAO Toolkit"""
    active_tasks: int
    completed_tasks: int
    failed_tasks: int
    average_training_time: float
    gpu_utilization: float
    memory_usage_mb: float
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class DeepStreamMetrics:
    """Метрики DeepStream"""
    active_pipelines: int
    total_pipelines: int
    fps_total: float
    frame_processing_time_ms: float
    gpu_utilization: float
    memory_usage_mb: float
    timestamp: datetime = field(default_factory=datetime.now)

class NVIDIAStackMonitor:
    """
    Мониторинг NVIDIA стека для AIOS
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.monitoring_enabled = True
        self.collection_interval = self.config.get("collection_interval", 30)
        self.prometheus_enabled = self.config.get("prometheus_enabled", False)
        self.prometheus_endpoint = self.config.get("prometheus_endpoint", "http://localhost:9090")
        
        # История метрик
        self.gpu_metrics_history: List[GPUMetrics] = []
        self.tao_metrics_history: List[TAOMetrics] = []
        self.deepstream_metrics_history: List[DeepStreamMetrics] = []
        
        # Сессия для HTTP запросов
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Фоновые задачи
        self.monitoring_task: Optional[asyncio.Task] = None
        self.running = False
        
        logger.info("NVIDIA Stack Monitor initialized")
    
    async def initialize(self):
        """Инициализация мониторинга"""
        
        self.session = aiohttp.ClientSession()
        
        # Проверка доступности NVIDIA инструментов
        try:
            # Проверка nvidia-smi
            result = await self._run_command("nvidia-smi --query-gpu=name --format=csv,noheader,nounits")
            if result:
                logger.info("✅ NVIDIA GPU detected")
            else:
                logger.warning("⚠️ NVIDIA GPU not detected")
        except Exception as e:
            logger.error(f"Error checking NVIDIA GPU: {e}")
        
        self.running = True
        
        # Запуск фоновой задачи мониторинга
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        
        logger.info("🔍 NVIDIA Stack monitoring started")
    
    async def _run_command(self, command: str) -> str:
        """Выполнение shell команды"""
        try:
            import subprocess
            result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=10)
            return result.stdout.strip()
        except Exception as e:
            logger.error(f"Error running command '{command}': {e}")
            return ""
    
    async def collect_gpu_metrics(self) -> List[GPUMetrics]:
        """Сбор метрик GPU"""
        
        metrics = []
        
        try:
            # Получение информации о GPU через nvidia-smi
            gpu_info = await self._run_command(
                "nvidia-smi --query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw "
                "--format=csv,noheader,nounits"
            )
            
            if gpu_info:
                for line in gpu_info.split('\n'):
                    if line.strip():
                        parts = [p.strip() for p in line.split(',')]
                        if len(parts) >= 7:
                            metrics.append(GPUMetrics(
                                gpu_id=int(parts[0]),
                                name=parts[1],
                                utilization_percent=float(parts[2]),
                                memory_used_mb=float(parts[3]),
                                memory_total_mb=float(parts[4]),
                                temperature_celsius=float(parts[5]),
                                power_usage_watts=float(parts[6])
                            ))
        
        except Exception as e:
            logger.error(f"Error collecting GPU metrics: {e}")
        
        # Сохранение в историю
        self.gpu_metrics_history.extend(metrics)
        
        # Ограничение размера истории (последние 1000 записей)
        if len(self.gpu_metrics_history) > 1000:
            self.gpu_metrics_history = self.gpu_metrics_history[-1000:]
        
        return metrics
    
    async def collect_tao_metrics(self) -> TAOMetrics:
        """Сбор метрик TAO Toolkit"""
        
        try:
            # Здесь может быть запрос к TAO API для получения метрик
            # Для примера используем симуляцию
            
            active_tasks = 5
            completed_tasks = 150
            failed_tasks = 3
            average_training_time = 3600  # 1 час
            gpu_utilization = 85.5
            memory_usage_mb = 8 * 1024  # 8GB
            
            metrics = TAOMetrics(
                active_tasks=active_tasks,
                completed_tasks=completed_tasks,
                failed_tasks=failed_tasks,
                average_training_time=average_training_time,
                gpu_utilization=gpu_utilization,
                memory_usage_mb=memory_usage_mb
            )
            
            # Сохранение в историю
            self.tao_metrics_history.append(metrics)
            
            # Ограничение размера истории
            if len(self.tao_metrics_history) > 1000:
                self.tao_metrics_history = self.tao_metrics_history[-1000:]
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error collecting TAO metrics: {e}")
            return TAOMetrics(0, 0, 0, 0, 0, 0)
    
    async def collect_deepstream_metrics(self) -> DeepStreamMetrics:
        """Сбор метрик DeepStream"""
        
        try:
            # Здесь может быть запрос к DeepStream API для получения метрик
            # Для примера используем симуляцию
            
            active_pipelines = 3
            total_pipelines = 10
            fps_total = 120.0
            frame_processing_time_ms = 8.5
            gpu_utilization = 65.2
            memory_usage_mb = 2 * 1024  # 2GB
            
            metrics = DeepStreamMetrics(
                active_pipelines=active_pipelines,
                total_pipelines=total_pipelines,
                fps_total=fps_total,
                frame_processing_time_ms=frame_processing_time_ms,
                gpu_utilization=gpu_utilization,
                memory_usage_mb=memory_usage_mb
            )
            
            # Сохранение в историю
            self.deepstream_metrics_history.append(metrics)
            
            # Ограничение размера истории
            if len(self.deepstream_metrics_history) > 1000:
                self.deepstream_metrics_history = self.deepstream_metrics_history[-1000:]
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error collecting DeepStream metrics: {e}")
            return DeepStreamMetrics(0, 0, 0, 0, 0, 0)
    
    async def collect_system_metrics(self) -> Dict[str, Any]:
        """Сбор системных метрик"""
        
        try:
            # Метрики CPU
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            
            # Метрики памяти
            memory = psutil.virtual_memory()
            
            # Метрики диска
            disk = psutil.disk_usage('/')
            
            # Метрики сети
            network = psutil.net_io_counters()
            
            return {
                "cpu": {
                    "utilization_percent": cpu_percent,
                    "count": cpu_count
                },
                "memory": {
                    "total_mb": memory.total / (1024 * 1024),
                    "used_mb": memory.used / (1024 * 1024),
                    "available_mb": memory.available / (1024 * 1024),
                    "utilization_percent": memory.percent
                },
                "disk": {
                    "total_gb": disk.total / (1024 * 1024 * 1024),
                    "used_gb": disk.used / (1024 * 1024 * 1024),
                    "free_gb": disk.free / (1024 * 1024 * 1024),
                    "utilization_percent": (disk.used / disk.total) * 100
                },
                "network": {
                    "bytes_sent": network.bytes_sent,
                    "bytes_recv": network.bytes_recv,
                    "packets_sent": network.packets_sent,
                    "packets_recv": network.packets_recv
                }
            }
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
            return {}
    
    async def _monitoring_loop(self):
        """Фоновый цикл мониторинга"""
        
        while self.running:
            try:
                # Сбор всех метрик
                gpu_metrics = await self.collect_gpu_metrics()
                tao_metrics = await self.collect_tao_metrics()
                deepstream_metrics = await self.collect_deepstream_metrics()
                system_metrics = await self.collect_system_metrics()
                
                # Логирование метрик
                if gpu_metrics:
                    avg_gpu_util = sum(m.utilization_percent for m in gpu_metrics) / len(gpu_metrics)
                    logger.info(f"🔥 GPU Utilization: {avg_gpu_util:.1f}%")
                
                logger.info(f"🤖 TAO Tasks: {tao_metrics.active_tasks} active, {tao_metrics.completed_tasks} completed")
                logger.info(f"🎬 DeepStream: {deepstream_metrics.active_pipelines} active pipelines, {deepstream_metrics.fps_total:.1f} FPS")
                
                # Отправка в Prometheus если включено
                if self.prometheus_enabled:
                    await self._send_to_prometheus(gpu_metrics, tao_metrics, deepstream_metrics, system_metrics)
                
                # Ожидание следующей итерации
                await asyncio.sleep(self.collection_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(5)  # Короткая пауза при ошибке
    
    async def _send_to_prometheus(self, gpu_metrics: List[GPUMetrics], 
                                tao_metrics: TAOMetrics, 
                                deepstream_metrics: DeepStreamMetrics,
                                system_metrics: Dict[str, Any]):
        """Отправка метрик в Prometheus"""
        
        try:
            # Формирование метрик в формате Prometheus
            prometheus_metrics = []
            
            # GPU метрики
            for gpu in gpu_metrics:
                prometheus_metrics.extend([
                    f'nvidia_gpu_utilization_percent{{gpu_id="{gpu.gpu_id}",name="{gpu.name}"}} {gpu.utilization_percent}',
                    f'nvidia_gpu_memory_used_mb{{gpu_id="{gpu.gpu_id}",name="{gpu.name}"}} {gpu.memory_used_mb}',
                    f'nvidia_gpu_memory_total_mb{{gpu_id="{gpu.gpu_id}",name="{gpu.name}"}} {gpu.memory_total_mb}',
                    f'nvidia_gpu_temperature_celsius{{gpu_id="{gpu.gpu_id}",name="{gpu.name}"}} {gpu.temperature_celsius}',
                    f'nvidia_gpu_power_usage_watts{{gpu_id="{gpu.gpu_id}",name="{gpu.name}"}} {gpu.power_usage_watts}'
                ])
            
            # TAO метрики
            prometheus_metrics.extend([
                f'tao_active_tasks {tao_metrics.active_tasks}',
                f'tao_completed_tasks {tao_metrics.completed_tasks}',
                f'tao_failed_tasks {tao_metrics.failed_tasks}',
                f'tao_average_training_time_seconds {tao_metrics.average_training_time}',
                f'tao_gpu_utilization_percent {tao_metrics.gpu_utilization}',
                f'tao_memory_usage_mb {tao_metrics.memory_usage_mb}'
            ])
            
            # DeepStream метрики
            prometheus_metrics.extend([
                f'deepstream_active_pipelines {deepstream_metrics.active_pipelines}',
                f'deepstream_total_pipelines {deepstream_metrics.total_pipelines}',
                f'deepstream_fps_total {deepstream_metrics.fps_total}',
                f'deepstream_frame_processing_time_ms {deepstream_metrics.frame_processing_time_ms}',
                f'deepstream_gpu_utilization_percent {deepstream_metrics.gpu_utilization}',
                f'deepstream_memory_usage_mb {deepstream_metrics.memory_usage_mb}'
            ])
            
            # Системные метрики
            if system_metrics:
                cpu = system_metrics.get("cpu", {})
                memory = system_metrics.get("memory", {})
                disk = system_metrics.get("disk", {})
                
                prometheus_metrics.extend([
                    f'system_cpu_utilization_percent {cpu.get("utilization_percent", 0)}',
                    f'system_memory_utilization_percent {memory.get("utilization_percent", 0)}',
                    f'system_disk_utilization_percent {disk.get("utilization_percent", 0)}'
                ])
            
            # Отправка метрик
            metrics_data = "\n".join(prometheus_metrics) + "\n"
            
            async with self.session.post(
                f"{self.prometheus_endpoint}/metrics/job/nvidia_stack_monitoring",
                data=metrics_data,
                headers={"Content-Type": "text/plain"}
            ) as response:
                if response.status != 200:
                    logger.warning(f"Failed to send metrics to Prometheus: {response.status}")
                
        except Exception as e:
            logger.error(f"Error sending metrics to Prometheus: {e}")
    
    async def get_current_metrics(self) -> Dict[str, Any]:
        """Получение текущих метрик"""
        
        gpu_metrics = await self.collect_gpu_metrics()
        tao_metrics = await self.collect_tao_metrics()
        deepstream_metrics = await self.collect_deepstream_metrics()
        system_metrics = await self.collect_system_metrics()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "gpu": [m.__dict__ for m in gpu_metrics],
            "tao": tao_metrics.__dict__,
            "deepstream": deepstream_metrics.__dict__,
            "system": system_metrics
        }
    
    async def get_metrics_history(self, hours: int = 24) -> Dict[str, Any]:
        """Получение истории метрик за указанный период"""
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        return {
            "gpu": [m.__dict__ for m in self.gpu_metrics_history if m.timestamp >= cutoff_time],
            "tao": [m.__dict__ for m in self.tao_metrics_history if m.timestamp >= cutoff_time],
            "deepstream": [m.__dict__ for m in self.deepstream_metrics_history if m.timestamp >= cutoff_time]
        }
    
    async def get_prometheus_metrics(self) -> str:
        """Получение метрик в формате Prometheus"""
        
        current_metrics = await self.get_current_metrics()
        
        prometheus_metrics = []
        
        # GPU метрики
        for gpu in current_metrics.get("gpu", []):
            prometheus_metrics.extend([
                f'nvidia_gpu_utilization_percent{{gpu_id="{gpu["gpu_id"]}",name="{gpu["name"]}"}} {gpu["utilization_percent"]}',
                f'nvidia_gpu_memory_used_mb{{gpu_id="{gpu["gpu_id"]}",name="{gpu["name"]}"}} {gpu["memory_used_mb"]}',
                f'nvidia_gpu_memory_total_mb{{gpu_id="{gpu["gpu_id"]}",name="{gpu["name"]}"}} {gpu["memory_total_mb"]}',
                f'nvidia_gpu_temperature_celsius{{gpu_id="{gpu["gpu_id"]}",name="{gpu["name"]}"}} {gpu["temperature_celsius"]}',
                f'nvidia_gpu_power_usage_watts{{gpu_id="{gpu["gpu_id"]}",name="{gpu["name"]}"}} {gpu["power_usage_watts"]}'
            ])
        
        # TAO метрики
        tao = current_metrics.get("tao", {})
        prometheus_metrics.extend([
            f'tao_active_tasks {tao.get("active_tasks", 0)}',
            f'tao_completed_tasks {tao.get("completed_tasks", 0)}',
            f'tao_failed_tasks {tao.get("failed_tasks", 0)}',
            f'tao_average_training_time_seconds {tao.get("average_training_time", 0)}',
            f'tao_gpu_utilization_percent {tao.get("gpu_utilization", 0)}',
            f'tao_memory_usage_mb {tao.get("memory_usage_mb", 0)}'
        ])
        
        # DeepStream метрики
        deepstream = current_metrics.get("deepstream", {})
        prometheus_metrics.extend([
            f'deepstream_active_pipelines {deepstream.get("active_pipelines", 0)}',
            f'deepstream_total_pipelines {deepstream.get("total_pipelines", 0)}',
            f'deepstream_fps_total {deepstream.get("fps_total", 0)}',
            f'deepstream_frame_processing_time_ms {deepstream.get("frame_processing_time_ms", 0)}',
            f'deepstream_gpu_utilization_percent {deepstream.get("gpu_utilization", 0)}',
            f'deepstream_memory_usage_mb {deepstream.get("memory_usage_mb", 0)}'
        ])
        
        return "\n".join(prometheus_metrics) + "\n"
    
    async def set_alert_thresholds(self, thresholds: Dict[str, Any]):
        """Установка порогов для алертов"""
        
        self.alert_thresholds = thresholds
        logger.info(f"Alert thresholds updated: {thresholds}")
    
    async def check_alerts(self) -> List[Dict[str, Any]]:
        """Проверка алертов"""
        
        alerts = []
        current_metrics = await self.get_current_metrics()
        
        thresholds = getattr(self, 'alert_thresholds', {})
        
        # Проверка GPU утилизации
        gpu_threshold = thresholds.get("gpu_utilization_percent", 90)
        for gpu in current_metrics.get("gpu", []):
            if gpu["utilization_percent"] > gpu_threshold:
                alerts.append({
                    "type": "gpu_high_utilization",
                    "severity": "warning",
                    "message": f"GPU {gpu['gpu_id']} utilization is {gpu['utilization_percent']:.1f}%",
                    "timestamp": datetime.now().isoformat()
                })
        
        # Проверка температуры GPU
        temp_threshold = thresholds.get("gpu_temperature_celsius", 85)
        for gpu in current_metrics.get("gpu", []):
            if gpu["temperature_celsius"] > temp_threshold:
                alerts.append({
                    "type": "gpu_high_temperature",
                    "severity": "critical",
                    "message": f"GPU {gpu['gpu_id']} temperature is {gpu['temperature_celsius']:.1f}°C",
                    "timestamp": datetime.now().isoformat()
                })
        
        # Проверка активных задач TAO
        tao_threshold = thresholds.get("tao_active_tasks", 20)
        tao = current_metrics.get("tao", {})
        if tao.get("active_tasks", 0) > tao_threshold:
            alerts.append({
                "type": "tao_high_task_count",
                "severity": "warning",
                "message": f"TAO active tasks: {tao.get('active_tasks', 0)}",
                "timestamp": datetime.now().isoformat()
            })
        
        return alerts
    
    async def stop(self):
        """Остановка мониторинга"""
        
        self.running = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        if self.session:
            await self.session.close()
        
        logger.info("NVIDIA Stack monitoring stopped")
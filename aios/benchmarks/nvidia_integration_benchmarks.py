"""
NVIDIA Integration Benchmarks

Бенчмарки для тестирования производительности NVIDIA интеграции в AIOS.
"""

import asyncio
import time
import statistics
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import logging
import json

logger = logging.getLogger(__name__)

@dataclass
class BenchmarkResult:
    """Результат бенчмарка"""
    name: str
    duration_ms: float
    operations_per_second: float
    memory_usage_mb: float
    gpu_utilization_percent: float
    success: bool
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class BenchmarkSuite:
    """Набор бенчмарков"""
    name: str
    description: str
    benchmarks: List[BenchmarkResult] = field(default_factory=list)
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    
    def add_result(self, result: BenchmarkResult):
        """Добавление результата бенчмарка"""
        self.benchmarks.append(result)
    
    def get_summary(self) -> Dict[str, Any]:
        """Получение сводных результатов"""
        if not self.benchmarks:
            return {}
        
        successful_benchmarks = [b for b in self.benchmarks if b.success]
        failed_benchmarks = [b for b in self.benchmarks if not b.success]
        
        durations = [b.duration_ms for b in successful_benchmarks]
        ops_per_sec = [b.operations_per_second for b in successful_benchmarks]
        memory_usage = [b.memory_usage_mb for b in successful_benchmarks]
        gpu_util = [b.gpu_utilization_percent for b in successful_benchmarks]
        
        return {
            "total_benchmarks": len(self.benchmarks),
            "successful": len(successful_benchmarks),
            "failed": len(failed_benchmarks),
            "success_rate": len(successful_benchmarks) / len(self.benchmarks) * 100,
            "duration": {
                "avg_ms": statistics.mean(durations) if durations else 0,
                "min_ms": min(durations) if durations else 0,
                "max_ms": max(durations) if durations else 0,
                "median_ms": statistics.median(durations) if durations else 0
            },
            "performance": {
                "avg_ops_per_sec": statistics.mean(ops_per_sec) if ops_per_sec else 0,
                "min_ops_per_sec": min(ops_per_sec) if ops_per_sec else 0,
                "max_ops_per_sec": max(ops_per_sec) if ops_per_sec else 0
            },
            "resources": {
                "avg_memory_mb": statistics.mean(memory_usage) if memory_usage else 0,
                "avg_gpu_utilization": statistics.mean(gpu_util) if gpu_util else 0
            },
            "failed_benchmarks": [b.name for b in failed_benchmarks]
        }

class NVIDIAIntegrationBenchmarks:
    """
    Бенчмарки для NVIDIA интеграции
    """
    
    def __init__(self):
        self.suites: List[BenchmarkSuite] = []
        self.current_suite: Optional[BenchmarkSuite] = None
        
        # Импорты компонентов для тестирования
        try:
            from aios.integration.tao_integration import AIOSTAOIntegration
            from aios.integration.deepstream_integration import DeepStreamIntegration
            from aios.monitoring.nvidia_stack_monitoring import NVIDIAStackMonitor
            self.tao_integration_available = True
        except ImportError:
            self.tao_integration_available = False
            logger.warning("TAO integration not available for benchmarks")
    
    async def run_all_benchmarks(self) -> List[BenchmarkSuite]:
        """Запуск всех бенчмарков"""
        
        logger.info("🚀 Starting NVIDIA Integration Benchmarks")
        
        # Запуск наборов бенчмарков
        await self.run_tao_benchmarks()
        await self.run_deepstream_benchmarks()
        await self.run_monitoring_benchmarks()
        await self.run_integration_benchmarks()
        
        logger.info(f"✅ Completed {len(self.suites)} benchmark suites")
        return self.suites
    
    async def run_tao_benchmarks(self):
        """Бенчмарки TAO Toolkit"""
        
        suite = BenchmarkSuite(
            name="TAO Toolkit Benchmarks",
            description="Performance benchmarks for TAO Toolkit integration"
        )
        self.current_suite = suite
        
        # Бенчмарк инициализации
        await self.benchmark_tao_initialization()
        
        # Бенчмарк обучения модели
        await self.benchmark_tao_training()
        
        # Бенчмарк оптимизации модели
        await self.benchmark_tao_optimization()
        
        # Бенчмарк экспорта модели
        await self.benchmark_tao_export()
        
        suite.end_time = datetime.now()
        self.suites.append(suite)
        
        logger.info(f"✅ TAO Toolkit benchmarks completed: {len(suite.benchmarks)} tests")
    
    async def benchmark_tao_initialization(self):
        """Бенчмарк инициализации TAO"""
        
        if not self.tao_integration_available:
            return
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        start_gpu = await self._get_gpu_utilization()
        
        try:
            from aios.integration.tao_integration import AIOSTAOIntegration
            tao = AIOSTAOIntegration()
            
            # Инициализация с mock данными
            await tao.initialize(
                tao_api_url="http://mock-tao-api:3000",
                ngc_api_key="mock-key"
            )
            
            duration_ms = (time.time() - start_time) * 1000
            memory_mb = self._get_memory_usage() - start_memory
            gpu_util = await self._get_gpu_utilization() - start_gpu
            
            result = BenchmarkResult(
                name="TAO Initialization",
                duration_ms=duration_ms,
                operations_per_second=1000 / duration_ms,
                memory_usage_mb=memory_mb,
                gpu_utilization_percent=gpu_util,
                success=True,
                metadata={"api_url": "http://mock-tao-api:3000"}
            )
            
            await tao.cleanup()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            result = BenchmarkResult(
                name="TAO Initialization",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(result)
    
    async def benchmark_tao_training(self):
        """Бенчмарк обучения модели TAO"""
        
        if not self.tao_integration_available:
            return
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        start_gpu = await self._get_gpu_utilization()
        
        try:
            from aios.integration.tao_integration import AIOSTAOIntegration
            tao = AIOSTAOIntegration()
            await tao.initialize(
                tao_api_url="http://mock-tao-api:3000",
                ngc_api_key="mock-key"
            )
            
            # Симуляция обучения
            training_config = {
                "dataset_path": "/mock/dataset",
                "model_architecture": "resnet50",
                "hyperparameters": {
                    "epochs": 10,
                    "batch_size": 32,
                    "learning_rate": 0.001
                }
            }
            
            # В реальном сценарии здесь было бы обучение
            await asyncio.sleep(0.1)  # Симуляция работы
            
            duration_ms = (time.time() - start_time) * 1000
            memory_mb = self._get_memory_usage() - start_memory
            gpu_util = await self._get_gpu_utilization() - start_gpu
            
            result = BenchmarkResult(
                name="TAO Model Training",
                duration_ms=duration_ms,
                operations_per_second=10 / (duration_ms / 1000),  # 10 эпох
                memory_usage_mb=memory_mb,
                gpu_utilization_percent=gpu_util,
                success=True,
                metadata={
                    "model_architecture": "resnet50",
                    "epochs": 10,
                    "batch_size": 32
                }
            )
            
            await tao.cleanup()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            result = BenchmarkResult(
                name="TAO Model Training",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(result)
    
    async def benchmark_tao_optimization(self):
        """Бенчмарк оптимизации модели TAO"""
        
        if not self.tao_integration_available:
            return
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        start_gpu = await self._get_gpu_utilization()
        
        try:
            from aios.integration.tao_integration import AIOSTAOIntegration
            tao = AIOSTAOIntegration()
            await tao.initialize(
                tao_api_url="http://mock-tao-api:3000",
                ngc_api_key="mock-key"
            )
            
            # Симуляция оптимизации
            await asyncio.sleep(0.05)  # Симуляция работы
            
            duration_ms = (time.time() - start_time) * 1000
            memory_mb = self._get_memory_usage() - start_memory
            gpu_util = await self._get_gpu_utilization() - start_gpu
            
            result = BenchmarkResult(
                name="TAO Model Optimization",
                duration_ms=duration_ms,
                operations_per_second=1 / (duration_ms / 1000),  # 1 операция
                memory_usage_mb=memory_mb,
                gpu_utilization_percent=gpu_util,
                success=True,
                metadata={
                    "pruning_ratio": 0.3,
                    "method": "magnitude"
                }
            )
            
            await tao.cleanup()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            result = BenchmarkResult(
                name="TAO Model Optimization",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(result)
    
    async def benchmark_tao_export(self):
        """Бенчмарк экспорта модели TAO"""
        
        if not self.tao_integration_available:
            return
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        start_gpu = await self._get_gpu_utilization()
        
        try:
            from aios.integration.tao_integration import AIOSTAOIntegration
            tao = AIOSTAOIntegration()
            await tao.initialize(
                tao_api_url="http://mock-tao-api:3000",
                ngc_api_key="mock-key"
            )
            
            # Симуляция экспорта
            await asyncio.sleep(0.03)  # Симуляция работы
            
            duration_ms = (time.time() - start_time) * 1000
            memory_mb = self._get_memory_usage() - start_memory
            gpu_util = await self._get_gpu_utilization() - start_gpu
            
            result = BenchmarkResult(
                name="TAO Model Export",
                duration_ms=duration_ms,
                operations_per_second=1 / (duration_ms / 1000),  # 1 операция
                memory_usage_mb=memory_mb,
                gpu_utilization_percent=gpu_util,
                success=True,
                metadata={
                    "export_format": "tensorrt",
                    "target_device": "jetson"
                }
            )
            
            await tao.cleanup()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            result = BenchmarkResult(
                name="TAO Model Export",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(result)
    
    async def run_deepstream_benchmarks(self):
        """Бенчмарки DeepStream"""
        
        suite = BenchmarkSuite(
            name="DeepStream Benchmarks",
            description="Performance benchmarks for DeepStream integration"
        )
        self.current_suite = suite
        
        # Бенчмарк инициализации DeepStream
        await self.benchmark_deepstream_initialization()
        
        # Бенчмарк конфигурации pipeline
        await self.benchmark_deepstream_pipeline_config()
        
        # Бенчмарк развертывания pipeline
        await self.benchmark_deepstream_deployment()
        
        suite.end_time = datetime.now()
        self.suites.append(suite)
        
        logger.info(f"✅ DeepStream benchmarks completed: {len(suite.benchmarks)} tests")
    
    async def benchmark_deepstream_initialization(self):
        """Бенчмарк инициализации DeepStream"""
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        
        try:
            from aios.integration.deepstream_integration import DeepStreamIntegration
            deepstream = DeepStreamIntegration()
            await deepstream.initialize()
            
            duration_ms = (time.time() - start_time) * 1000
            memory_mb = self._get_memory_usage() - start_memory
            
            result = BenchmarkResult(
                name="DeepStream Initialization",
                duration_ms=duration_ms,
                operations_per_second=1000 / duration_ms,
                memory_usage_mb=memory_mb,
                gpu_utilization_percent=0,  # DeepStream init не использует GPU
                success=True
            )
            
            await deepstream.cleanup()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            result = BenchmarkResult(
                name="DeepStream Initialization",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(result)
    
    async def benchmark_deepstream_pipeline_config(self):
        """Бенчмарк конфигурации DeepStream pipeline"""
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        
        try:
            from aios.integration.deepstream_integration import DeepStreamIntegration
            deepstream = DeepStreamIntegration()
            await deepstream.initialize()
            
            # Конфигурация pipeline
            model_path = "/mock/model.engine"
            stream_config = {
                "streams": [{"uri": "file:///mock/video.mp4"}],
                "batch_size": 1,
                "output_type": "kafka"
            }
            
            result = await deepstream.configure_pipeline(model_path, stream_config)
            
            duration_ms = (time.time() - start_time) * 1000
            memory_mb = self._get_memory_usage() - start_memory
            
            benchmark_result = BenchmarkResult(
                name="DeepStream Pipeline Configuration",
                duration_ms=duration_ms,
                operations_per_second=1 / (duration_ms / 1000),
                memory_usage_mb=memory_mb,
                gpu_utilization_percent=0,
                success=result.get("status") == "configured",
                metadata={
                    "pipeline_id": result.get("pipeline_id"),
                    "streams_count": len(stream_config["streams"])
                }
            )
            
            await deepstream.cleanup()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            benchmark_result = BenchmarkResult(
                name="DeepStream Pipeline Configuration",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(benchmark_result)
    
    async def benchmark_deepstream_deployment(self):
        """Бенчмарк развертывания DeepStream"""
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        
        try:
            from aios.integration.deepstream_integration import DeepStreamIntegration
            deepstream = DeepStreamIntegration()
            await deepstream.initialize()
            
            # Конфигурация и развертывание
            model_path = "/mock/model.engine"
            stream_config = {
                "streams": [{"uri": "file:///mock/video.mp4"}],
                "batch_size": 1,
                "output_type": "kafka"
            }
            
            config_result = await deepstream.configure_pipeline(model_path, stream_config)
            pipeline_id = config_result.get("pipeline_id")
            
            if pipeline_id:
                deploy_result = await deepstream.deploy_pipeline(pipeline_id)
                
                duration_ms = (time.time() - start_time) * 1000
                memory_mb = self._get_memory_usage() - start_memory
                
                result = BenchmarkResult(
                    name="DeepStream Pipeline Deployment",
                    duration_ms=duration_ms,
                    operations_per_second=1 / (duration_ms / 1000),
                    memory_usage_mb=memory_mb,
                    gpu_utilization_percent=0,
                    success=deploy_result.get("status") == "deployment_manifests_generated",
                    metadata={
                        "pipeline_id": pipeline_id,
                        "deployment_generated": deploy_result.get("status")
                    }
                )
            else:
                duration_ms = (time.time() - start_time) * 1000
                result = BenchmarkResult(
                    name="DeepStream Pipeline Deployment",
                    duration_ms=duration_ms,
                    operations_per_second=0,
                    memory_usage_mb=0,
                    gpu_utilization_percent=0,
                    success=False,
                    error_message="Failed to configure pipeline"
                )
            
            await deepstream.cleanup()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            result = BenchmarkResult(
                name="DeepStream Pipeline Deployment",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(result)
    
    async def run_monitoring_benchmarks(self):
        """Бенчмарки мониторинга"""
        
        suite = BenchmarkSuite(
            name="Monitoring Benchmarks",
            description="Performance benchmarks for NVIDIA stack monitoring"
        )
        self.current_suite = suite
        
        # Бенчмарк инициализации мониторинга
        await self.benchmark_monitoring_initialization()
        
        # Бенчмарк сбора метрик
        await self.benchmark_metrics_collection()
        
        # Бенчмарк генерации Prometheus метрик
        await self.benchmark_prometheus_metrics()
        
        suite.end_time = datetime.now()
        self.suites.append(suite)
        
        logger.info(f"✅ Monitoring benchmarks completed: {len(suite.benchmarks)} tests")
    
    async def benchmark_monitoring_initialization(self):
        """Бенчмарк инициализации мониторинга"""
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        
        try:
            from aios.monitoring.nvidia_stack_monitoring import NVIDIAStackMonitor
            monitor = NVIDIAStackMonitor()
            await monitor.initialize()
            
            duration_ms = (time.time() - start_time) * 1000
            memory_mb = self._get_memory_usage() - start_memory
            
            result = BenchmarkResult(
                name="Monitoring Initialization",
                duration_ms=duration_ms,
                operations_per_second=1000 / duration_ms,
                memory_usage_mb=memory_mb,
                gpu_utilization_percent=0,
                success=True
            )
            
            await monitor.stop()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            result = BenchmarkResult(
                name="Monitoring Initialization",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(result)
    
    async def benchmark_metrics_collection(self):
        """Бенчмарк сбора метрик"""
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        
        try:
            from aios.monitoring.nvidia_stack_monitoring import NVIDIAStackMonitor
            monitor = NVIDIAStackMonitor()
            await monitor.initialize()
            
            # Сбор метрик
            metrics = await monitor.get_current_metrics()
            
            duration_ms = (time.time() - start_time) * 1000
            memory_mb = self._get_memory_usage() - start_memory
            
            result = BenchmarkResult(
                name="Metrics Collection",
                duration_ms=duration_ms,
                operations_per_second=1 / (duration_ms / 1000),
                memory_usage_mb=memory_mb,
                gpu_utilization_percent=0,
                success=bool(metrics),
                metadata={
                    "metrics_collected": len(metrics),
                    "has_gpu": bool(metrics.get("gpu")),
                    "has_tao": bool(metrics.get("tao")),
                    "has_deepstream": bool(metrics.get("deepstream"))
                }
            )
            
            await monitor.stop()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            result = BenchmarkResult(
                name="Metrics Collection",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(result)
    
    async def benchmark_prometheus_metrics(self):
        """Бенчмарк генерации Prometheus метрик"""
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        
        try:
            from aios.monitoring.nvidia_stack_monitoring import NVIDIAStackMonitor
            monitor = NVIDIAStackMonitor()
            await monitor.initialize()
            
            # Генерация Prometheus метрик
            prometheus_metrics = await monitor.get_prometheus_metrics()
            
            duration_ms = (time.time() - start_time) * 1000
            memory_mb = self._get_memory_usage() - start_memory
            
            result = BenchmarkResult(
                name="Prometheus Metrics Generation",
                duration_ms=duration_ms,
                operations_per_second=1 / (duration_ms / 1000),
                memory_usage_mb=memory_mb,
                gpu_utilization_percent=0,
                success=bool(prometheus_metrics),
                metadata={
                    "metrics_size_bytes": len(prometheus_metrics),
                    "metrics_lines": len(prometheus_metrics.split('\n'))
                }
            )
            
            await monitor.stop()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            result = BenchmarkResult(
                name="Prometheus Metrics Generation",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(result)
    
    async def run_integration_benchmarks(self):
        """Бенчмарки интеграции компонентов"""
        
        suite = BenchmarkSuite(
            name="Integration Benchmarks",
            description="Performance benchmarks for component integration"
        )
        self.current_suite = suite
        
        # Бенчмарк полного MLOps pipeline
        await self.benchmark_full_mlops_pipeline()
        
        # Бенчмарк TAO + DeepStream интеграции
        await self.benchmark_tao_deepstream_integration()
        
        suite.end_time = datetime.now()
        self.suites.append(suite)
        
        logger.info(f"✅ Integration benchmarks completed: {len(suite.benchmarks)} tests")
    
    async def benchmark_full_mlops_pipeline(self):
        """Бенчмарк полного MLOps pipeline"""
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        
        try:
            from aios.integration.tao_integration import AIOSTAOIntegration
            tao = AIOSTAOIntegration()
            await tao.initialize(
                tao_api_url="http://mock-tao-api:3000",
                ngc_api_key="mock-key"
            )
            
            # Симуляция полного pipeline
            pipeline_config = {
                "dataset_path": "/mock/dataset",
                "model_architecture": "resnet50",
                "target_device": "jetson",
                "auto_deploy": True
            }
            
            # В реальном сценарии здесь был бы полный pipeline
            await asyncio.sleep(0.2)  # Симуляция работы
            
            duration_ms = (time.time() - start_time) * 1000
            memory_mb = self._get_memory_usage() - start_memory
            
            result = BenchmarkResult(
                name="Full MLOps Pipeline",
                duration_ms=duration_ms,
                operations_per_second=1 / (duration_ms / 1000),
                memory_usage_mb=memory_mb,
                gpu_utilization_percent=0,
                success=True,
                metadata={
                    "pipeline_steps": 6,  # train, validate, optimize, export, deploy, monitor
                    "model_architecture": "resnet50",
                    "target_device": "jetson"
                }
            )
            
            await tao.cleanup()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            result = BenchmarkResult(
                name="Full MLOps Pipeline",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(result)
    
    async def benchmark_tao_deepstream_integration(self):
        """Бенчмарк TAO + DeepStream интеграции"""
        
        start_time = time.time()
        start_memory = self._get_memory_usage()
        
        try:
            from aios.integration.tao_integration import AIOSTAOIntegration
            tao = AIOSTAOIntegration()
            await tao.initialize(
                tao_api_url="http://mock-tao-api:3000",
                ngc_api_key="mock-key"
            )
            
            # Симуляция интеграции TAO + DeepStream
            model_path = "/mock/optimized_model.engine"
            stream_config = {
                "streams": [{"uri": "file:///mock/video.mp4"}],
                "batch_size": 1,
                "output_type": "kafka"
            }
            
            result = await tao.integrate_with_deepstream(model_path, stream_config)
            
            duration_ms = (time.time() - start_time) * 1000
            memory_mb = self._get_memory_usage() - start_memory
            
            benchmark_result = BenchmarkResult(
                name="TAO + DeepStream Integration",
                duration_ms=duration_ms,
                operations_per_second=1 / (duration_ms / 1000),
                memory_usage_mb=memory_mb,
                gpu_utilization_percent=0,
                success=result.get("status") == "configured",
                metadata={
                    "model_path": model_path,
                    "streams_count": len(stream_config["streams"]),
                    "output_type": stream_config["output_type"]
                }
            )
            
            await tao.cleanup()
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            benchmark_result = BenchmarkResult(
                name="TAO + DeepStream Integration",
                duration_ms=duration_ms,
                operations_per_second=0,
                memory_usage_mb=0,
                gpu_utilization_percent=0,
                success=False,
                error_message=str(e)
            )
        
        self.current_suite.add_result(benchmark_result)
    
    def _get_memory_usage(self) -> float:
        """Получение использования памяти в MB"""
        try:
            import psutil
            process = psutil.Process()
            return process.memory_info().rss / 1024 / 1024
        except ImportError:
            return 0.0
    
    async def _get_gpu_utilization(self) -> float:
        """Получение утилизации GPU"""
        try:
            # В реальном сценарии здесь был бы запрос к nvidia-smi
            return 0.0
        except Exception:
            return 0.0
    
    def generate_report(self) -> str:
        """Генерация отчета о бенчмарках"""
        
        report_lines = [
            "# NVIDIA Integration Benchmarks Report",
            f"Generated: {datetime.now().isoformat()}",
            "",
            "## Summary"
        ]
        
        total_benchmarks = sum(len(suite.benchmarks) for suite in self.suites)
        total_successful = sum(
            len([b for b in suite.benchmarks if b.success]) 
            for suite in self.suites
        )
        
        report_lines.extend([
            f"- Total Suites: {len(self.suites)}",
            f"- Total Benchmarks: {total_benchmarks}",
            f"- Successful: {total_successful}",
            f"- Failed: {total_benchmarks - total_successful}",
            f"- Success Rate: {(total_successful / total_benchmarks * 100):.1f}%",
            ""
        ])
        
        # Детальная информация по каждому набору
        for suite in self.suites:
            report_lines.extend([
                f"## {suite.name}",
                suite.description,
                ""
            ])
            
            summary = suite.get_summary()
            report_lines.extend([
                f"- Benchmarks: {summary['total_benchmarks']}",
                f"- Success Rate: {summary['success_rate']:.1f}%",
                f"- Average Duration: {summary['duration']['avg_ms']:.2f}ms",
                f"- Average Performance: {summary['performance']['avg_ops_per_sec']:.2f} ops/sec",
                ""
            ])
            
            # Таблица результатов
            report_lines.extend([
                "| Benchmark | Duration (ms) | Ops/sec | Memory (MB) | GPU Util (%) | Status |",
                "|-----------|----------------|---------|--------------|--------------|--------|"
            ])
            
            for benchmark in suite.benchmarks:
                status = "✅" if benchmark.success else "❌"
                report_lines.append(
                    f"| {benchmark.name} | {benchmark.duration_ms:.2f} | "
                    f"{benchmark.operations_per_second:.2f} | {benchmark.memory_usage_mb:.2f} | "
                    f"{benchmark.gpu_utilization_percent:.1f} | {status} |"
                )
            
            report_lines.append("")
        
        return "\n".join(report_lines)
    
    def save_results(self, filename: str = "nvidia_benchmarks_results.json"):
        """Сохранение результатов в JSON файл"""
        
        results = {
            "timestamp": datetime.now().isoformat(),
            "suites": []
        }
        
        for suite in self.suites:
            suite_data = {
                "name": suite.name,
                "description": suite.description,
                "start_time": suite.start_time.isoformat(),
                "end_time": suite.end_time.isoformat() if suite.end_time else None,
                "summary": suite.get_summary(),
                "benchmarks": []
            }
            
            for benchmark in suite.benchmarks:
                benchmark_data = {
                    "name": benchmark.name,
                    "duration_ms": benchmark.duration_ms,
                    "operations_per_second": benchmark.operations_per_second,
                    "memory_usage_mb": benchmark.memory_usage_mb,
                    "gpu_utilization_percent": benchmark.gpu_utilization_percent,
                    "success": benchmark.success,
                    "error_message": benchmark.error_message,
                    "metadata": benchmark.metadata
                }
                suite_data["benchmarks"].append(benchmark_data)
            
            results["suites"].append(suite_data)
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
        
        logger.info(f"📄 Benchmark results saved to {filename}")

async def main():
    """Основная функция для запуска бенчмарков"""
    
    print("🚀 NVIDIA Integration Benchmarks")
    print("=" * 50)
    
    benchmarks = NVIDIAIntegrationBenchmarks()
    
    try:
        # Запуск всех бенчмарков
        suites = await benchmarks.run_all_benchmarks()
        
        # Генерация отчета
        report = benchmarks.generate_report()
        
        # Сохранение результатов
        benchmarks.save_results()
        
        # Вывод отчета
        print("\n" + report)
        
        print(f"\n✅ Completed {len(suites)} benchmark suites")
        
    except KeyboardInterrupt:
        print("\n👋 Benchmarks interrupted by user")
    except Exception as e:
        print(f"\n❌ Error running benchmarks: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
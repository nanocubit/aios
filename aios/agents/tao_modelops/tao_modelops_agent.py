"""
TAO ModelOps Agent

Агент для операций с моделями через TAO Toolkit.
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum
import json
import uuid

from aios.a2afabric.core.agentbase import Agent, AgentMetadata, AgentConfig
from aios.a2afabric.core.a2abus import Event
from aios.integration.tao_integration import AIOSTAOIntegration
from aios.monitoring.tao_metrics import TAOMetrics

logger = logging.getLogger(__name__)

class TAOModelArchitecture(Enum):
    """Поддерживаемые архитектуры моделей TAO"""
    RESNET = "resnet"
    EFFICIENTNET = "efficientnet"
    VGG = "vgg"
    MOBILENET = "mobilenet"
    YOLO = "yolo"
    FASTER_RCNN = "faster_rcnn"
    SSD = "ssd"
    UNET = "unet"
    SEGNET = "segnet"

class TAOModelOpsAgent(Agent):
    """
    Агент для операций с моделями через TAO Toolkit
    
    Возможности:
    - Обучение моделей
    - Оптимизация моделей
    - Экспорт моделей
    - Валидация моделей
    - Интеграция с DeepStream
    """
    
    def __init__(self, name: str = "tao_modelops", bus=None, 
                 config: Optional[AgentConfig] = None):
        """
        Инициализация TAO ModelOps агента
        """
        metadata = AgentMetadata(
            name=name,
            version="1.0.0",
            description="TAO Toolkit Model Operations Agent for AIOS",
            capabilities=[
                "model_training",
                "model_optimization",
                "model_export",
                "model_validation",
                "deepstream_integration",
                "model_evaluation"
            ],
            dependencies=["tao_api", "storage"],
            tags={
                "type": "modelops",
                "category": "tao",
                "framework": "nvidia_tao"
            }
        )
        
        super().__init__(name, bus, metadata, config)
        
        # TAO интеграция
        self.tao_integration = AIOSTAOIntegration()
        
        # Метрики
        self.metrics = TAOMetrics()
        
        # Активные задачи
        self.active_tasks: Dict[str, Dict[str, Any]] = {}
        
        # Поддерживаемые архитектуры
        self.supported_architectures = {
            arch.value: {
                "name": arch.value,
                "supported_tasks": self._get_supported_tasks(arch),
                "default_hyperparameters": self._get_default_hyperparameters(arch)
            }
            for arch in TAOModelArchitecture
        }
        
        # История операций
        self.operation_history: List[Dict[str, Any]] = []
    
    async def on_initialize(self):
        """Инициализация агента"""
        
        # Инициализация TAO интеграции
        await self.tao_integration.initialize()
        
        # Подписка на события
        await self.bus.subscribe("model_operations", self._handle_model_operations)
        await self.bus.subscribe("task_requests", self._handle_task_requests)
        
        self.logger.info("TAO ModelOps Agent initialized")
    
    async def onevent(self, event: Event):
        """Обработка событий"""
        
        try:
            event_type = event.payload.get('type')
            
            if event_type == 'train_model':
                await self._handle_training_request(event)
            elif event_type == 'optimize_model':
                await self._handle_optimization_request(event)
            elif event_type == 'export_model':
                await self._handle_export_request(event)
            elif event_type == 'validate_model':
                await self._handle_validation_request(event)
            elif event_type == 'evaluate_model':
                await self._handle_evaluation_request(event)
            elif event_type == 'integrate_deepstream':
                await self._handle_deepstream_request(event)
            else:
                self.logger.warning(f"Unknown event type: {event_type}")
        
        except Exception as e:
            self.logger.error(f"Error handling event {event.event_id}: {str(e)}")
            await self._send_error_response(event, str(e))
    
    async def _handle_model_operations(self, event: Event):
        """Обработка операций с моделями"""
        await self.onevent(event)
    
    async def _handle_task_requests(self, event: Event):
        """Обработка запросов задач"""
        await self.onevent(event)
    
    async def _handle_training_request(self, event: Event):
        """Обработка запроса на обучение модели"""
        
        try:
            payload = event.payload
            task_id = str(uuid.uuid4())
            
            # Извлечение параметров
            dataset_path = payload.get('dataset_path')
            model_architecture = payload.get('model_architecture')
            hyperparameters = payload.get('hyperparameters', {})
            pretrained_model = payload.get('pretrained_model')
            
            if not dataset_path or not model_architecture:
                raise ValueError("dataset_path and model_architecture are required")
            
            # Валидация архитектуры
            if model_architecture not in self.supported_architectures:
                raise ValueError(f"Unsupported architecture: {model_architecture}")
            
            # Объединение с параметрами по умолчанию
            default_params = self.supported_architectures[model_architecture]["default_hyperparameters"]
            final_hyperparameters = {**default_params, **hyperparameters}
            
            # Запись метрик
            self.metrics.record_training_start(task_id, model_architecture)
            
            # Запуск обучения
            result = await self.tao_integration.train_model(
                dataset_path=dataset_path,
                model_architecture=model_architecture,
                hyperparameters=final_hyperparameters,
                pretrained_model=pretrained_model
            )
            
            # Сохранение информации о задаче
            self.active_tasks[task_id] = {
                "type": "training",
                "tao_task_id": result["task_id"],
                "model_architecture": model_architecture,
                "started_at": datetime.now(),
                "status": "running"
            }
            
            # Отправка ответа
            await self.emit("model_operations", {
                "type": "training_started",
                "task_id": task_id,
                "tao_task_id": result["task_id"],
                "model_architecture": model_architecture,
                "estimated_duration": result.get("estimated_duration"),
                "request_id": payload.get("request_id")
            })
            
            self.logger.info(f"Training started for task {task_id}")
            
        except Exception as e:
            self.logger.error(f"Error handling training request: {str(e)}")
            await self._send_error_response(event, str(e))
    
    async def _handle_optimization_request(self, event: Event):
        """Обработка запроса на оптимизацию модели"""
        
        try:
            payload = event.payload
            task_id = str(uuid.uuid4())
            
            # Извлечение параметров
            model_path = payload.get('model_path')
            optimization_method = payload.get('optimization_method', 'pruning')
            pruning_ratio = payload.get('pruning_ratio', 0.3)
            
            if not model_path:
                raise ValueError("model_path is required")
            
            # Запись метрик
            self.metrics.record_optimization_start(task_id, "unknown", optimization_method)
            
            # Запуск оптимизации
            result = await self.tao_integration.optimize_model(
                model_path=model_path,
                optimization_method=optimization_method,
                pruning_ratio=pruning_ratio
            )
            
            # Сохранение информации о задаче
            self.active_tasks[task_id] = {
                "type": "optimization",
                "tao_task_id": result["task_id"],
                "model_path": model_path,
                "optimization_method": optimization_method,
                "started_at": datetime.now(),
                "status": "running"
            }
            
            # Отправка ответа
            await self.emit("model_operations", {
                "type": "optimization_started",
                "task_id": task_id,
                "tao_task_id": result["task_id"],
                "model_path": model_path,
                "optimization_method": optimization_method,
                "request_id": payload.get("request_id")
            })
            
            self.logger.info(f"Optimization started for task {task_id}")
            
        except Exception as e:
            self.logger.error(f"Error handling optimization request: {str(e)}")
            await self._send_error_response(event, str(e))
    
    async def _handle_export_request(self, event: Event):
        """Обработка запроса на экспорт модели"""
        
        try:
            payload = event.payload
            task_id = str(uuid.uuid4())
            
            # Извлечение параметров
            model_path = payload.get('model_path')
            export_format = payload.get('export_format', 'tensorrt')
            target_device = payload.get('target_device', 'jetson')
            
            if not model_path:
                raise ValueError("model_path is required")
            
            # Запись метрик
            self.metrics.record_export_start(task_id, "unknown", export_format, target_device)
            
            # Запуск экспорта
            result = await self.tao_integration.export_model(
                model_path=model_path,
                export_format=export_format,
                target_device=target_device
            )
            
            # Сохранение информации о задаче
            self.active_tasks[task_id] = {
                "type": "export",
                "tao_task_id": result["task_id"],
                "model_path": model_path,
                "export_format": export_format,
                "target_device": target_device,
                "started_at": datetime.now(),
                "status": "running"
            }
            
            # Отправка ответа
            await self.emit("model_operations", {
                "type": "export_started",
                "task_id": task_id,
                "tao_task_id": result["task_id"],
                "model_path": model_path,
                "export_format": export_format,
                "target_device": target_device,
                "request_id": payload.get("request_id")
            })
            
            self.logger.info(f"Export started for task {task_id}")
            
        except Exception as e:
            self.logger.error(f"Error handling export request: {str(e)}")
            await self._send_error_response(event, str(e))
    
    async def _handle_validation_request(self, event: Event):
        """Обработка запроса на валидацию модели"""
        
        try:
            payload = event.payload
            task_id = str(uuid.uuid4())
            
            # Извлечение параметров
            model_path = payload.get('model_path')
            test_dataset = payload.get('test_dataset')
            metrics = payload.get('metrics', ['accuracy', 'precision', 'recall'])
            
            if not model_path:
                raise ValueError("model_path is required")
            
            # Запуск валидации (через TAO evaluate)
            result = await self.tao_integration.evaluate_model(
                model_path=model_path,
                test_dataset=test_dataset,
                metrics=metrics
            )
            
            # Отправка ответа
            await self.emit("model_operations", {
                "type": "validation_completed",
                "task_id": task_id,
                "model_path": model_path,
                "validation_results": result,
                "request_id": payload.get("request_id")
            })
            
            self.logger.info(f"Validation completed for task {task_id}")
            
        except Exception as e:
            self.logger.error(f"Error handling validation request: {str(e)}")
            await self._send_error_response(event, str(e))
    
    async def _handle_evaluation_request(self, event: Event):
        """Обработка запроса на оценку модели"""
        
        try:
            payload = event.payload
            task_id = str(uuid.uuid4())
            
            # Извлечение параметров
            model_path = payload.get('model_path')
            evaluation_dataset = payload.get('evaluation_dataset')
            evaluation_metrics = payload.get('evaluation_metrics', ['accuracy', 'f1_score'])
            
            if not model_path:
                raise ValueError("model_path is required")
            
            # Запуск оценки
            result = await self.tao_integration.evaluate_model(
                model_path=model_path,
                test_dataset=evaluation_dataset,
                metrics=evaluation_metrics
            )
            
            # Отправка ответа
            await self.emit("model_operations", {
                "type": "evaluation_completed",
                "task_id": task_id,
                "model_path": model_path,
                "evaluation_results": result,
                "request_id": payload.get("request_id")
            })
            
            self.logger.info(f"Evaluation completed for task {task_id}")
            
        except Exception as e:
            self.logger.error(f"Error handling evaluation request: {str(e)}")
            await self._send_error_response(event, str(e))
    
    async def _handle_deepstream_request(self, event: Event):
        """Обработка запроса на интеграцию с DeepStream"""
        
        try:
            payload = event.payload
            task_id = str(uuid.uuid4())
            
            # Извлечение параметров
            model_path = payload.get('model_path')
            stream_config = payload.get('stream_config', {})
            
            if not model_path:
                raise ValueError("model_path is required")
            
            # Запуск интеграции
            result = await self.tao_integration.integrate_with_deepstream(
                model_path=model_path,
                stream_config=stream_config
            )
            
            # Сохранение информации о задаче
            self.active_tasks[task_id] = {
                "type": "deepstream_integration",
                "tao_task_id": result["task_id"],
                "model_path": model_path,
                "stream_config": stream_config,
                "started_at": datetime.now(),
                "status": "running"
            }
            
            # Отправка ответа
            await self.emit("model_operations", {
                "type": "deepstream_integration_started",
                "task_id": task_id,
                "tao_task_id": result["task_id"],
                "model_path": model_path,
                "deepstream_config": result.get("deepstream_config"),
                "request_id": payload.get("request_id")
            })
            
            self.logger.info(f"DeepStream integration started for task {task_id}")
            
        except Exception as e:
            self.logger.error(f"Error handling DeepStream request: {str(e)}")
            await self._send_error_response(event, str(e))
    
    async def _send_error_response(self, original_event: Event, error_message: str):
        """Отправка ответа об ошибке"""
        
        await self.emit("model_operations", {
            "type": "error",
            "error": error_message,
            "original_event_id": original_event.event_id,
            "request_id": original_event.payload.get("request_id")
        })
    
    def _get_supported_tasks(self, architecture: TAOModelArchitecture) -> List[str]:
        """Получение поддерживаемых задач для архитектуры"""
        
        task_map = {
            TAOModelArchitecture.RESNET: ["classification", "feature_extraction"],
            TAOModelArchitecture.EFFICIENTNET: ["classification", "feature_extraction"],
            TAOModelArchitecture.VGG: ["classification", "feature_extraction"],
            TAOModelArchitecture.MOBILENET: ["classification", "feature_extraction"],
            TAOModelArchitecture.YOLO: ["detection", "object_detection"],
            TAOModelArchitecture.FASTER_RCNN: ["detection", "object_detection"],
            TAOModelArchitecture.SSD: ["detection", "object_detection"],
            TAOModelArchitecture.UNET: ["segmentation", "semantic_segmentation"],
            TAOModelArchitecture.SEGNET: ["segmentation", "semantic_segmentation"]
        }
        
        return task_map.get(architecture, [])
    
    def _get_default_hyperparameters(self, architecture: TAOModelArchitecture) -> Dict[str, Any]:
        """Получение гиперпараметров по умолчанию для архитектуры"""
        
        base_params = {
            "epochs": 100,
            "batch_size": 32,
            "learning_rate": 0.001,
            "momentum": 0.9,
            "weight_decay": 0.0005
        }
        
        # Специфичные параметры для разных архитектур
        arch_specific = {
            TAOModelArchitecture.YOLO: {
                **base_params,
                "batch_size": 16,
                "learning_rate": 0.0001,
                "confidence_threshold": 0.5,
                "nms_threshold": 0.45
            },
            TAOModelArchitecture.FASTER_RCNN: {
                **base_params,
                "batch_size": 8,
                "learning_rate": 0.0002,
                "rpn_batch_size": 256
            },
            TAOModelArchitecture.UNET: {
                **base_params,
                "batch_size": 8,
                "learning_rate": 0.0001,
                "num_classes": 2
            }
        }
        
        return arch_specific.get(architecture, base_params)
    
    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """Получение статуса задачи"""
        
        if task_id not in self.active_tasks:
            return {"error": f"Task {task_id} not found"}
        
        task_info = self.active_tasks[task_id]
        tao_task_id = task_info["tao_task_id"]
        
        try:
            # Получение статуса из TAO
            tao_status = await self.tao_integration.get_task_status(tao_task_id)
            
            # Обновление локального статуса
            task_info["status"] = tao_status["status"]
            task_info["progress"] = tao_status.get("progress", {})
            task_info["metrics"] = tao_status.get("metrics", {})
            
            # Обновление метрик при завершении
            if tao_status["status"] in ["completed", "failed"]:
                await self._update_task_metrics(task_id, tao_status)
            
            return {
                "task_id": task_id,
                "status": task_info["status"],
                "type": task_info["type"],
                "progress": task_info.get("progress", {}),
                "metrics": task_info.get("metrics", {}),
                "started_at": task_info["started_at"].isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error getting task status: {str(e)}")
            return {"error": str(e)}
    
    async def _update_task_metrics(self, task_id: str, tao_status: Dict[str, Any]):
        """Обновление метрик при завершении задачи"""
        
        task_info = self.active_tasks[task_id]
        task_type = task_info["type"]
        
        if task_type == "training":
            if tao_status["status"] == "completed":
                metrics = tao_status.get("metrics", {})
                self.metrics.record_training_completion(
                    task_id=task_id,
                    duration=tao_status.get("duration", 0),
                    accuracy=metrics.get("accuracy", 0.0),
                    final_loss=metrics.get("loss", 0.0),
                    model_size=metrics.get("model_size")
                )
            else:
                self.metrics.record_training_failure(task_id, "training_failed", tao_status.get("error", "Unknown error"))
        
        elif task_type == "optimization":
            if tao_status["status"] == "completed":
                metrics = tao_status.get("metrics", {})
                self.metrics.record_optimization_completion(
                    task_id=task_id,
                    model_architecture="unknown",
                    optimization_method=task_info.get("optimization_method", "pruning"),
                    size_before=metrics.get("size_before", 0),
                    size_after=metrics.get("size_after", 0),
                    speedup=metrics.get("speedup")
                )
        
        elif task_type == "export":
            if tao_status["status"] == "completed":
                self.metrics.record_export_completion(
                    task_id=task_id,
                    model_architecture="unknown",
                    export_format=task_info.get("export_format", "tensorrt"),
                    target_device=task_info.get("target_device", "jetson"),
                    duration=tao_status.get("duration", 0)
                )
    
    async def list_supported_architectures(self) -> Dict[str, Any]:
        """Список поддерживаемых архитектур"""
        
        return {
            "architectures": self.supported_architectures,
            "total_count": len(self.supported_architectures)
        }
    
    async def get_operation_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Получение истории операций"""
        
        return self.operation_history[-limit:] if limit > 0 else self.operation_history
    
    def get_agent_metrics(self) -> Dict[str, Any]:
        """Получение метрик агента"""
        
        return {
            "active_tasks": len(self.active_tasks),
            "task_types": {
                task_type: len([t for t in self.active_tasks.values() if t["type"] == task_type])
                for task_type in ["training", "optimization", "export", "deepstream_integration"]
            },
            "supported_architectures": list(self.supported_architectures.keys()),
            "operation_history_size": len(self.operation_history),
            "tao_metrics": self.metrics.get_summary_stats()
        }
    
    async def cleanup_completed_tasks(self, older_than_hours: int = 24):
        """Очистка завершенных задач"""
        
        cutoff_time = datetime.now().timestamp() - (older_than_hours * 3600)
        
        tasks_to_remove = []
        for task_id, task_info in self.active_tasks.items():
            if (task_info["status"] in ["completed", "failed"] and 
                task_info.get("completed_at", datetime.now()).timestamp() < cutoff_time):
                tasks_to_remove.append(task_id)
        
        for task_id in tasks_to_remove:
            del self.active_tasks[task_id]
        
        # Очистка метрик
        self.metrics.clear_completed_tasks(older_than_hours)
        
        self.logger.info(f"Cleaned up {len(tasks_to_remove)} completed tasks")
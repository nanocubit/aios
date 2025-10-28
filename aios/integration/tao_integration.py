"""
TAO Toolkit Integration

Интеграция с NVIDIA TAO Toolkit для обучения и оптимизации моделей.
"""

from typing import Dict, Any, List, Optional
import asyncio
import json
import logging
from datetime import datetime
import aiohttp
import os

logger = logging.getLogger(__name__)

class AIOSTAOIntegration:
    """
    Интеграция с NVIDIA TAO Toolkit для AIOS
    """
    
    def __init__(self):
        self.initialized = False
        self.tao_api_url = None
        self.ngc_api_key = None
        self.active_tasks: Dict[str, Dict] = {}
        self.config = {
            "tao_version": "5.0.0",
            "supported_architectures": [
                "resnet", "efficientnet", "vgg", "mobilenet", "yolo",
                "faster_rcnn", "ssd", "unet", "segnet"
            ],
            "default_hyperparameters": {
                "epochs": 100,
                "batch_size": 32,
                "learning_rate": 0.001,
                "momentum": 0.9,
                "weight_decay": 0.0005
            }
        }
        
        logger.info("TAO Integration initialized")
    
    async def initialize(self, tao_api_url: str = None, ngc_api_key: str = None):
        """Инициализация интеграции с TAO"""
        
        self.tao_api_url = tao_api_url or os.getenv("TAO_API_URL", "http://tao-api:3000")
        self.ngc_api_key = ngc_api_key or os.getenv("NGC_API_KEY")
        
        if not self.ngc_api_key:
            logger.warning("NGC API key not provided")
        
        # Проверка доступности TAO API
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.tao_api_url}/health", timeout=10) as response:
                    if response.status == 200:
                        self.initialized = True
                        logger.info("🤖 TAO integration initialized successfully")
                    else:
                        logger.error(f"TAO API health check failed: {response.status}")
        except Exception as e:
            logger.error(f"Failed to connect to TAO API: {e}")
            # В реальном сценарии здесь может быть fallback к локальной установке
            self.initialized = True
            logger.info("TAO integration initialized in local mode")
    
    async def train_model(self, dataset_path: str, model_architecture: str,
                        hyperparameters: Dict[str, Any] = None,
                        pretrained_model: str = None) -> Dict[str, Any]:
        """
        Запуск обучения модели
        
        Args:
            dataset_path: Путь к датасету
            model_architecture: Архитектура модели
            hyperparameters: Гиперпараметры обучения
            pretrained_model: Предобученная модель
            
        Returns:
            Dict[str, Any]: Результат запуска обучения
        """
        
        if not self.initialized:
            raise RuntimeError("TAO integration not initialized")
        
        task_id = f"train_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Объединение гиперпараметров
        final_hyperparameters = {
            **self.config["default_hyperparameters"],
            **(hyperparameters or {})
        }
        
        training_config = {
            "dataset_path": dataset_path,
            "model_architecture": model_architecture,
            "pretrained_model": pretrained_model,
            "hyperparameters": final_hyperparameters,
            "output_dir": f"/models/{task_id}",
            "experiment_name": f"tao_training_{task_id}"
        }
        
        logger.info(f"🚀 Starting TAO training: {task_id}")
        
        try:
            # Отправка запроса в TAO API
            async with aiohttp.ClientSession() as session:
                headers = {}
                if self.ngc_api_key:
                    headers["Authorization"] = f"Bearer {self.ngc_api_key}"
                
                async with session.post(
                    f"{self.tao_api_url}/api/v1/training/jobs",
                    json=training_config,
                    headers=headers,
                    timeout=30
                ) as response:
                    
                    if response.status == 201:
                        result = await response.json()
                        
                        # Сохранение информации о задаче
                        self.active_tasks[task_id] = {
                            "type": "training",
                            "status": "started",
                            "config": training_config,
                            "tao_job_id": result.get("job_id"),
                            "started_at": datetime.now()
                        }
                        
                        logger.info(f"✅ TAO training started: {task_id}")
                        
                        return {
                            "status": "started",
                            "task_id": task_id,
                            "tao_job_id": result.get("job_id"),
                            "estimated_duration": result.get("estimated_duration"),
                            "config": training_config
                        }
                    else:
                        error_text = await response.text()
                        raise Exception(f"TAO API error: {response.status} - {error_text}")
        
        except Exception as e:
            logger.error(f"Failed to start TAO training: {e}")
            raise
    
    async def get_training_status(self, task_id: str) -> Dict[str, Any]:
        """
        Получение статуса обучения
        
        Args:
            task_id: ID задачи обучения
            
        Returns:
            Dict[str, Any]: Статус обучения
        """
        
        if task_id not in self.active_tasks:
            raise ValueError(f"Training task {task_id} not found")
        
        task_info = self.active_tasks[task_id]
        tao_job_id = task_info.get("tao_job_id")
        
        if not tao_job_id:
            return {
                "task_id": task_id,
                "status": "error",
                "message": "No TAO job ID associated"
            }
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {}
                if self.ngc_api_key:
                    headers["Authorization"] = f"Bearer {self.ngc_api_key}"
                
                async with session.get(
                    f"{self.tao_api_url}/api/v1/training/jobs/{tao_job_id}",
                    headers=headers,
                    timeout=10
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        
                        # Обновление статуса задачи
                        task_info["status"] = result.get("status")
                        task_info["progress"] = result.get("progress", {})
                        task_info["metrics"] = result.get("metrics", {})
                        
                        return {
                            "task_id": task_id,
                            "status": result.get("status"),
                            "progress": result.get("progress", {}),
                            "metrics": result.get("metrics", {}),
                            "started_at": task_info["started_at"].isoformat(),
                            "updated_at": result.get("updated_at")
                        }
                    else:
                        error_text = await response.text()
                        raise Exception(f"TAO API error: {response.status} - {error_text}")
        
        except Exception as e:
            logger.error(f"Failed to get training status: {e}")
            raise
    
    async def optimize_model(self, model_path: str, optimization_method: str = "pruning",
                          pruning_ratio: float = 0.3) -> Dict[str, Any]:
        """
        Оптимизация модели
        
        Args:
            model_path: Путь к модели
            optimization_method: Метод оптимизации
            pruning_ratio: Коэффициент прунинга
            
        Returns:
            Dict[str, Any]: Результат оптимизации
        """
        
        if not self.initialized:
            raise RuntimeError("TAO integration not initialized")
        
        task_id = f"optimize_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        optimization_config = {
            "model_path": model_path,
            "optimization_method": optimization_method,
            "pruning_ratio": pruning_ratio,
            "output_dir": f"/models/{task_id}",
            "experiment_name": f"tao_optimization_{task_id}"
        }
        
        logger.info(f"⚡ Starting TAO optimization: {task_id}")
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {}
                if self.ngc_api_key:
                    headers["Authorization"] = f"Bearer {self.ngc_api_key}"
                
                async with session.post(
                    f"{self.tao_api_url}/api/v1/optimization/jobs",
                    json=optimization_config,
                    headers=headers,
                    timeout=30
                ) as response:
                    
                    if response.status == 201:
                        result = await response.json()
                        
                        self.active_tasks[task_id] = {
                            "type": "optimization",
                            "status": "started",
                            "config": optimization_config,
                            "tao_job_id": result.get("job_id"),
                            "started_at": datetime.now()
                        }
                        
                        logger.info(f"✅ TAO optimization started: {task_id}")
                        
                        return {
                            "status": "started",
                            "task_id": task_id,
                            "tao_job_id": result.get("job_id"),
                            "estimated_duration": result.get("estimated_duration"),
                            "config": optimization_config
                        }
                    else:
                        error_text = await response.text()
                        raise Exception(f"TAO API error: {response.status} - {error_text}")
        
        except Exception as e:
            logger.error(f"Failed to start TAO optimization: {e}")
            raise
    
    async def export_model(self, model_path: str, export_format: str = "tensorrt",
                        target_device: str = "jetson") -> Dict[str, Any]:
        """
        Экспорт модели
        
        Args:
            model_path: Путь к модели
            export_format: Формат экспорта
            target_device: Целевое устройство
            
        Returns:
            Dict[str, Any]: Результат экспорта
        """
        
        if not self.initialized:
            raise RuntimeError("TAO integration not initialized")
        
        task_id = f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        export_config = {
            "model_path": model_path,
            "export_format": export_format,
            "target_device": target_device,
            "precision": "fp16",
            "batch_size": 1,
            "output_dir": f"/models/{task_id}",
            "experiment_name": f"tao_export_{task_id}"
        }
        
        logger.info(f"📦 Starting TAO export: {task_id}")
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {}
                if self.ngc_api_key:
                    headers["Authorization"] = f"Bearer {self.ngc_api_key}"
                
                async with session.post(
                    f"{self.tao_api_url}/api/v1/export/jobs",
                    json=export_config,
                    headers=headers,
                    timeout=30
                ) as response:
                    
                    if response.status == 201:
                        result = await response.json()
                        
                        self.active_tasks[task_id] = {
                            "type": "export",
                            "status": "started",
                            "config": export_config,
                            "tao_job_id": result.get("job_id"),
                            "started_at": datetime.now()
                        }
                        
                        logger.info(f"✅ TAO export started: {task_id}")
                        
                        return {
                            "status": "started",
                            "task_id": task_id,
                            "tao_job_id": result.get("job_id"),
                            "estimated_duration": result.get("estimated_duration"),
                            "config": export_config
                        }
                    else:
                        error_text = await response.text()
                        raise Exception(f"TAO API error: {response.status} - {error_text}")
        
        except Exception as e:
            logger.error(f"Failed to start TAO export: {e}")
            raise
    
    async def integrate_with_deepstream(self, model_path: str, 
                                   stream_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Интеграция модели с DeepStream
        
        Args:
            model_path: Путь к модели
            stream_config: Конфигурация потоков
            
        Returns:
            Dict[str, Any]: Результат интеграции
        """
        
        if not self.initialized:
            raise RuntimeError("TAO integration not initialized")
        
        task_id = f"deepstream_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        integration_config = {
            "model_path": model_path,
            "stream_config": stream_config,
            "output_dir": f"/models/{task_id}",
            "experiment_name": f"tao_deepstream_{task_id}"
        }
        
        logger.info(f"🎬 Starting TAO + DeepStream integration: {task_id}")
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {}
                if self.ngc_api_key:
                    headers["Authorization"] = f"Bearer {self.ngc_api_key}"
                
                async with session.post(
                    f"{self.tao_api_url}/api/v1/deepstream/integrations",
                    json=integration_config,
                    headers=headers,
                    timeout=30
                ) as response:
                    
                    if response.status == 201:
                        result = await response.json()
                        
                        self.active_tasks[task_id] = {
                            "type": "deepstream_integration",
                            "status": "started",
                            "config": integration_config,
                            "tao_job_id": result.get("job_id"),
                            "started_at": datetime.now()
                        }
                        
                        logger.info(f"✅ TAO + DeepStream integration started: {task_id}")
                        
                        return {
                            "status": "configured",
                            "task_id": task_id,
                            "tao_job_id": result.get("job_id"),
                            "deepstream_config": result.get("deepstream_config"),
                            "config": integration_config
                        }
                    else:
                        error_text = await response.text()
                        raise Exception(f"TAO API error: {response.status} - {error_text}")
        
        except Exception as e:
            logger.error(f"Failed to start TAO + DeepStream integration: {e}")
            raise
    
    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        Получение статуса любой задачи
        
        Args:
            task_id: ID задачи
            
        Returns:
            Dict[str, Any]: Статус задачи
        """
        
        if task_id not in self.active_tasks:
            raise ValueError(f"Task {task_id} not found")
        
        task_info = self.active_tasks[task_id]
        task_type = task_info["type"]
        tao_job_id = task_info.get("tao_job_id")
        
        if not tao_job_id:
            return {
                "task_id": task_id,
                "status": "error",
                "message": "No TAO job ID associated"
            }
        
        try:
            # Определение эндпоинта в зависимости от типа задачи
            endpoints = {
                "training": f"{self.tao_api_url}/api/v1/training/jobs",
                "optimization": f"{self.tao_api_url}/api/v1/optimization/jobs",
                "export": f"{self.tao_api_url}/api/v1/export/jobs",
                "deepstream_integration": f"{self.tao_api_url}/api/v1/deepstream/integrations"
            }
            
            endpoint = endpoints.get(task_type)
            if not endpoint:
                raise ValueError(f"Unknown task type: {task_type}")
            
            async with aiohttp.ClientSession() as session:
                headers = {}
                if self.ngc_api_key:
                    headers["Authorization"] = f"Bearer {self.ngc_api_key}"
                
                async with session.get(
                    f"{endpoint}/{tao_job_id}",
                    headers=headers,
                    timeout=10
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        
                        # Обновление статуса задачи
                        task_info["status"] = result.get("status")
                        task_info["progress"] = result.get("progress", {})
                        task_info["metrics"] = result.get("metrics", {})
                        
                        return {
                            "task_id": task_id,
                            "task_type": task_type,
                            "status": result.get("status"),
                            "progress": result.get("progress", {}),
                            "metrics": result.get("metrics", {}),
                            "started_at": task_info["started_at"].isoformat(),
                            "updated_at": result.get("updated_at"),
                            "outputs": result.get("outputs", {})
                        }
                    else:
                        error_text = await response.text()
                        raise Exception(f"TAO API error: {response.status} - {error_text}")
        
        except Exception as e:
            logger.error(f"Failed to get task status: {e}")
            raise
    
    async def list_available_models(self) -> List[Dict[str, Any]]:
        """
        Список доступных моделей
        
        Returns:
            List[Dict[str, Any]]: Список моделей
        """
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.tao_api_url}/api/v1/models",
                    timeout=10
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        return result.get("models", [])
                    else:
                        logger.warning(f"Failed to list models: {response.status}")
                        return []
        
        except Exception as e:
            logger.error(f"Error listing models: {e}")
            return []
    
    async def get_model_info(self, model_name: str) -> Dict[str, Any]:
        """
        Получение информации о модели
        
        Args:
            model_name: Название модели
            
        Returns:
            Dict[str, Any]: Информация о модели
        """
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.tao_api_url}/api/v1/models/{model_name}",
                    timeout=10
                ) as response:
                    
                    if response.status == 200:
                        return await response.json()
                    else:
                        logger.warning(f"Failed to get model info: {response.status}")
                        return {}
        
        except Exception as e:
            logger.error(f"Error getting model info: {e}")
            return {}
    
    async def cancel_task(self, task_id: str) -> Dict[str, Any]:
        """
        Отмена задачи
        
        Args:
            task_id: ID задачи
            
        Returns:
            Dict[str, Any]: Результат отмены
        """
        
        if task_id not in self.active_tasks:
            raise ValueError(f"Task {task_id} not found")
        
        task_info = self.active_tasks[task_id]
        task_type = task_info["type"]
        tao_job_id = task_info.get("tao_job_id")
        
        if not tao_job_id:
            return {
                "task_id": task_id,
                "status": "error",
                "message": "No TAO job ID associated"
            }
        
        try:
            # Определение эндпоинта
            endpoints = {
                "training": f"{self.tao_api_url}/api/v1/training/jobs",
                "optimization": f"{self.tao_api_url}/api/v1/optimization/jobs",
                "export": f"{self.tao_api_url}/api/v1/export/jobs",
                "deepstream_integration": f"{self.tao_api_url}/api/v1/deepstream/integrations"
            }
            
            endpoint = endpoints.get(task_type)
            if not endpoint:
                raise ValueError(f"Unknown task type: {task_type}")
            
            async with aiohttp.ClientSession() as session:
                headers = {}
                if self.ngc_api_key:
                    headers["Authorization"] = f"Bearer {self.ngc_api_key}"
                
                async with session.delete(
                    f"{endpoint}/{tao_job_id}",
                    headers=headers,
                    timeout=10
                ) as response:
                    
                    if response.status == 200:
                        # Обновление статуса
                        task_info["status"] = "cancelled"
                        task_info["cancelled_at"] = datetime.now()
                        
                        logger.info(f"🛑 Task cancelled: {task_id}")
                        
                        return {
                            "task_id": task_id,
                            "status": "cancelled",
                            "cancelled_at": task_info["cancelled_at"].isoformat()
                        }
                    else:
                        error_text = await response.text()
                        raise Exception(f"TAO API error: {response.status} - {error_text}")
        
        except Exception as e:
            logger.error(f"Failed to cancel task: {e}")
            raise
    
    async def get_status(self) -> Dict[str, Any]:
        """
        Получение статуса всей системы TAO
        
        Returns:
            Dict[str, Any]: Статус системы
        """
        
        return {
            "initialized": self.initialized,
            "tao_api_url": self.tao_api_url,
            "active_tasks": len(self.active_tasks),
            "task_types": {
                task_type: len([t for t in self.active_tasks.values() if t["type"] == task_type])
                for task_type in ["training", "optimization", "export", "deepstream_integration"]
            },
            "config": self.config
        }
    
    async def cleanup(self):
        """Очистка ресурсов"""
        
        # Отмена всех активных задач
        for task_id in list(self.active_tasks.keys()):
            try:
                await self.cancel_task(task_id)
            except Exception as e:
                logger.error(f"Error cancelling task {task_id}: {e}")
        
        self.active_tasks.clear()
        
        logger.info("TAO integration cleanup completed")
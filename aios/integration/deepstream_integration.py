"""
DeepStream Integration

Интеграция с NVIDIA DeepStream для реального времени инференса на edge устройствах.
"""

from typing import Dict, Any, List, Optional
import asyncio
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class DeepStreamIntegration:
    """
    Интеграция с NVIDIA DeepStream для развертывания оптимизированных моделей
    в реальном времени инференса на edge устройствах
    """
    
    def __init__(self):
        self.initialized = False
        self.active_pipelines: Dict[str, Dict] = {}
        self.config = {
            "deepstream_sdk_version": "6.4",
            "default_config_path": "/opt/deepstream/configs",
            "output_formats": ["kafka", "redis", "file", "rtsp"],
            "supported_codecs": ["h264", "h265", "vp8", "vp9"]
        }
        
        logger.info("DeepStreamIntegration initialized")
    
    async def initialize(self):
        """Инициализация интеграции с DeepStream"""
        
        # Проверка доступности DeepStream
        try:
            # Здесь может быть проверка установки DeepStream
            # и доступности необходимых библиотек
            
            self.initialized = True
            logger.info("🎬 DeepStream integration initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize DeepStream integration: {e}")
            raise
    
    async def configure_pipeline(self, model_path: str, stream_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Конфигурация DeepStream pipeline для модели
        """
        
        if not self.initialized:
            raise RuntimeError("DeepStream integration not initialized")
        
        pipeline_id = f"pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        logger.info(f"🎬 Configuring DeepStream pipeline {pipeline_id} for model {model_path}")
        
        # Создание конфигурации pipeline
        deepstream_config = {
            "pipeline": {
                "id": pipeline_id,
                "model": {
                    "path": model_path,
                    "engine": "tensorrt",
                    "precision": "fp16",
                    "batch_size": stream_config.get("batch_size", 1),
                    "interval": stream_config.get("interval", 1),
                    "gpu_id": stream_config.get("gpu_id", 0)
                },
                "streams": self._configure_streams(stream_config.get("streams", [])),
                "inference": {
                    "batch_size": stream_config.get("batch_size", 1),
                    "interval": stream_config.get("interval", 1),
                    "bbox_border_width": stream_config.get("bbox_border_width", 3),
                    "bbox_border_color": stream_config.get("bbox_border_color", [0, 255, 0])
                },
                "output": self._configure_output(stream_config),
                "tracking": stream_config.get("tracking", {
                    "enabled": True,
                    "tracker_width": 640,
                    "tracker_height": 384,
                    "ll_lib_file": "/opt/deepstream/lib/libnvds_mot_klt.so"
                }),
                "analytics": stream_config.get("analytics", {
                    "enabled": False,
                    "config_file": ""
                })
            }
        }
        
        # Генерация конфигурационного файла
        config_content = self._generate_deepstream_config(deepstream_config)
        
        # Сохранение pipeline в активные
        self.active_pipelines[pipeline_id] = {
            "config": deepstream_config,
            "config_content": config_content,
            "status": "configured",
            "created_at": datetime.now(),
            "model_path": model_path
        }
        
        logger.info(f"✅ DeepStream pipeline {pipeline_id} configured")
        
        return {
            "status": "configured",
            "pipeline_id": pipeline_id,
            "config": deepstream_config,
            "config_file": config_content,
            "deployment_ready": True
        }
    
    def _configure_streams(self, streams: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Конфигурация входных потоков"""
        
        configured_streams = []
        
        for i, stream in enumerate(streams):
            stream_config = {
                "id": i,
                "enable": True,
                "type": stream.get("type", "uri"),
                "uri": stream.get("uri", ""),
                "num-sources": stream.get("num_sources", 1),
                "gpu-id": stream.get("gpu_id", 0),
                "cudadec-memtype": stream.get("cudadec_memtype", 0)
            }
            
            # Конфигурация для RTSP потоков
            if stream.get("type") == "rtsp":
                stream_config.update({
                    "rtsp-reconnect-interval-sec": stream.get("reconnect_interval", 30),
                    "rtsp-reconnect-attempts": stream.get("reconnect_attempts", 10)
                })
            
            # Конфигурация для файлов
            elif stream.get("type") == "file":
                stream_config.update({
                    "loop": stream.get("loop", True)
                })
            
            configured_streams.append(stream_config)
        
        return configured_streams
    
    def _configure_output(self, stream_config: Dict[str, Any]) -> Dict[str, Any]:
        """Конфигурация вывода"""
        
        output_type = stream_config.get("output_type", "kafka")
        output_config = {
            "type": output_type,
            "enable": True
        }
        
        match output_type:
            case "kafka":
                output_config.update({
                    "brokers": stream_config.get("output_endpoint", "kafka:9092"),
                    "topic": stream_config.get("kafka_topic", "deepstream-analytics"),
                    "proto-lib": "/opt/deepstream/lib/libnvds_kafka_proto.so"
                })
            
            case "redis":
                output_config.update({
                    "address": stream_config.get("output_endpoint", "redis:6379"),
                    "attach-sys-ts": stream_config.get("attach_sys_ts", True),
                    "proto-lib": "/opt/deepstream/lib/libnvds_redis_proto.so"
                })
            
            case "file":
                output_config.update({
                    "output-file": stream_config.get("output_file", "/tmp/deepstream_output.txt"),
                    "format": stream_config.get("file_format", "json")
                })
            
            case "rtsp":
                output_config.update({
                    "rtsp-port": stream_config.get("rtsp_port", 5400),
                    "udp-port": stream_config.get("udp_port", 5401),
                    "codec": stream_config.get("codec", "h264")
                })
        
        return output_config
    
    def _generate_deepstream_config(self, config: Dict[str, Any]) -> str:
        """Генерация конфигурационного файла DeepStream"""
        
        pipeline = config["pipeline"]
        streams = pipeline["streams"]
        model = pipeline["model"]
        inference = pipeline["inference"]
        output = pipeline["output"]
        tracking = pipeline.get("tracking", {})
        
        # Базовая конфигурация приложения
        config_lines = [
            "[application]",
            "enable-perf-measurement=1",
            "perf-measurement-interval-sec=5",
            "",
            "[tiled-display]",
            "enable=1",
            f"rows={len(streams)}",
            "columns=1",
            "width=1280",
            "height=720",
            "gpu-id=0",
            "nvbuf-memory-type=0",
            ""
        ]
        
        # Конфигурация источников
        for i, stream in enumerate(streams):
            config_lines.extend([
                f"[source{i}]",
                f"enable={int(stream.get('enable', True))}",
                f"type={stream.get('type', 'uri')}",
                f"uri={stream.get('uri', '')}",
                f"num-sources={stream.get('num-sources', 1)}",
                f"gpu-id={stream.get('gpu-id', 0)}",
                f"cudadec-memtype={stream.get('cudadec-memtype', 0)}",
                ""
            ])
        
        # Конфигурация primary GIE (GPU Inference Engine)
        config_lines.extend([
            "[primary-gie]",
            "enable=1",
            f"gpu-id={model.get('gpu_id', 0)}",
            f"batch-size={inference.get('batch_size', 1)}",
            f"interval={inference.get('interval', 0)}",
            f"bbox-border-width{inference.get('bbox_border_width', 3)}=3",
            f"bbox-border-color{inference.get('bbox_border_width', 3)}=0;255;0",
            f"nvbuf-memory-type=0",
            f"interval={inference.get('interval', 0)}",
            f"gie-unique-id=1",
            f"model-engine-file={model.get('path', '')}",
            f"labelfile-path={model.get('labels_path', '')}",
            f"output-tensor-meta=1",
            f"output-bbox-meta=1",
            ""
        ])
        
        # Конфигурация трекера (если включен)
        if tracking.get("enabled", False):
            config_lines.extend([
                "[tracker]",
                "enable=1",
                f"tracker-width={tracking.get('tracker_width', 640)}",
                f"tracker-height={tracking.get('tracker_height', 384)}",
                f"ll-lib-file={tracking.get('ll_lib_file', '/opt/deepstream/lib/libnvds_mot_klt.so')}",
                f"ll-config-file={tracking.get('ll_config_file', '')}",
                f"tracker-width={tracking.get('tracker_width', 640)}",
                f"tracker-height={tracking.get('tracker_height', 384)}",
                ""
            ])
        
        # Конфигурация OSD (On Screen Display)
        config_lines.extend([
            "[osd]",
            "enable=1",
            "gpu-id=0",
            "border-width=1",
            "text-size=15",
            "text-color=1;1;1;1;",
            "text-bg-color=0.3;0.3;0.3;1",
            "font=Serif",
            "show-clock=0",
            "clock-x-offset=800",
            "clock-y-offset=820",
            "clock-text-size=12",
            "clock-color=1;0;0;0",
            "nvbuf-memory-type=0",
            ""
        ])
        
        # Конфигурация вывода
        output_type = output.get("type", "kafka")
        
        match output_type:
            case "kafka":
                config_lines.extend([
                    "[msg-converter]",
                    "enable=1",
                    "msg-conv-config=dstest5_msgconv_config.txt",
                    "msg-conv-payload-type=0",
                    "msg-conv-comp-id=0",
                    "",
                    "[kafka-sink]",
                    "enable=1",
                    f"brokers={output.get('brokers', 'kafka:9092')}",
                    f"topic={output.get('topic', 'deepstream-analytics')}",
                    "proto-lib=/opt/deepstream/lib/libnvds_kafka_proto.so",
                    "msg2p-lib=/opt/deepstream/lib/libnvds_msgconv.so",
                    "config-file=/opt/deepstream/config/dstest5_msgconv_config.txt",
                    ""
                ])
            
            case "redis":
                config_lines.extend([
                    "[msg-converter]",
                    "enable=1",
                    "msg-conv-config=dstest5_msgconv_config.txt",
                    "msg-conv-payload-type=0",
                    "msg-conv-comp-id=0",
                    "",
                    "[redis-sink]",
                    "enable=1",
                    f"attach-sys-ts={int(output.get('attach_sys_ts', True))}",
                    f"address={output.get('address', 'redis:6379')}",
                    "proto-lib=/opt/deepstream/lib/libnvds_redis_proto.so",
                    "msg2p-lib=/opt/deepstream/lib/libnvds_msgconv.so",
                    "config-file=/opt/deepstream/config/dstest5_msgconv_config.txt",
                    ""
                ])
        
        return "\n".join(config_lines)
    
    async def deploy_pipeline(self, pipeline_id: str, deployment_config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Развертывание DeepStream pipeline
        """
        
        if pipeline_id not in self.active_pipelines:
            raise ValueError(f"Pipeline {pipeline_id} not found")
        
        pipeline = self.active_pipelines[pipeline_id]
        
        logger.info(f"🚀 Deploying DeepStream pipeline {pipeline_id}")
        
        # Здесь может быть логика развертывания через Kubernetes
        # или запуск на edge устройствах
        
        deployment_manifest = {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {
                "name": f"deepstream-{pipeline_id}",
                "namespace": "aios-deepstream",
                "labels": {
                    "app": "deepstream",
                    "pipeline": pipeline_id
                }
            },
            "spec": {
                "replicas": 1,
                "selector": {
                    "matchLabels": {
                        "app": "deepstream",
                        "pipeline": pipeline_id
                    }
                },
                "template": {
                    "metadata": {
                        "labels": {
                            "app": "deepstream",
                            "pipeline": pipeline_id
                        }
                    },
                    "spec": {
                        "containers": [{
                            "name": "deepstream",
                            "image": "nvcr.io/nvidia/deepstream:6.4-devel",
                            "command": ["/opt/deepstream/deepstream-app"],
                            "args": [f"-c /configs/deepstream_{pipeline_id}.cfg"],
                            "volumeMounts": [
                                {
                                    "name": "config-volume",
                                    "mountPath": "/configs"
                                },
                                {
                                    "name": "model-volume",
                                    "mountPath": "/models"
                                }
                            ],
                            "resources": {
                                "requests": {
                                    "cpu": "2",
                                    "memory": "4Gi",
                                    "nvidia.com/gpu": 1
                                },
                                "limits": {
                                    "nvidia.com/gpu": 1
                                }
                            },
                            "env": [
                                {"name": "CUDA_VISIBLE_DEVICES", "value": "0"}
                            ]
                        }],
                        "volumes": [
                            {
                                "name": "config-volume",
                                "configMap": {
                                    "name": f"deepstream-config-{pipeline_id}"
                                }
                            },
                            {
                                "name": "model-volume",
                                "persistentVolumeClaim": {
                                    "claimName": "tao-models-pvc"
                                }
                            }
                        ],
                        "nodeSelector": {
                            "accelerator": "nvidia-tesla"
                        }
                    }
                }
            }
        }
        
        # ConfigMap для конфигурации
        configmap_manifest = {
            "apiVersion": "v1",
            "kind": "ConfigMap",
            "metadata": {
                "name": f"deepstream-config-{pipeline_id}",
                "namespace": "aios-deepstream"
            },
            "data": {
                f"deepstream_{pipeline_id}.cfg": pipeline["config_content"]
            }
        }
        
        # Service для доступа к pipeline (если нужно)
        service_manifest = {
            "apiVersion": "v1",
            "kind": "Service",
            "metadata": {
                "name": f"deepstream-{pipeline_id}",
                "namespace": "aios-deepstream",
                "labels": {
                    "app": "deepstream",
                    "pipeline": pipeline_id
                }
            },
            "spec": {
                "selector": {
                    "app": "deepstream",
                    "pipeline": pipeline_id
                },
                "ports": [{
                    "port": 8554,
                    "targetPort": 8554,
                    "protocol": "TCP",
                    "name": "rtsp"
                }],
                "type": "ClusterIP"
            }
        }
        
        # Обновление статуса pipeline
        pipeline["status"] = "deploying"
        pipeline["deployment_manifest"] = deployment_manifest
        pipeline["configmap_manifest"] = configmap_manifest
        pipeline["service_manifest"] = service_manifest
        pipeline["deployed_at"] = datetime.now()
        
        logger.info(f"✅ DeepStream pipeline {pipeline_id} deployment manifests generated")
        
        return {
            "status": "deployment_manifests_generated",
            "pipeline_id": pipeline_id,
            "deployment": deployment_manifest,
            "configmap": configmap_manifest,
            "service": service_manifest
        }
    
    async def get_pipeline_status(self, pipeline_id: str) -> Dict[str, Any]:
        """Получение статуса pipeline"""
        
        if pipeline_id not in self.active_pipelines:
            raise ValueError(f"Pipeline {pipeline_id} not found")
        
        pipeline = self.active_pipelines[pipeline_id]
        
        # Здесь может быть проверка статуса через Kubernetes API
        # или другие методы мониторинга
        
        return {
            "pipeline_id": pipeline_id,
            "status": pipeline["status"],
            "created_at": pipeline["created_at"].isoformat(),
            "deployed_at": pipeline.get("deployed_at", "").isoformat() if pipeline.get("deployed_at") else None,
            "model_path": pipeline["model_path"],
            "config": pipeline["config"]
        }
    
    async def list_pipelines(self) -> List[Dict[str, Any]]:
        """Список всех pipeline"""
        
        pipelines = []
        
        for pipeline_id, pipeline in self.active_pipelines.items():
            pipelines.append({
                "pipeline_id": pipeline_id,
                "status": pipeline["status"],
                "created_at": pipeline["created_at"].isoformat(),
                "model_path": pipeline["model_path"]
            })
        
        return pipelines
    
    async def stop_pipeline(self, pipeline_id: str) -> Dict[str, Any]:
        """Остановка pipeline"""
        
        if pipeline_id not in self.active_pipelines:
            raise ValueError(f"Pipeline {pipeline_id} not found")
        
        logger.info(f"🛑 Stopping DeepStream pipeline {pipeline_id}")
        
        # Здесь может быть логика остановки через Kubernetes API
        
        self.active_pipelines[pipeline_id]["status"] = "stopped"
        self.active_pipelines[pipeline_id]["stopped_at"] = datetime.now()
        
        return {
            "status": "stopped",
            "pipeline_id": pipeline_id,
            "stopped_at": self.active_pipelines[pipeline_id]["stopped_at"].isoformat()
        }
    
    async def delete_pipeline(self, pipeline_id: str) -> Dict[str, Any]:
        """Удаление pipeline"""
        
        if pipeline_id not in self.active_pipelines:
            raise ValueError(f"Pipeline {pipeline_id} not found")
        
        logger.info(f"🗑️ Deleting DeepStream pipeline {pipeline_id}")
        
        # Сначала останавливаем
        if self.active_pipelines[pipeline_id]["status"] == "running":
            await self.stop_pipeline(pipeline_id)
        
        # Удаляем из активных
        del self.active_pipelines[pipeline_id]
        
        return {
            "status": "deleted",
            "pipeline_id": pipeline_id
        }
    
    async def get_status(self) -> Dict[str, Any]:
        """Получение статуса всей системы DeepStream"""
        
        return {
            "initialized": self.initialized,
            "active_pipelines": len(self.active_pipelines),
            "pipelines": await self.list_pipelines(),
            "config": self.config
        }
    
    async def cleanup(self):
        """Очистка ресурсов"""
        
        logger.info("DeepStream integration cleanup completed")
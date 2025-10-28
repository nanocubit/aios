# 🤖 NVIDIA TAO Toolkit Integration in AIOS

Полноценная интеграция NVIDIA TAO Toolkit в AIOS для автоматизации MLOps цикла.

## 📋 Оглавление

- [Обзор](#обзор)
- [Архитектура](#архитектура)
- [Установка](#установка)
- [Быстрый старт](#быстрый-старт)
- [Компоненты](#компоненты)
- [Использование](#использование)
- [Примеры](#примеры)
- [Мониторинг](#мониторинг)
- [Конфигурация](#конфигурация)
- [Troubleshooting](#troubleshooting)

## 🎯 Обзор

AIOS TAO Integration обеспечивает:

✅ **Автоматизированный MLOps цикл:**
- 🎯 ModelOps Agent для управления обучением и оптимизацией
- 🔄 Полный workflow от данных до production
- ⚡ GPU-ускоренное обучение через TAO API
- 🏗️ Автоматический деплой оптимизированных моделей

✅ **NVIDIA TAO Toolkit Features:**
- 🤖 Готовые foundation модели (ResNet, YOLO, UNet, etc.)
- 📉 Transfer learning и fine-tuning
- 🔧 Оптимизация моделей (pruning, quantization)
- 🚀 Экспорт в TensorRT/ONNX
- 🌐 DeepStream интеграция для edge инференса

✅ **Enterprise MLOps:**
- 📊 Мониторинг метрик обучения и производительности
- 🔄 Автоматические триггеры переобучения
- 🏥 Health checks TAO сервисов
- 📈 Grafana dashboards для визуализации

## 🏗️ Арххитектура

```
┌─────────────────────────────────────────────────────────────┐
│                    AIOS Ecosystem                      │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────────────────┐   │
│  │   CLI Tools     │  │     Web UI                 │   │
│  │                 │  │                             │   │
│  │ • tao deploy   │  │ • Model Management          │   │
│  │ • tao train    │  │ • Pipeline Monitoring       │   │
│  │ • tao pipeline  │  │ • Metrics Dashboard         │   │
│  └─────────────────┘  └─────────────────────────────┘   │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐   │
│  │           MLOps Workflow Coordinator              │   │
│  │                                                 │   │
│  │ • Pipeline Orchestration                         │   │
│  │ • Stage Dependencies                             │   │
│  │ • Error Handling                                │   │
│  │ • Progress Tracking                              │   │
│  └─────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────────────────┐   │
│  │ TAO ModelOps   │  │    DeepStream             │   │
│  │ Agent          │  │ Integration               │   │
│  │                 │  │                             │   │
│  │ • Training      │  │ • Real-time Inference      │   │
│  │ • Optimization  │  │ • Stream Processing        │   │
│  │ • Export        │  │ • Edge Deployment         │   │
│  └─────────────────┘  └─────────────────────────────┘   │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐   │
│  │            NVIDIA TAO Toolkit API                │   │
│  │                                                 │   │
│  │ • Model Training                                 │   │
│  │ • Model Optimization                            │   │
│  │ • Model Export                                 │   │
│  │ • NGC Integration                              │   │
│  └─────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐   │
│  │           Infrastructure Layer                    │   │
│  │                                                 │   │
│  │ • Kubernetes Cluster                            │   │
│  │ • GPU Nodes                                    │   │
│  │ • Storage (PV/PVC)                             │   │
│  │ • Networking                                   │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## 🚀 Установка

### Требования

- Kubernetes 1.20+
- NVIDIA GPU с драйверами 470+
- Helm 3.0+
- kubectl
- NGC API ключ

### Установка через Helm

1. **Добавление репозитория:**
```bash
helm repo add aios https://charts.aios.io
helm repo update
```

2. **Создание namespace:**
```bash
kubectl create namespace aios-tao
```

3. **Создание секрета с NGC API ключом:**
```bash
kubectl create secret generic ngc-secret \
  --from-literal=apiKey=YOUR_NGC_API_KEY \
  -n aios-tao
```

4. **Установка TAO Toolkit:**
```bash
helm install tao-toolkit aios/tao-toolkit \
  --namespace aios-tao \
  --set global.ngc_api_key=YOUR_NGC_API_KEY \
  --set tao_api.enabled=true \
  --set monitoring.enabled=true
```

### Установка из исходников

```bash
# Клонирование репозитория
git clone https://github.com/aios/aios.git
cd aios

# Установка Python зависимостей
pip install -r requirements.txt

# Установка AIOS с TAO интеграцией
pip install -e .

# Развертывание в Kubernetes
helm install tao-toolkit ./charts/tao-toolkit \
  --namespace aios-tao \
  --values charts/tao-toolkit/values.yaml
```

## ⚡ Быстрый старт

### 1. Развертывание TAO сервисов

```bash
aios tao deploy --namespace aios-tao --ngc-api-key $NGC_API_KEY
```

### 2. Обучение модели

```bash
aios tao train \
  --dataset /datasets/coco \
  --model resnet50 \
  --epochs 100 \
  --batch-size 32 \
  --ngc-api-key $NGC_API_KEY
```

### 3. Запуск полного MLOps pipeline

```bash
aios tao pipeline \
  --dataset /datasets/medical \
  --model unet \
  --device jetson \
  --auto-deploy \
  --ngc-api-key $NGC_API_KEY \
  --watch
```

### 4. Настройка DeepStream

```bash
aios tao deepstream \
  --model /models/optimized/yolov4.engine \
  --stream-uri rtsp://camera.local:554/stream \
  --output-type kafka \
  --output-endpoint kafka:9092 \
  --ngc-api-key $NGC_API_KEY
```

## 🧩 Компоненты

### TAO ModelOps Agent

Основной агент для управления MLOps циклом:

```python
from aios.agents.tao_modelops_agent import TAOModelOpsAgent, TAOTrainingConfig

# Инициализация агента
agent = TAOModelOpsAgent(
    tao_api_url="http://tao-api:3000",
    ngc_api_key="your_ngc_api_key"
)

await agent.initialize()

# Конфигурация обучения
config = TAOTrainingConfig(
    dataset_path="/datasets/coco",
    model_architecture=TAOModelArchitecture.RESNET50,
    epochs=100,
    batch_size=32
)

# Запуск обучения
result = await agent.train_model(config)
```

### MLOps Workflow Coordinator

Координатор для управления полным циклом:

```python
from aios.workflows.mlops_workflow import MLOpsWorkflowCoordinator, MLOpsWorkflowConfig

# Инициализация координатора
coordinator = MLOpsWorkflowCoordinator()

# Конфигурация workflow
config = MLOpsWorkflowConfig(
    dataset_path="/datasets/medical",
    model_architecture="unet",
    target_device="jetson",
    auto_deploy=True
)

# Запуск workflow
result = await coordinator.execute_workflow("workflow_001", config)
```

### DeepStream Integration

Интеграция с NVIDIA DeepStream:

```python
from aios.integration.tao_integration import AIOSTAOIntegration

# Инициализация интеграции
integration = AIOSTAOIntegration()
await integration.initialize("http://tao-api:3000", "ngc_api_key")

# Конфигурация DeepStream
stream_config = {
    "streams": [{"uri": "rtsp://camera.local:554/stream"}],
    "output_type": "kafka",
    "output_endpoint": "kafka:9092"
}

# Настройка pipeline
result = await integration.integrate_with_deepstream(
    model_path="/models/optimized/yolov4.engine",
    stream_config=stream_config
)
```

## 📊 Использование

### CLI Команды

#### Развертывание
```bash
# Развернуть TAO сервисы
aios tao deploy --namespace aios-tao --ngc-api-key $NGC_API_KEY

# Генерация манифестов без деплоя
aios tao deploy --dry-run --namespace aios-tao
```

#### Обучение моделей
```bash
# Базовое обучение
aios tao train --dataset /data/images --model resnet50 --epochs 100

# С кастомными гиперпараметрами
aios tao train \
  --dataset /data/medical \
  --model unet \
  --epochs 200 \
  --batch-size 8 \
  --learning-rate 0.0005
```

#### MLOps Pipeline
```bash
# Полный pipeline
aios tao pipeline \
  --dataset /data/coco \
  --model yolov4 \
  --device jetson \
  --auto-deploy

# С кастомными параметрами
aios tao pipeline \
  --dataset /data/medical \
  --model unet \
  --device jetson \
  --pruning-ratio 0.4 \
  --export-format tensorrt
```

#### Мониторинг
```bash
# Статус системы
aios tao status

# Статус конкретной задачи
aios tao status --task-id training_001

# Список моделей
aios tao models --architecture resnet

# Список workflow
aios tao workflows --status running
```

### Python API

#### Базовое использование
```python
import asyncio
from aios.integration.tao_integration import AIOSTAOIntegration

async def main():
    # Инициализация
    integration = AIOSTAOIntegration()
    await integration.initialize(
        tao_api_url="http://tao-api:3000",
        ngc_api_key="your_ngc_api_key"
    )
    
    # Обучение модели
    config = {
        "dataset_path": "/datasets/coco",
        "model_architecture": "resnet50",
        "hyperparameters": {"epochs": 100, "batch_size": 32}
    }
    
    result = await integration.execute_mlops_workflow(config)
    print(f"Training result: {result}")
    
    await integration.cleanup()

asyncio.run(main())
```

#### Продвинутое использование
```python
from aios.workflows.mlops_workflow import MLOpsWorkflowCoordinator
from aios.monitoring.tao_metrics import TAOMetrics

# Настройка мониторинга
metrics = TAOMetrics()

# Создание координатора
coordinator = MLOpsWorkflowCoordinator()

# Добавление обработчиков событий
async def on_stage_completed(data):
    print(f"Stage {data['stage']} completed with metrics: {data['metrics']}")

coordinator.add_event_handler("stage_completed", on_stage_completed)

# Запуск workflow
config = MLOpsWorkflowConfig(
    dataset_path="/datasets/medical",
    model_architecture="unet",
    target_device="jetson",
    validation_metrics=["accuracy", "dice_coefficient"]
)

result = await coordinator.execute_workflow("medical_001", config)
```

## 📈 Примеры

### Медицинская диагностика

```python
# Обучение модели для сегментации медицинских изображений
medical_config = {
    "dataset_path": "/datasets/medical_scans",
    "model_architecture": "unet",
    "target_device": "dgx",
    "validation_metrics": ["accuracy", "dice_coefficient", "iou"],
    "hyperparameters": {
        "epochs": 200,
        "batch_size": 8,
        "learning_rate": 0.0001
    }
}

result = await integration.execute_mlops_workflow(medical_config)
```

### Промышленная инспекция

```python
# Обучение YOLO для детекции дефектов
inspection_config = {
    "dataset_path": "/datasets/industrial_defects",
    "model_architecture": "yolov4",
    "target_device": "jetson",
    "auto_deploy": True,
    "pruning_ratio": 0.5,
    "target_devices": ["jetson-01", "jetson-02", "jetson-03"]
}

result = await integration.execute_mlops_workflow(inspection_config)
```

### Автономные системы

```python
# Обучение для автономного вождения
autonomous_config = {
    "dataset_path": "/datasets/driving_scenes",
    "model_architecture": "efficientnet",
    "target_device": "jetson",
    "export_format": "tensorrt",
    "optimization_level": "high",
    "deepstream_config": {
        "streams": [{"uri": "rtsp://camera.front:554/stream"}],
        "output_type": "kafka",
        "tracking": {"enabled": True}
    }
}

result = await integration.execute_mlops_workflow(autonomous_config)
```

## 📊 Мониторинг

### Метрики

TAO Integration собирает следующие метрики:

#### Обучение
- `tao_training_requests_total` - общее количество запросов на обучение
- `tao_training_duration_seconds` - распределение времени обучения
- `tao_model_accuracy` - точность моделей
- `tao_training_loss` - loss во время обучения

#### Оптимизация
- `tao_optimization_requests_total` - запросы оптимизации
- `tao_model_size_reduction_ratio` - сжатие моделей
- `tao_inference_speedup_ratio` - ускорение инференса

#### Система
- `tao_gpu_utilization_percent` - утилизация GPU
- `tao_active_tasks` - активные задачи
- `tao_task_queue_size` - размер очереди задач

### Grafana Dashboard

```bash
# Импорт дашборда
kubectl apply -f monitoring/grafana-dashboard.yaml
```

Дашборд включает:
- 📊 Обзор системы TAO
- 🎯 Метрики обучения
- ⚡ Производительность GPU
- 🔄 Статусы workflow
- 📦 Размеры моделей

### Алерты

Примеры алертов:

```yaml
groups:
  - name: tao_alerts
    rules:
      - alert: TAOAPIDown
        expr: up{job="tao-api"} == 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "TAO API is down"
      
      - alert: TrainingTaskFailed
        expr: increase(tao_training_tasks_failed_total[5m]) > 0
        for: 1m
        labels:
          severity: warning
        annotations:
          summary: "Training task failed"
```

## ⚙️ Конфигурация

### Helm Values

Основные параметры конфигурации:

```yaml
# values.yaml
global:
  ngc_api_key: "your_ngc_api_key"
  registry: "nvcr.io/nvidia/tao"
  tao_version: "5.5.0"

tao_api:
  replicaCount: 3
  resources:
    requests:
      cpu: "4"
      memory: "16Gi"
      nvidia.com/gpu: 2
    limits:
      nvidia.com/gpu: 4

monitoring:
  enabled: true
  prometheus:
    enabled: true
  grafana:
    enabled: true

mlops_workflows:
  automated_training:
    enabled: true
    triggers:
      - type: "cron"
        schedule: "0 2 * * *"
```

### Environment Variables

```bash
# NGC API ключ
export NGC_API_KEY="your_ngc_api_key"

# URL TAO API
export TAO_API_URL="http://tao-api:3000"

# Уровень логирования
export LOG_LEVEL="INFO"

# Namespace
export AIOS_NAMESPACE="aios-tao"
```

### Конфигурация моделей

```yaml
# model_configs.yaml
models:
  resnet50:
    architecture: "resnet"
    input_size: [224, 224]
    pretrained: true
    hyperparameters:
      epochs: 100
      batch_size: 32
      learning_rate: 0.001
  
  yolov4:
    architecture: "yolov4"
    input_size: [416, 416]
    pretrained: true
    hyperparameters:
      epochs: 150
      batch_size: 16
      learning_rate: 0.0001
```

## 🔧 Troubleshooting

### Общие проблемы

#### 1. NGC API ключ не работает
```bash
# Проверка ключа
curl -H "Authorization: Bearer $NGC_API_KEY" \
  https://api.ngc.nvidia.com/v2/users/me

# Обновление секрета
kubectl create secret generic ngc-secret \
  --from-literal=apiKey=$NGC_API_KEY \
  -n aios-tao --dry-run -o yaml | kubectl apply -f -
```

#### 2. GPU не доступны
```bash
# Проверка GPU нод
kubectl get nodes -l accelerator=nvidia-tesla

# Проверка GPU на нодах
kubectl describe node <gpu-node-name> | grep nvidia.com/gpu
```

#### 3. TAO API не отвечает
```bash
# Проверка подов
kubectl get pods -n aios-tao

# Логи пода
kubectl logs -f deployment/tao-toolkit-api -n aios-tao

# Порт форвардинг для локального теста
kubectl port-forward svc/tao-toolkit-api-service 3000:3000 -n aios-tao
```

### Логирование

#### Включение debug логов
```yaml
# values.yaml
tao_api:
  env:
    - name: LOG_LEVEL
      value: "DEBUG"
```

#### Просмотр логов
```bash
# Все компоненты TAO
kubectl logs -n aios-tao -l app.kubernetes.io/component=tao-api

# Конкретный под
kubectl logs -f deployment/tao-toolkit-api-<pod-hash> -n aios-tao

# MLOps workflow
kubectl logs -n aios-agents -l app=aios-modelops-agent
```

### Производительность

#### Оптимизация GPU использования
```yaml
# Настройка GPU fraction
tao_api:
  env:
    - name: CUDA_MEMORY_FRACTION
      value: "0.8"
    - name: CUDA_ALLOW_GROWTH
      value: "true"
```

#### Настройка ресурсов
```yaml
# Оптимальные ресурсы для разных сценариев
tao_api:
  resources:
    requests:
      # Для обучения ResNet50
      cpu: "4"
      memory: "16Gi"
      nvidia.com/gpu: 2
      
      # Для обучения YOLOv4
      cpu: "8"
      memory: "32Gi"
      nvidia.com/gpu: 4
```

## 📚 Дополнительные ресурсы

- [NVIDIA TAO Toolkit Documentation](https://docs.nvidia.com/tao/)
- [AIOS Documentation](https://docs.aios.io/)
- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [Helm Documentation](https://helm.sh/docs/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)

## 🤝 Поддержка

- GitHub Issues: [aios/aios](https://github.com/aios/aios/issues)
- Документация: [docs.aios.io](https://docs.aios.io/)
- Сообщество: [Discord](https://discord.gg/aios)
- Email: support@aios.io

---

**AIOS TAO Integration** - автоматизированный MLOps для NVIDIA TAO Toolkit 🚀
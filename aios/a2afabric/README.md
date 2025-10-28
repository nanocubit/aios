# A2A Fabric - Agent-to-Agent Fabric System

[![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](https://github.com/aios/a2afabric)
[![Coverage](https://img.shields.io/badge/coverage-90%25-brightgreen.svg)](https://codecov.io/gh/aios/a2afabric)

A2A Fabric - это комплексная система для оркестрации AI-агентов и рабочих процессов, построенная на основе событийно-ориентированной архитектуры. Система обеспечивает масштабируемую, отказоустойчивую и безопасную платформу для распределенного выполнения задач.

## 🚀 Ключевые возможности

### 🔄 Событийно-ориентированная коммуникация
- **EventBus**: Асинхронная система обмена сообщениями между агентами
- **Topic-based подписки**: Гибкая маршрутизация событий
- **Persistence**: Сохранение и воспроизведение истории событий
- **Метрики**: Встроенный сбор метрик производительности

### 🤡 Управление агентами
- **Базовый класс Agent**: Фундамент для создания кастомных агентов
- **Lifecycle management**: Полный жизненный цикл агентов
- **State management**: Управление состояниями агентов
- **Error handling**: Отказоустойчивая обработка ошибок

### 📊 Оркестрация рабочих процессов
- **WorkflowScheduler**: Интеллектуальная оркестрация рабочих процессов
- **TaskManager**: Управление выполнением задач
- **DAGExecutor**: Выполнение направленных ациклических графов
- **Resource optimization**: Оптимизация использования ресурсов

### 💾 Управление состоянием
- **StateStore**: Постоянное хранение состояний
- **Множественные бэкенды**: Memory, File, Redis
- **TTL поддержка**: Автоматическое истечение срока хранения
- **Versioning**: Версионирование состояний

### 🔒 Безопасность
- **SecurityManager**: Комплексное управление безопасностью
- **Аутентификация**: Проверка подлинности пользователей
- **Авторизация**: Управление доступом на основе ролей
- **Шифрование**: Защита данных в покое и при передаче

### 📈 Мониторинг и наблюдаемость
- **MonitorAgent**: Системный мониторинг
- **Метрики**: Сбор и анализ производительности
- **Health checks**: Проверка работоспособности компонентов
- **Alerts**: Генерация уведомлений о проблемах

## 🏗️ Архитектура

```
┌─────────────────────────────────────────────────────────────┐
│                    A2A Fabric System                   │
├─────────────────────────────────────────────────────────────┤
│  Application Layer                                      │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐  │
│  │ User Apps   │ │ Web UI      │ │ CLI Tools   │  │
│  └─────────────┘ └─────────────┘ └─────────────┘  │
├─────────────────────────────────────────────────────────────┤
│  Agent Layer                                          │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐  │
│  │PlannerAgent │ │ExecutorAgent│ │MonitorAgent │  │
│  └─────────────┘ └─────────────┘ └─────────────┘  │
├─────────────────────────────────────────────────────────────┤
│  Core Layer                                           │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐  │
│  │ EventBus    │ │ Runtime     │ │StateStore   │  │
│  └─────────────┘ └─────────────┘ └─────────────┘  │
├─────────────────────────────────────────────────────────────┤
│  Orchestration Layer                                   │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐  │
│  │WorkflowSch  │ │TaskManager  │ │DAGExecutor  │  │
│  └─────────────┘ └─────────────┘ └─────────────┘  │
├─────────────────────────────────────────────────────────────┤
│  Security Layer                                       │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐  │
│  │SecurityMgr  │ │Authenticator│ │ Authorizer  │  │
│  └─────────────┘ └─────────────┘ └─────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 🚀 Быстрый старт

### Установка

```bash
# Установка из PyPI
pip install a2afabric

# Или установка из исходного кода
git clone https://github.com/aios/a2afabric.git
cd a2afabric
pip install -r requirements.txt
pip install -e .
```

### Базовое использование

```python
import asyncio
from a2afabric import A2AFabricSystem

async def main():
    # Создание и запуск системы
    system = A2AFabricSystem()
    await system.initialize()
    await system.start()

if __name__ == "__main__":
    asyncio.run(main())
```

### Запуск с конфигурацией

```bash
# Запуск с конфигурацией по умолчанию
python main.py

# Запуск с кастомной конфигурацией
python main.py --config config/production.json

# Запуск с демонстрацией
python main.py --demo

# Проверка статуса системы
python main.py --status
```

## 📖 Примеры использования

### 1. Создание кастомного агента

```python
from a2afabric.core.agentbase import Agent
from a2afabric.core.a2abus import Event

class CustomAgent(Agent):
    """Кастомный агент для обработки данных."""
    
    async def onevent(self, event: Event):
        """Обработка входящих событий."""
        if event.topic == "data_processing":
            data = event.payload.get('data')
            result = await self.process_data(data)
            
            # Отправка результата
            await self.emit("processing_result", {
                'task_id': event.payload.get('task_id'),
                'result': result
            })
    
    async def process_data(self, data):
        """Обработка данных."""
        # Ваша логика обработки
        await asyncio.sleep(1)  # Симуляция обработки
        return {'processed': True, 'data': data}

# Регистрация агента
agent = CustomAgent("data_processor", event_bus)
await agent.initialize()
```

### 2. Создание рабочего процесса

```python
from a2afabric.orchestration.workflowscheduler import Workflow, Task

# Определение рабочего процесса
workflow = Workflow(
    id="data_pipeline",
    name="Data Processing Pipeline",
    description="Pipeline for data processing and analysis",
    tasks=[
        Task(
            id="extract",
            name="Extract Data",
            task_type="data_processing",
            parameters={'operation': 'extract'}
        ),
        Task(
            id="transform",
            name="Transform Data", 
            task_type="data_processing",
            parameters={'operation': 'transform'},
            dependencies=['extract']
        ),
        Task(
            id="analyze",
            name="Analyze Data",
            task_type="analysis",
            parameters={'analysis_type': 'statistical'},
            dependencies=['transform']
        )
    ]
)

# Отправка рабочего процесса на выполнение
await workflow_scheduler.submit_workflow(workflow)
```

### 3. Мониторинг системы

```python
# Получение метрик системы
metrics = await event_bus.publish("monitoring_request", {
    'type': 'system_metrics'
})

# Проверка здоровья компонентов
health_status = await event_bus.publish("monitoring_request", {
    'type': 'health_status'
})

# Получение активных алертов
alerts = await event_bus.publish("monitoring_request", {
    'type': 'alerts'
})
```

## ⚙️ Конфигурация

### Базовая конфигурация

```json
{
  "runtime": {
    "max_agents": 100,
    "heartbeat_interval": 30.0,
    "health_check_interval": 60.0,
    "metrics_collection_interval": 10.0,
    "enable_persistence": false,
    "enable_security": true,
    "enable_monitoring": true
  },
  "event_bus": {
    "max_history_size": 1000,
    "persistence_enabled": false
  },
  "state_store": {
    "backend_type": "memory",
    "auto_cleanup_interval": 300.0
  },
  "agents": {
    "planner": {
      "enabled": true,
      "max_concurrent_tasks": 5
    },
    "executor": {
      "enabled": true,
      "max_concurrent_tasks": 10
    },
    "monitor": {
      "enabled": true,
      "monitoring_interval": 30.0,
      "health_check_interval": 60.0
    }
  },
  "logging": {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  }
}
```

### Конфигурация для продакшена

```json
{
  "runtime": {
    "max_agents": 1000,
    "heartbeat_interval": 15.0,
    "health_check_interval": 30.0,
    "metrics_collection_interval": 5.0,
    "enable_persistence": true,
    "enable_security": true,
    "enable_monitoring": true
  },
  "state_store": {
    "backend_type": "redis",
    "redis_url": "redis://redis-cluster:6379",
    "auto_cleanup_interval": 600.0
  },
  "event_bus": {
    "max_history_size": 10000,
    "persistence_enabled": true
  },
  "security": {
    "authentication_enabled": true,
    "authorization_enabled": true,
    "encryption_enabled": true
  }
}
```

## 🐳 Docker развертывание

### Сборка образа

```bash
docker build -t a2afabric:latest .
```

### Запуск контейнера

```bash
# Базовый запуск
docker run -p 8080:8080 a2afabric:latest

# Запуск с конфигурацией
docker run -p 8080:8080 \
  -v $(pwd)/config:/app/config \
  a2afabric:latest \
  --config /app/config/production.json

# Запуск с Redis
docker run -p 8080:8080 \
  --link redis:redis \
  a2afabric:latest \
  --config /app/config/redis.json
```

### Docker Compose

```yaml
version: '3.8'
services:
  a2afabric:
    build: .
    ports:
      - "8080:8080"
    environment:
      - REDIS_URL=redis://redis:6379
    depends_on:
      - redis
    volumes:
      - ./config:/app/config
  
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

volumes:
  redis_data:
```

## ☸️ Kubernetes развертывание

### Базовое развертывание

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: a2afabric
spec:
  replicas: 3
  selector:
    matchLabels:
      app: a2afabric
  template:
    metadata:
      labels:
        app: a2afabric
    spec:
      containers:
      - name: a2afabric
        image: a2afabric:latest
        ports:
        - containerPort: 8080
        env:
        - name: REDIS_URL
          value: "redis://redis-service:6379"
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
---
apiVersion: v1
kind: Service
metadata:
  name: a2afabric-service
spec:
  selector:
    app: a2afabric
  ports:
  - port: 8080
    targetPort: 8080
  type: LoadBalancer
```

### Helm Chart

```bash
# Установка Helm чарта
helm install a2afabric ./deployments/helm/

# Обновление
helm upgrade a2afabric ./deployments/helm/

# Удаление
helm uninstall a2afabric
```

## 🧪 Тестирование

### Запуск тестов

```bash
# Запуск всех тестов
pytest

# Запуск с покрытием
pytest --cov=a2afabric --cov-report=html

# Запуск конкретного теста
pytest tests/test_eventbus.py

# Запуск с определенной меткой
pytest -m "not slow"
```

### Написание тестов

```python
import pytest
from a2afabric.core.a2abus import EventBus

@pytest.mark.asyncio
async def test_event_bus_publish_subscribe():
    """Тест публикации и подписки на события."""
    bus = EventBus()
    
    # Подписка на событие
    received_event = None
    async def handler(event):
        nonlocal received_event
        received_event = event
    
    bus.subscribe("test_topic", handler)
    
    # Публикация события
    await bus.publish("test_topic", {"message": "test"})
    
    # Проверка получения
    assert received_event is not None
    assert received_event.payload["message"] == "test"
```

## 📊 Мониторинг и метрики

### Системные метрики

A2A Fabric собирает следующие метрики:

- **Производительность**: Время выполнения задач, пропускная способность
- **Ресурсы**: Использование CPU, памяти, диска
- **События**: Количество обработанных событий, ошибки
- **Агенты**: Количество активных агентов, их состояния
- **Рабочие процессы**: Статусы выполнения, время выполнения

### Интеграция с Prometheus

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'a2afabric'
    static_configs:
      - targets: ['a2afabric:8080']
    metrics_path: '/metrics'
```

### Интеграция с Grafana

```json
{
  "dashboard": {
    "title": "A2A Fabric Monitoring",
    "panels": [
      {
        "title": "Event Throughput",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(a2afabric_events_total[5m])"
          }
        ]
      },
      {
        "title": "Active Agents",
        "type": "singlestat",
        "targets": [
          {
            "expr": "a2afabric_agents_active"
          }
        ]
      }
    ]
  }
}
```

## 🔒 Безопасность

### Аутентификация

```python
# Настройка аутентификации
security_config = {
    "authentication": {
        "type": "jwt",
        "secret": "your-secret-key",
        "algorithm": "HS256",
        "expiry": "24h"
    }
}
```

### Авторизация

```python
# Настройка авторизации
authorization_config = {
    "authorization": {
        "type": "rbac",
        "policies": [
            {
                "role": "admin",
                "permissions": ["*"]
            },
            {
                "role": "user", 
                "permissions": ["read", "execute"]
            }
        ]
    }
}
```

### Шифрование

```python
# Настройка шифрования
encryption_config = {
    "encryption": {
        "algorithm": "AES-256-GCM",
        "key_rotation": "30d",
        "at_rest": true,
        "in_transit": true
    }
}
```

## 🚀 Производительность

### Оптимизация

1. **Асинхронность**: Используйте async/await для I/O операций
2. **Кэширование**: Включите кэширование для частых операций
3. **Пулирование**: Используйте пулы соединений и ресурсов
4. **Батчинг**: Группируйте операции для уменьшения накладных расходов
5. **Мониторинг**: Следите за метриками производительности

### Масштабирование

```python
# Горизонтальное масштабирование
scaling_config = {
    "scaling": {
        "type": "horizontal",
        "min_instances": 2,
        "max_instances": 10,
        "target_cpu": 70,
        "target_memory": 80
    }
}
```

## 🤝 Сообщество и вклад

### Как внести вклад

1. **Форкните репозиторий**
2. **Создайте ветку функции**
3. **Внесите изменения**
4. **Добавьте тесты**
5. **Отправьте Pull Request**

### Руководство по вкладу

- Следуйте [PEP 8](https://www.python.org/dev/peps/pep-0008/) для стиля кода
- Добавьте тесты для новой функциональности
- Обновите документацию
- Убедитесь, что все тесты проходят

### Каналы связи

- **GitHub Issues**: [Сообщить о проблеме](https://github.com/aios/a2afabric/issues)
- **GitHub Discussions**: [Задать вопрос](https://github.com/aios/a2afabric/discussions)
- **Email**: team@a2afabric.org

## 📚 Документация

- [Архитектура](docs/ARCHITECTURE.md)
- [API Reference](docs/API.md)
- [Руководство по развертыванию](docs/DEPLOYMENT.md)
- [Руководство для разработчиков](docs/DEVELOPMENT.md)

## 📄 Лицензия

Этот проект лицензирован под [MIT License](LICENSE).

## 🙏 Благодарности

- Команде AIOS за поддержку и руководство
- Сообществу открытого кода за вклады
- Всем пользователям за обратную связь

---

**A2A Fabric** - Построение будущего распределенных AI систем! 🚀

[![GitHub stars](https://img.shields.io/github/stars/aios/a2afabric.svg?style=social&label=Star)](https://github.com/aios/a2afabric)
[![GitHub forks](https://img.shields.io/github/forks/aios/a2afabric.svg?style=social&label=Fork)](https://github.com/aios/a2afabric/fork)
[![GitHub issues](https://img.shields.io/github/issues/aios/a2afabric.svg)](https://github.com/aios/a2afabric/issues)
[![GitHub pull requests](https://img.shields.io/github/issues-pr/aios/a2afabric.svg)](https://github.com/aios/a2afabric/pulls)
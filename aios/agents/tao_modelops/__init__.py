"""
AIOS TAO ModelOps Agent

Модуль для интеграции NVIDIA TAO Toolkit в AIOS экосистему.
Обеспечивает автоматизацию MLOps цикла: обучение, оптимизация и деплоймент моделей.
"""

from .tao_modelops_agent import (
    TAOModelOpsAgent,
    TAOTaskType,
    TAOModelArchitecture,
    TAOTrainingConfig
)

__all__ = [
    "TAOModelOpsAgent",
    "TAOTaskType", 
    "TAOModelArchitecture",
    "TAOTrainingConfig"
]

__version__ = "1.0.0"
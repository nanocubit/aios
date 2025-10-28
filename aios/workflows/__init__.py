"""
AIOS Workflows

Модули для управления workflow и оркестрации процессов в AIOS.
"""

from .mlops_workflow import (
    MLOpsWorkflowCoordinator,
    MLOpsStage,
    MLOpsWorkflowConfig
)

__all__ = [
    "MLOpsWorkflowCoordinator",
    "MLOpsStage",
    "MLOpsWorkflowConfig"
]

__version__ = "1.0.0"
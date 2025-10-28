"""
A2A Fabric Structure Generator

This script automatically generates the complete A2A Fabric project structure
with all necessary files, directories, and configurations.
"""

import os
import json
import argparse
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime


class A2AFabricStructureGenerator:
    """
    Generator for A2A Fabric project structure.
    
    Creates complete directory structure with all necessary files:
    - Core components
    - Agent implementations
    - Storage modules
    - Orchestration components
    - Security modules
    - Configuration files
    - Documentation
    - Tests
    """
    
    def __init__(self, base_path: str = "."):
        """
        Initialize structure generator.
        
        Args:
            base_path: Base path for project structure
        """
        self.base_path = Path(base_path)
        self.created_files = []
        self.created_dirs = []
    
    def generate_structure(self, include_examples: bool = True,
                       include_tests: bool = True,
                       include_docs: bool = True):
        """
        Generate complete A2A Fabric structure.
        
        Args:
            include_examples: Include example files
            include_tests: Include test files
            include_docs: Include documentation files
        """
        print("Generating A2A Fabric project structure...")
        
        # Create directory structure
        self._create_directory_structure()
        
        # Create core files
        self._create_core_files()
        
        # Create agent files
        self._create_agent_files()
        
        # Create storage files
        self._create_storage_files()
        
        # Create orchestration files
        self._create_orchestration_files()
        
        # Create security files
        self._create_security_files()
        
        # Create configuration files
        self._create_config_files()
        
        # Create example files
        if include_examples:
            self._create_example_files()
        
        # Create test files
        if include_tests:
            self._create_test_files()
        
        # Create documentation files
        if include_docs:
            self._create_documentation_files()
        
        # Create utility files
        self._create_utility_files()
        
        # Print summary
        self._print_summary()
    
    def _create_directory_structure(self):
        """Create the complete directory structure."""
        directories = [
            "a2afabric",
            "a2afabric/core",
            "a2afabric/agents",
            "a2afabric/storage",
            "a2afabric/orchestration",
            "a2afabric/security",
            "a2afabric/examples",
            "a2afabric/tests",
            "a2afabric/tests/core",
            "a2afabric/tests/agents",
            "a2afabric/tests/storage",
            "a2afabric/tests/orchestration",
            "a2afabric/tests/security",
            "a2afabric/config",
            "a2afabric/docs",
            "a2afabric/scripts",
            "a2afabric/deployments",
            "a2afabric/deployments/docker",
            "a2afabric/deployments/kubernetes",
            "a2afabric/deployments/helm"
        ]
        
        for directory in directories:
            dir_path = self.base_path / directory
            dir_path.mkdir(parents=True, exist_ok=True)
            self.created_dirs.append(str(dir_path))
            
            # Create __init__.py files for Python packages
            if directory.startswith("a2afabric/") and not directory.startswith("a2afabric/deployments"):
                init_file = dir_path / "__init__.py"
                if not init_file.exists():
                    init_file.write_text('"""A2A Fabric package."""\n')
                    self.created_files.append(str(init_file))
    
    def _create_core_files(self):
        """Create core component files."""
        core_files = {
            "a2afabric/core/__init__.py": self._get_core_init_content(),
            "a2afabric/core/a2abus.py": self._get_eventbus_content(),
            "a2afabric/core/agentbase.py": self._get_agentbase_content(),
            "a2afabric/core/runtime.py": self._get_runtime_content()
        }
        
        for file_path, content in core_files.items():
            full_path = self.base_path / file_path
            full_path.write_text(content)
            self.created_files.append(str(full_path))
    
    def _create_agent_files(self):
        """Create agent implementation files."""
        agent_files = {
            "a2afabric/agents/__init__.py": self._get_agents_init_content(),
            "a2afabric/agents/planneragent.py": self._get_planneragent_content(),
            "a2afabric/agents/executoragent.py": self._get_executoragent_content(),
            "a2afabric/agents/monitoragent.py": self._get_monitoragent_content()
        }
        
        for file_path, content in agent_files.items():
            full_path = self.base_path / file_path
            full_path.write_text(content)
            self.created_files.append(str(full_path))
    
    def _create_storage_files(self):
        """Create storage module files."""
        storage_files = {
            "a2afabric/storage/__init__.py": self._get_storage_init_content(),
            "a2afabric/storage/statestore.py": self._get_statestore_content(),
            "a2afabric/storage/cachemanager.py": self._get_cachemanager_content(),
            "a2afabric/storage/datastore.py": self._get_datastore_content()
        }
        
        for file_path, content in storage_files.items():
            full_path = self.base_path / file_path
            full_path.write_text(content)
            self.created_files.append(str(full_path))
    
    def _create_orchestration_files(self):
        """Create orchestration component files."""
        orchestration_files = {
            "a2afabric/orchestration/__init__.py": self._get_orchestration_init_content(),
            "a2afabric/orchestration/workflowscheduler.py": self._get_workflowscheduler_content(),
            "a2afabric/orchestration/taskmanager.py": self._get_taskmanager_content(),
            "a2afabric/orchestration/dagexecutor.py": self._get_dagexecutor_content()
        }
        
        for file_path, content in orchestration_files.items():
            full_path = self.base_path / file_path
            full_path.write_text(content)
            self.created_files.append(str(full_path))
    
    def _create_security_files(self):
        """Create security module files."""
        security_files = {
            "a2afabric/security/__init__.py": self._get_security_init_content(),
            "a2afabric/security/securitymanager.py": self._get_securitymanager_content(),
            "a2afabric/security/authenticator.py": self._get_authenticator_content(),
            "a2afabric/security/authorizer.py": self._get_authorizer_content(),
            "a2afabric/security/encryptor.py": self._get_encryptor_content()
        }
        
        for file_path, content in security_files.items():
            full_path = self.base_path / file_path
            full_path.write_text(content)
            self.created_files.append(str(full_path))
    
    def _create_config_files(self):
        """Create configuration files."""
        config_files = {
            "a2afabric/config/default.json": self._get_default_config_content(),
            "a2afabric/config/development.json": self._get_development_config_content(),
            "a2afabric/config/production.json": self._get_production_config_content()
        }
        
        for file_path, content in config_files.items():
            full_path = self.base_path / file_path
            full_path.write_text(content)
            self.created_files.append(str(full_path))
    
    def _create_example_files(self):
        """Create example files."""
        example_files = {
            "a2afabric/examples/basic_workflow.py": self._get_basic_workflow_example(),
            "a2afabric/examples/custom_agent.py": self._get_custom_agent_example(),
            "a2afabric/examples/data_pipeline.py": self._get_data_pipeline_example()
        }
        
        for file_path, content in example_files.items():
            full_path = self.base_path / file_path
            full_path.write_text(content)
            self.created_files.append(str(full_path))
    
    def _create_test_files(self):
        """Create test files."""
        test_files = {
            "a2afabric/tests/__init__.py": '"""A2A Fabric test package."""\n',
            "a2afabric/tests/conftest.py": self._get_conftest_content(),
            "a2afabric/tests/test_eventbus.py": self._get_eventbus_test_content(),
            "a2afabric/tests/test_agentbase.py": self._get_agentbase_test_content(),
            "a2afabric/tests/test_runtime.py": self._get_runtime_test_content(),
            "a2afabric/tests/test_statestore.py": self._get_statestore_test_content(),
            "a2afabric/tests/test_workflowscheduler.py": self._get_workflowscheduler_test_content()
        }
        
        for file_path, content in test_files.items():
            full_path = self.base_path / file_path
            full_path.write_text(content)
            self.created_files.append(str(full_path))
    
    def _create_documentation_files(self):
        """Create documentation files."""
        doc_files = {
            "a2afabric/docs/README.md": self._get_readme_content(),
            "a2afabric/docs/ARCHITECTURE.md": self._get_architecture_content(),
            "a2afabric/docs/API.md": self._get_api_content(),
            "a2afabric/docs/DEPLOYMENT.md": self._get_deployment_content(),
            "a2afabric/docs/DEVELOPMENT.md": self._get_development_content()
        }
        
        for file_path, content in doc_files.items():
            full_path = self.base_path / file_path
            full_path.write_text(content)
            self.created_files.append(str(full_path))
    
    def _create_utility_files(self):
        """Create utility files."""
        utility_files = {
            "a2afabric/main.py": self._get_main_content(),
            "a2afabric/requirements.txt": self._get_requirements_content(),
            "a2afabric/setup.py": self._get_setup_content(),
            "a2afabric/pyproject.toml": self._get_pyproject_content(),
            "a2afabric/.gitignore": self._get_gitignore_content(),
            "a2afabric/LICENSE": self._get_license_content()
        }
        
        for file_path, content in utility_files.items():
            full_path = self.base_path / file_path
            full_path.write_text(content)
            self.created_files.append(str(full_path))
    
    def _print_summary(self):
        """Print generation summary."""
        print("\n" + "="*60)
        print("A2A Fabric Structure Generation Complete!")
        print("="*60)
        print(f"Directories created: {len(self.created_dirs)}")
        print(f"Files created: {len(self.created_files)}")
        print("\nCreated directories:")
        for directory in self.created_dirs:
            print(f"  {directory}")
        print("\nCreated files:")
        for file_path in self.created_files:
            print(f"  {file_path}")
        print("\nNext steps:")
        print("1. Review the generated structure")
        print("2. Customize configuration files in config/")
        print("3. Install dependencies: pip install -r requirements.txt")
        print("4. Run the system: python main.py")
        print("5. Check examples/ for usage examples")
        print("="*60)
    
    # Content generation methods
    def _get_core_init_content(self) -> str:
        return '''"""
A2A Fabric Core Components

This module contains the core components of the A2A Fabric system:
- EventBus: Event-driven communication between agents
- Agent: Base class for all agents
- Runtime: Core runtime system for agent management
"""

from .a2abus import EventBus
from .agentbase import Agent
from .runtime import A2AFabricRuntime

__all__ = ['EventBus', 'Agent', 'A2AFabricRuntime']
'''
    
    def _get_agents_init_content(self) -> str:
        return '''"""
A2A Fabric Agents

This module contains example agents for A2A Fabric system:
- PlannerAgent: Planning and coordination agent
- ExecutorAgent: Task execution agent
- MonitorAgent: Monitoring and metrics agent
"""

from .planneragent import PlannerAgent
from .executoragent import ExecutorAgent
from .monitoragent import MonitorAgent

__all__ = ['PlannerAgent', 'ExecutorAgent', 'MonitorAgent']
'''
    
    def _get_storage_init_content(self) -> str:
        return '''"""
A2A Fabric Storage Components

This module contains storage and state management components for the A2A Fabric system:
- StateStore: Persistent state management
- CacheManager: In-memory caching
- DataStore: Data persistence and retrieval
"""

from .statestore import StateStore
from .cachemanager import CacheManager
from .datastore import DataStore

__all__ = ['StateStore', 'CacheManager', 'DataStore']
'''
    
    def _get_orchestration_init_content(self) -> str:
        return '''"""
A2A Fabric Orchestration Components

This module contains orchestration components for the A2A Fabric system:
- WorkflowScheduler: Workflow orchestration and scheduling
- TaskManager: Task management and execution
- DAGExecutor: Directed Acyclic Graph execution
"""

from .workflowscheduler import WorkflowScheduler
from .taskmanager import TaskManager
from .dagexecutor import DAGExecutor

__all__ = ['WorkflowScheduler', 'TaskManager', 'DAGExecutor']
'''
    
    def _get_security_init_content(self) -> str:
        return '''"""
A2A Fabric Security Components

This module contains security components for the A2A Fabric system:
- SecurityManager: Overall security management
- Authenticator: Authentication and identity verification
- Authorizer: Authorization and access control
- Encryptor: Data encryption and decryption
"""

from .securitymanager import SecurityManager
from .authenticator import Authenticator
from .authorizer import Authorizer
from .encryptor import Encryptor

__all__ = ['SecurityManager', 'Authenticator', 'Authorizer', 'Encryptor']
'''
    
    def _get_default_config_content(self) -> str:
        config = {
            "runtime": {
                "max_agents": 100,
                "heartbeat_interval": 30.0,
                "health_check_interval": 60.0,
                "metrics_collection_interval": 10.0,
                "enable_persistence": False,
                "enable_security": True,
                "enable_monitoring": True
            },
            "event_bus": {
                "max_history_size": 1000,
                "persistence_enabled": False
            },
            "state_store": {
                "backend_type": "memory",
                "auto_cleanup_interval": 300.0
            },
            "agents": {
                "planner": {
                    "enabled": True,
                    "max_concurrent_tasks": 5
                },
                "executor": {
                    "enabled": True,
                    "max_concurrent_tasks": 10
                },
                "monitor": {
                    "enabled": True,
                    "monitoring_interval": 30.0,
                    "health_check_interval": 60.0
                }
            },
            "logging": {
                "level": "INFO",
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            }
        }
        return json.dumps(config, indent=2)
    
    def _get_requirements_content(self) -> str:
        return '''# A2A Fabric Dependencies
asyncio-mqtt>=0.11.0
redis>=4.5.0
psutil>=5.9.0
networkx>=2.8.0
matplotlib>=3.6.0
pydantic>=1.10.0
cryptography>=3.4.0
jwt>=1.3.0
pytest>=7.2.0
pytest-asyncio>=0.21.0
pytest-cov>=4.0.0
black>=22.0.0
flake8>=5.0.0
mypy>=0.991
'''
    
    def _get_setup_content(self) -> str:
        return '''from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="a2afabric",
    version="1.0.0",
    author="A2A Fabric Team",
    author_email="team@a2afabric.org",
    description="Agent-to-Agent Fabric System for AI Workflows",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/aios/a2afabric",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.2.0",
            "pytest-asyncio>=0.21.0",
            "pytest-cov>=4.0.0",
            "black>=22.0.0",
            "flake8>=5.0.0",
            "mypy>=0.991",
        ],
    },
    entry_points={
        "console_scripts": [
            "a2afabric=a2afabric.main:main",
        ],
    },
)
'''
    
    def _get_pyproject_content(self) -> str:
        return '''[build-system]
requires = ["setuptools>=45", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "a2afabric"
version = "1.0.0"
description = "Agent-to-Agent Fabric System for AI Workflows"
readme = "README.md"
requires-python = ">=3.8"
license = {text = "MIT"}
authors = [
    {name = "A2A Fabric Team", email = "team@a2afabric.org"},
]
keywords = ["ai", "agents", "workflow", "orchestration", "fabric"]
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Operating System :: OS Independent",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.8",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
]
dependencies = [
    "asyncio-mqtt>=0.11.0",
    "redis>=4.5.0",
    "psutil>=5.9.0",
    "networkx>=2.8.0",
    "matplotlib>=3.6.0",
    "pydantic>=1.10.0",
    "cryptography>=3.4.0",
    "jwt>=1.3.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.2.0",
    "pytest-asyncio>=0.21.0",
    "pytest-cov>=4.0.0",
    "black>=22.0.0",
    "flake8>=5.0.0",
    "mypy>=0.991",
]

[project.scripts]
a2afabric = "a2afabric.main:main"

[tool.black]
line-length = 88
target-version = ['py38']

[tool.mypy]
python_version = "3.8"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = "--cov=a2afabric --cov-report=html --cov-report=term-missing"
'''
    
    def _get_gitignore_content(self) -> str:
        return '''# Byte-compiled / optimized / DLL files
__pycache__/
*.py[cod]
*$py.class

# C extensions
*.so

# Distribution / packaging
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
pip-wheel-metadata/
share/python-wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# PyInstaller
*.manifest
*.spec

# Installer logs
pip-log.txt
pip-delete-this-directory.txt

# Unit test / coverage reports
htmlcov/
.tox/
.nox/
.coverage
.coverage.*
.cache
nosetests.xml
coverage.xml
*.cover
*.py,cover
.hypothesis/
.pytest_cache/

# Translations
*.mo
*.pot

# Django stuff:
*.log
local_settings.py
db.sqlite3
db.sqlite3-journal

# Flask stuff:
instance/
.webassets-cache

# Scrapy stuff:
.scrapy

# Sphinx documentation
docs/_build/

# PyBuilder
target/

# Jupyter Notebook
.ipynb_checkpoints

# IPython
profile_default/
ipython_config.py

# pyenv
.python-version

# pipenv
Pipfile.lock

# PEP 582
__pypackages__/

# Celery stuff
celerybeat-schedule
celerybeat.pid

# SageMath parsed files
*.sage.py

# Environments
.env
.venv
env/
venv/
ENV/
env.bak/
venv.bak/

# Spyder project settings
.spyderproject
.spyproject

# Rope project settings
.ropeproject

# mkdocs documentation
/site

# mypy
.mypy_cache/
.dmypy.json
dmypy.json

# Pyre type checker
.pyre/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# A2A Fabric specific
state_storage/
*.log
config/local.json
'''
    
    def _get_license_content(self) -> str:
        return '''MIT License

Copyright (c) 2024 A2A Fabric Team

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
'''
    
    def _get_readme_content(self) -> str:
        return '''# A2A Fabric

Agent-to-Agent Fabric System for AI Workflows

## Overview

A2A Fabric is a comprehensive system for orchestrating AI agents and workflows. It provides:

- **Event-driven communication** between agents
- **Workflow orchestration** with dependency management
- **State management** with multiple backends
- **Security** with authentication and authorization
- **Monitoring** and metrics collection
- **Scalable architecture** for distributed systems

## Quick Start

### Installation

```bash
pip install a2afabric
```

### Basic Usage

```python
import asyncio
from a2afabric import A2AFabricSystem

async def main():
    # Create and start the system
    system = A2AFabricSystem()
    await system.initialize()
    await system.start()

if __name__ == "__main__":
    asyncio.run(main())
```

### Running with Configuration

```bash
python main.py --config config/production.json
```

### Running Demo

```bash
python main.py --demo
```

## Architecture

### Core Components

- **EventBus**: Event-driven communication system
- **Agent**: Base class for all agents
- **Runtime**: Core runtime system
- **StateStore**: Persistent state management
- **WorkflowScheduler**: Workflow orchestration
- **TaskManager**: Task execution management
- **DAGExecutor**: Directed Acyclic Graph execution

### Agents

- **PlannerAgent**: Planning and coordination
- **ExecutorAgent**: Task execution
- **MonitorAgent**: System monitoring

### Security

- **SecurityManager**: Overall security management
- **Authenticator**: Authentication and identity verification
- **Authorizer**: Authorization and access control
- **Encryptor**: Data encryption and decryption

## Configuration

See `config/default.json` for configuration options. You can create environment-specific configurations:

- `config/development.json`
- `config/production.json`

## Examples

See the `examples/` directory for usage examples:

- `basic_workflow.py`: Basic workflow example
- `custom_agent.py`: Custom agent implementation
- `data_pipeline.py`: Data pipeline workflow

## Testing

Run tests with:

```bash
pytest
```

With coverage:

```bash
pytest --cov=a2afabric
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Development Guide](docs/DEVELOPMENT.md)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For support and questions:

- Create an issue on GitHub
- Check the documentation
- Review the examples
'''
    
    # Placeholder methods for other content files
    def _get_eventbus_content(self) -> str:
        return "# EventBus implementation - see a2afabric/core/a2abus.py for full implementation"
    
    def _get_agentbase_content(self) -> str:
        return "# Agent base class - see a2afabric/core/agentbase.py for full implementation"
    
    def _get_runtime_content(self) -> str:
        return "# Runtime implementation - see a2afabric/core/runtime.py for full implementation"
    
    def _get_planneragent_content(self) -> str:
        return "# PlannerAgent implementation - see a2afabric/agents/planneragent.py for full implementation"
    
    def _get_executoragent_content(self) -> str:
        return "# ExecutorAgent implementation - see a2afabric/agents/executoragent.py for full implementation"
    
    def _get_monitoragent_content(self) -> str:
        return "# MonitorAgent implementation - see a2afabric/agents/monitoragent.py for full implementation"
    
    def _get_statestore_content(self) -> str:
        return "# StateStore implementation - see a2afabric/storage/statestore.py for full implementation"
    
    def _get_cachemanager_content(self) -> str:
        return "# CacheManager implementation - see a2afabric/storage/cachemanager.py for full implementation"
    
    def _get_datastore_content(self) -> str:
        return "# DataStore implementation - see a2afabric/storage/datastore.py for full implementation"
    
    def _get_workflowscheduler_content(self) -> str:
        return "# WorkflowScheduler implementation - see a2afabric/orchestration/workflowscheduler.py for full implementation"
    
    def _get_taskmanager_content(self) -> str:
        return "# TaskManager implementation - see a2afabric/orchestration/taskmanager.py for full implementation"
    
    def _get_dagexecutor_content(self) -> str:
        return "# DAGExecutor implementation - see a2afabric/orchestration/dagexecutor.py for full implementation"
    
    def _get_securitymanager_content(self) -> str:
        return "# SecurityManager implementation - see a2afabric/security/securitymanager.py for full implementation"
    
    def _get_authenticator_content(self) -> str:
        return "# Authenticator implementation - see a2afabric/security/authenticator.py for full implementation"
    
    def _get_authorizer_content(self) -> str:
        return "# Authorizer implementation - see a2afabric/security/authorizer.py for full implementation"
    
    def _get_encryptor_content(self) -> str:
        return "# Encryptor implementation - see a2afabric/security/encryptor.py for full implementation"
    
    def _get_development_config_content(self) -> str:
        return self._get_default_config_content()
    
    def _get_production_config_content(self) -> str:
        return self._get_default_config_content()
    
    def _get_basic_workflow_example(self) -> str:
        return '''"""
Basic Workflow Example

This example demonstrates how to create and execute a basic workflow
using the A2A Fabric system.
"""

import asyncio
from a2afabric import A2AFabricSystem

async def main():
    # Create system
    system = A2AFabricSystem()
    
    # Initialize
    await system.initialize()
    
    # Start system in background
    system_task = asyncio.create_task(system.start())
    
    # Create a planning request
    await system.event_bus.publish("planning_request", {
        'type': 'create_plan',
        'goal': 'Process and analyze data',
        'parameters': {
            'strategy': 'parallel',
            'priority': 'high'
        }
    })
    
    # Wait a bit for processing
    await asyncio.sleep(10)
    
    # Shutdown
    await system.shutdown()
    await system_task

if __name__ == "__main__":
    asyncio.run(main())
'''
    
    def _get_custom_agent_example(self) -> str:
        return '''"""
Custom Agent Example

This example demonstrates how to create a custom agent
that integrates with the A2A Fabric system.
"""

import asyncio
from a2afabric.core.agentbase import Agent
from a2afabric.core.a2abus import Event

class CustomAgent(Agent):
    """Custom agent implementation."""
    
    async def onevent(self, event: Event):
        """Handle incoming events."""
        print(f"{self.name} received event: {event.topic}")
        
        if event.topic == "custom_task":
            # Process custom task
            task_data = event.payload.get('data')
            result = await self.process_custom_task(task_data)
            
            # Send result
            await self.emit("task_result", {
                'task_id': event.payload.get('task_id'),
                'result': result
            })
    
    async def process_custom_task(self, data):
        """Process custom task data."""
        # Simulate processing
        await asyncio.sleep(1)
        
        # Return processed result
        return {
            'processed': True,
            'data': data,
            'timestamp': asyncio.get_event_loop().time()
        }

# Usage example
async def main():
    from a2afabric.core.a2abus import EventBus
    from a2afabric.core.runtime import A2AFabricRuntime
    
    # Create system components
    bus = EventBus()
    runtime = A2AFabricRuntime()
    
    # Create and register custom agent
    custom_agent = CustomAgent("custom_agent", bus)
    await custom_agent.initialize()
    await runtime.register_agent(custom_agent)
    
    # Send task to custom agent
    await bus.publish("custom_agent", {
        'type': 'custom_task',
        'task_id': 'task_001',
        'data': {'message': 'Hello from custom agent!'}
    })
    
    # Wait for processing
    await asyncio.sleep(3)

if __name__ == "__main__":
    asyncio.run(main())
'''
    
    def _get_data_pipeline_example(self) -> str:
        return '''"""
Data Pipeline Example

This example demonstrates how to create a data processing pipeline
using multiple agents and workflows in A2A Fabric.
"""

import asyncio
from a2afabric import A2AFabricSystem

async def main():
    # Create system
    system = A2AFabricSystem()
    
    # Initialize
    await system.initialize()
    
    # Start system in background
    system_task = asyncio.create_task(system.start())
    
    # Create data pipeline workflow
    pipeline_workflow = {
        'id': 'data_pipeline_001',
        'name': 'Data Processing Pipeline',
        'description': 'Process and analyze data pipeline',
        'tasks': [
            {
                'id': 'extract_data',
                'name': 'Extract Data',
                'type': 'data_processing',
                'parameters': {'operation': 'extract'},
                'dependencies': []
            },
            {
                'id': 'transform_data',
                'name': 'Transform Data',
                'type': 'data_processing',
                'parameters': {'operation': 'transform'},
                'dependencies': ['extract_data']
            },
            {
                'id': 'analyze_data',
                'name': 'Analyze Data',
                'type': 'analysis',
                'parameters': {'analysis_type': 'statistical'},
                'dependencies': ['transform_data']
            },
            {
                'id': 'generate_report',
                'name': 'Generate Report',
                'type': 'report_generation',
                'parameters': {'report_type': 'summary'},
                'dependencies': ['analyze_data']
            }
        ]
    }
    
    # Submit workflow
    await system.workflow_scheduler.submit_workflow(pipeline_workflow)
    
    # Wait for completion
    await asyncio.sleep(30)
    
    # Shutdown
    await system.shutdown()
    await system_task

if __name__ == "__main__":
    asyncio.run(main())
'''
    
    def _get_conftest_content(self) -> str:
        return '''"""
Pytest configuration and fixtures for A2A Fabric tests.
"""

import pytest
import asyncio
from a2afabric.core.a2abus import EventBus
from a2afabric.core.runtime import A2AFabricRuntime
from a2afabric.storage.statestore import StateStore, MemoryStateBackend


@pytest.fixture
def event_bus():
    """Create an event bus for testing."""
    return EventBus()


@pytest.fixture
def state_store():
    """Create a state store for testing."""
    backend = MemoryStateBackend()
    return StateStore(backend)


@pytest.fixture
def runtime(event_bus):
    """Create a runtime for testing."""
    return A2AFabricRuntime()


@pytest.fixture
async def initialized_runtime(runtime):
    """Create an initialized runtime for testing."""
    await runtime.start()
    yield runtime
    await runtime.shutdown()


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for testing."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()
'''
    
    def _get_eventbus_test_content(self) -> str:
        return '''"""
Tests for EventBus component.
"""

import pytest
import asyncio
from a2afabric.core.a2abus import EventBus, Event


@pytest.mark.asyncio
async def test_event_bus_publish_subscribe():
    """Test event publishing and subscription."""
    bus = EventBus()
    
    # Create a test event
    test_event = None
    
    async def event_handler(event):
        nonlocal test_event
        test_event = event
    
    # Subscribe to topic
    bus.subscribe("test_topic", event_handler)
    
    # Publish event
    await bus.publish("test_topic", {"message": "test"})
    
    # Wait for processing
    await asyncio.sleep(0.1)
    
    # Verify event received
    assert test_event is not None
    assert test_event.topic == "test_topic"
    assert test_event.payload["message"] == "test"


@pytest.mark.asyncio
async def test_event_bus_metrics():
    """Test event bus metrics."""
    bus = EventBus()
    
    # Publish some events
    await bus.publish("test1", {"data": "test1"})
    await bus.publish("test2", {"data": "test2"})
    
    # Get metrics
    metrics = bus.get_metrics()
    
    # Verify metrics
    assert metrics["events_published"] == 2
    assert metrics["topics_count"] >= 2
'''
    
    def _get_agentbase_test_content(self) -> str:
        return '''"""
Tests for Agent base class.
"""

import pytest
import asyncio
from a2afabric.core.agentbase import Agent, AgentState
from a2afabric.core.a2abus import EventBus


class TestAgent(Agent):
    """Test agent implementation."""
    
    async def onevent(self, event):
        """Handle test events."""
        self.test_event = event


@pytest.mark.asyncio
async def test_agent_lifecycle():
    """Test agent lifecycle."""
    bus = EventBus()
    agent = TestAgent("test_agent", bus)
    
    # Initialize agent
    await agent.initialize()
    
    # Verify state
    assert agent.state == AgentState.READY
    
    # Shutdown agent
    await agent.shutdown()
    
    # Verify state
    assert agent.state == AgentState.TERMINATED


@pytest.mark.asyncio
async def test_agent_communication():
    """Test agent communication."""
    bus = EventBus()
    agent = TestAgent("test_agent", bus)
    
    await agent.initialize()
    
    # Send event to agent
    await bus.publish("test_agent", {"message": "test"})
    
    # Wait for processing
    await asyncio.sleep(0.1)
    
    # Verify event received
    assert hasattr(agent, 'test_event')
    assert agent.test_event.payload["message"] == "test"
    
    await agent.shutdown()
'''
    
    def _get_runtime_test_content(self) -> str:
        return '''"""
Tests for Runtime component.
"""

import pytest
import asyncio
from a2afabric.core.runtime import A2AFabricRuntime
from a2afabric.core.agentbase import Agent
from a2afabric.core.a2abus import EventBus


class TestAgent(Agent):
    """Test agent implementation."""
    
    async def onevent(self, event):
        pass


@pytest.mark.asyncio
async def test_runtime_agent_registration():
    """Test agent registration."""
    runtime = A2AFabricRuntime()
    bus = EventBus()
    
    # Create test agent
    agent = TestAgent("test_agent", bus)
    await agent.initialize()
    
    # Register agent
    success = await runtime.register_agent(agent)
    
    # Verify registration
    assert success is True
    assert "test_agent" in runtime.agents
    
    await runtime.shutdown()


@pytest.mark.asyncio
async def test_runtime_status():
    """Test runtime status."""
    runtime = A2AFabricRuntime()
    
    # Get initial status
    status = runtime.get_status()
    
    # Verify status
    assert status["running"] is False
    assert status["agents_count"] == 0
'''
    
    def _get_statestore_test_content(self) -> str:
        return '''"""
Tests for StateStore component.
"""

import pytest
import asyncio
from a2afabric.storage.statestore import StateStore, MemoryStateBackend
from datetime import timedelta


@pytest.mark.asyncio
async def test_state_store_basic_operations():
    """Test basic state store operations."""
    backend = MemoryStateBackend()
    store = StateStore(backend)
    
    await store.start()
    
    # Test set and get
    await store.set("test_key", "test_value")
    value = await store.get("test_key")
    
    assert value == "test_value"
    
    # Test exists
    exists = await store.exists("test_key")
    assert exists is True
    
    # Test delete
    deleted = await store.delete("test_key")
    assert deleted is True
    
    # Test non-existent
    value = await store.get("test_key")
    assert value is None
    
    await store.stop()


@pytest.mark.asyncio
async def test_state_store_ttl():
    """Test TTL functionality."""
    backend = MemoryStateBackend()
    store = StateStore(backend)
    
    await store.start()
    
    # Set with TTL
    await store.set("ttl_key", "ttl_value", ttl=timedelta(seconds=0.1))
    
    # Should exist immediately
    value = await store.get("ttl_key")
    assert value == "ttl_value"
    
    # Wait for expiration
    await asyncio.sleep(0.2)
    
    # Should be expired
    value = await store.get("ttl_key")
    assert value is None
    
    await store.stop()
'''
    
    def _get_workflowscheduler_test_content(self) -> str:
        return '''"""
Tests for WorkflowScheduler component.
"""

import pytest
import asyncio
from a2afabric.orchestration.workflowscheduler import (
    WorkflowScheduler, Workflow, Task, TaskStatus
)
from a2afabric.core.a2abus import EventBus


@pytest.mark.asyncio
async def test_workflow_scheduler_basic():
    """Test basic workflow scheduling."""
    bus = EventBus()
    scheduler = WorkflowScheduler(bus)
    
    # Create test workflow
    workflow = Workflow(
        id="test_workflow",
        name="Test Workflow",
        description="Test workflow for testing",
        tasks=[
            Task(
                id="task1",
                name="Test Task 1",
                task_type="test",
                parameters={}
            )
        ]
    )
    
    # Register workflow
    await scheduler.register_workflow(workflow)
    
    # Verify registration
    assert "test_workflow" in scheduler.workflows
    
    # Submit workflow
    execution_id = await scheduler.submit_workflow(workflow)
    
    # Verify execution
    assert execution_id is not None
    status = await scheduler.get_workflow_status(execution_id)
    assert status is not None
    assert status["workflow_id"] == "test_workflow"
'''
    
    def _get_main_content(self) -> str:
        return '''"""
A2A Fabric Main Entry Point

This module provides the main entry point for the A2A Fabric system.
"""

import asyncio
import sys
from a2afabric import A2AFabricSystem


async def main():
    """Main entry point."""
    system = A2AFabricSystem()
    
    try:
        await system.initialize()
        await system.start()
    except KeyboardInterrupt:
        print("\\nShutdown requested by user")
    except Exception as e:
        print(f"Error: {e}")
        return 1
    finally:
        await system.shutdown()
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
'''
    
    def _get_architecture_content(self) -> str:
        return '''# A2A Fabric Architecture

## Overview

A2A Fabric is built on a modular, event-driven architecture that enables
scalable agent orchestration and workflow management.

## Core Components

### EventBus
The EventBus provides event-driven communication between all system components.
It supports:
- Topic-based subscriptions
- Event filtering and routing
- Persistence and replay
- Metrics and monitoring

### Agent System
The Agent system provides the foundation for creating and managing agents:
- Base Agent class with lifecycle management
- Event handling and communication
- State management
- Error handling and recovery

### Runtime
The Runtime manages the entire system:
- Agent registration and lifecycle
- Health monitoring
- Metrics collection
- Graceful shutdown

### State Management
State management components provide persistent storage:
- Multiple backend support (Memory, File, Redis)
- TTL support for automatic expiration
- Versioning and metadata
- Cleanup and maintenance

### Orchestration
Orchestration components manage complex workflows:
- Workflow definition and execution
- Task scheduling and management
- DAG execution with dependencies
- Resource optimization

### Security
Security components provide comprehensive protection:
- Authentication and authorization
- Data encryption and decryption
- Access control policies
- Audit logging

## Communication Patterns

### Event-Driven Communication
All components communicate through events:
- Decoupled architecture
- Asynchronous processing
- Scalable messaging
- Fault tolerance

### Agent Communication
Agents communicate through:
- Direct messaging
- Event subscriptions
- Request/response patterns
- Broadcast messaging

## Deployment Patterns

### Single-Node Deployment
All components run on a single node:
- Simplified deployment
- Shared resources
- Local communication
- Easy management

### Distributed Deployment
Components can be distributed across nodes:
- Scalability
- Resource isolation
- Fault tolerance
- Load balancing

## Extensibility

### Custom Agents
Create custom agents by extending the base Agent class:
- Implement event handling
- Add custom capabilities
- Integrate with external systems
- Contribute to workflows

### Custom Tasks
Create custom task types for specific needs:
- Implement TaskExecutor interface
- Register with workflow scheduler
- Handle specific workloads
- Provide monitoring

### Custom Storage
Implement custom storage backends:
- Extend StateBackend interface
- Support different storage systems
- Provide persistence strategies
- Handle scaling needs

## Performance Considerations

### Scalability
- Horizontal scaling through distribution
- Load balancing across agents
- Resource pooling and optimization
- Efficient event routing

### Reliability
- Fault tolerance through retries
- Circuit breaker patterns
- Health monitoring and recovery
- Graceful degradation

### Security
- Zero-trust architecture
- End-to-end encryption
- Fine-grained access control
- Comprehensive auditing

## Monitoring and Observability

### Metrics Collection
- Component-level metrics
- System-wide monitoring
- Performance tracking
- Resource utilization

### Logging
- Structured logging
- Log aggregation
- Correlation IDs
- Debugging support

### Tracing
- Distributed tracing
- Request flow tracking
- Performance analysis
- Error tracking
'''
    
    def _get_api_content(self) -> str:
        return '''# A2A Fabric API Reference

## Core API

### EventBus

#### Methods

##### `async publish(topic: str, payload: dict) -> str`
Publish an event to a topic.

**Parameters:**
- `topic`: The topic to publish to
- `payload`: The event payload data

**Returns:**
- `str`: Event ID for tracking

##### `subscribe(topic: str, handler: Callable) -> str`
Subscribe to events on a topic.

**Parameters:**
- `topic`: The topic to subscribe to
- `handler`: Event handler function

**Returns:**
- `str`: Subscription ID

##### `get_metrics() -> dict`
Get event bus metrics.

**Returns:**
- `dict`: Metrics dictionary

### Agent

#### Methods

##### `async initialize()`
Initialize the agent.

##### `async shutdown()`
Shutdown the agent gracefully.

##### `async emit(topic: str, payload: dict) -> str`
Emit an event to the event bus.

**Parameters:**
- `topic`: The topic to publish to
- `payload`: The event payload data

**Returns:**
- `str`: Event ID

##### `get_status() -> dict`
Get agent status.

**Returns:**
- `dict`: Status information

### Runtime

#### Methods

##### `async register_agent(agent: Agent) -> bool`
Register an agent with the runtime.

**Parameters:**
- `agent`: Agent instance to register

**Returns:**
- `bool`: True if registration successful

##### `async start()`
Start the runtime system.

##### `async shutdown()`
Shutdown the runtime gracefully.

##### `get_status() -> dict`
Get runtime status.

**Returns:**
- `dict`: Runtime status information

## Agent API

### PlannerAgent

#### Methods

##### `async create_plan(context: PlanningContext) -> Plan`
Create an execution plan for a goal.

**Parameters:**
- `context`: Planning context with goal and constraints

**Returns:**
- `Plan`: Generated execution plan

##### `async execute_plan(plan_id: str) -> bool`
Execute a plan by ID.

**Parameters:**
- `plan_id`: Plan ID to execute

**Returns:**
- `bool`: True if execution started

### ExecutorAgent

#### Methods

##### `async execute(task: Task, context: dict) -> Any`
Execute a task.

**Parameters:**
- `task`: Task to execute
- `context`: Execution context

**Returns:**
- `Any`: Task result

##### `get_execution_stats() -> dict`
Get execution statistics.

**Returns:**
- `dict`: Execution statistics

### MonitorAgent

#### Methods

##### `get_monitoring_stats() -> dict`
Get monitoring statistics.

**Returns:**
- `dict`: Monitoring statistics

##### `async create_alert(level: AlertLevel, message: str, source: str)`
Create an alert.

**Parameters:**
- `level`: Alert severity level
- `message`: Alert message
- `source`: Alert source

## Storage API

### StateStore

#### Methods

##### `async get(key: str) -> Any`
Get a value by key.

**Parameters:**
- `key`: State key

**Returns:**
- `Any`: Value or None if not found

##### `async set(key: str, value: Any, ttl: timedelta = None) -> bool`
Set a value with optional TTL.

**Parameters:**
- `key`: State key
- `value`: Value to store
- `ttl`: Time to live (optional)

**Returns:**
- `bool`: True if successful

##### `async delete(key: str) -> bool`
Delete a value by key.

**Parameters:**
- `key`: State key

**Returns:**
- `bool`: True if deleted

##### `async exists(key: str) -> bool`
Check if a key exists.

**Parameters:**
- `key`: State key

**Returns:**
- `bool`: True if key exists

## Orchestration API

### WorkflowScheduler

#### Methods

##### `async register_workflow(workflow: Workflow) -> bool`
Register a workflow definition.

**Parameters:**
- `workflow`: Workflow definition

**Returns:**
- `bool`: True if registered

##### `async submit_workflow(workflow: Workflow) -> str`
Submit a workflow for execution.

**Parameters:**
- `workflow`: Workflow to execute

**Returns:**
- `str`: Execution ID

##### `async get_workflow_status(execution_id: str) -> dict`
Get workflow execution status.

**Parameters:**
- `execution_id`: Execution ID

**Returns:**
- `dict`: Status information

### TaskManager

#### Methods

##### `async submit_task(task: Task, priority: TaskPriority) -> str`
Submit a task for execution.

**Parameters:**
- `task`: Task to execute
- `priority`: Task priority

**Returns:**
- `str`: Task ID

##### `get_queue_status() -> dict`
Get task queue status.

**Returns:**
- `dict`: Queue status information

### DAGExecutor

#### Methods

##### `async execute_dag(dag_id: str, nodes: dict) -> str`
Execute a DAG.

**Parameters:**
- `dag_id`: DAG identifier
- `nodes`: DAG nodes

**Returns:**
- `str`: Execution ID

##### `visualize_dag(execution_id: str) -> str`
Generate DAG visualization.

**Parameters:**
- `execution_id`: Execution ID

**Returns:**
- `str`: Base64 encoded image

## Security API

### SecurityManager

#### Methods

##### `async authenticate(credentials: dict) -> dict`
Authenticate user credentials.

**Parameters:**
- `credentials`: Authentication credentials

**Returns:**
- `dict`: Authentication result

##### `async authorize(identity: dict, resource: str, action: str) -> bool`
Authorize access to a resource.

**Parameters:**
- `identity`: User identity
- `resource`: Resource to access
- `action`: Action to perform

**Returns:**
- `bool`: True if authorized

## Event Types

### System Events

#### `runtime_started`
Emitted when the runtime starts.

#### `agent_registered`
Emitted when an agent is registered.

#### `agent_unregistered`
Emitted when an agent is unregistered.

#### `heartbeat`
Periodic heartbeat event.

### Workflow Events

#### `workflow_started`
Emitted when a workflow starts.

#### `workflow_completed`
Emitted when a workflow completes.

#### `workflow_failed`
Emitted when a workflow fails.

#### `task_started`
Emitted when a task starts.

#### `task_completed`
Emitted when a task completes.

#### `task_failed`
Emitted when a task fails.

### Agent Events

#### `planning_request`
Request for planning.

#### `execution_request`
Request for task execution.

#### `monitoring_request`
Request for monitoring data.

### Security Events

#### `authentication_request`
Request for authentication.

#### `authorization_request`
Request for authorization.

#### `security_alert`
Security alert event.

## Configuration

### Runtime Configuration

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
  }
}
```

### EventBus Configuration

```json
{
  "event_bus": {
    "max_history_size": 1000,
    "persistence_enabled": false
  }
}
```

### StateStore Configuration

```json
{
  "state_store": {
    "backend_type": "memory",
    "auto_cleanup_interval": 300.0
  }
}
```

### Agent Configuration

```json
{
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
  }
}
```

## Error Handling

### Common Error Types

- `ConfigurationError`: Invalid configuration
- `RegistrationError`: Agent registration failed
- `ExecutionError`: Task execution failed
- `AuthenticationError`: Authentication failed
- `AuthorizationError`: Authorization failed
- `StateError`: State operation failed

### Error Response Format

```json
{
  "error": {
    "type": "ErrorType",
    "message": "Error description",
    "code": "ERROR_CODE",
    "details": {}
  }
}
```

## Examples

See the `examples/` directory for complete usage examples.
'''
    
    def _get_deployment_content(self) -> str:
        return '''# A2A Fabric Deployment Guide

## Overview

This guide covers deployment options for A2A Fabric in various environments.

## Prerequisites

### System Requirements

- Python 3.8 or higher
- Memory: 512MB minimum, 2GB recommended
- CPU: 1 core minimum, 4 cores recommended
- Storage: 1GB minimum, 10GB recommended
- Network: Reliable internet connection

### Dependencies

See `requirements.txt` for complete dependency list.

## Installation

### From Source

```bash
git clone https://github.com/aios/a2afabric.git
cd a2afabric
pip install -r requirements.txt
pip install -e .
```

### From Package

```bash
pip install a2afabric
```

## Configuration

### Basic Configuration

Create a configuration file:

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

### Environment-Specific Configuration

Create environment-specific configurations:

- `config/development.json`
- `config/staging.json`
- `config/production.json`

## Deployment Options

### Single-Node Deployment

Deploy all components on a single server:

```bash
# Start with default configuration
python main.py

# Start with custom configuration
python main.py --config config/production.json

# Start with demo
python main.py --demo
```

### Docker Deployment

Build and run with Docker:

```bash
# Build image
docker build -t a2afabric .

# Run container
docker run -p 8080:8080 -v $(pwd)/config:/app/config a2afabric
```

### Kubernetes Deployment

Deploy to Kubernetes:

```bash
# Apply deployment
kubectl apply -f deployments/kubernetes/

# Check status
kubectl get pods -l app=a2afabric
```

### Helm Deployment

Deploy with Helm:

```bash
# Install chart
helm install a2afabric deployments/helm/

# Upgrade
helm upgrade a2afabric deployments/helm/

# Uninstall
helm uninstall a2afabric
```

## Production Deployment

### High Availability

For production deployment, consider:

1. **Multiple Instances**: Run multiple instances for redundancy
2. **Load Balancing**: Use a load balancer for distribution
3. **Database Backend**: Use Redis or PostgreSQL for state storage
4. **Monitoring**: Set up comprehensive monitoring
5. **Logging**: Configure centralized logging
6. **Security**: Enable all security features

### Scaling

Horizontal scaling strategies:

1. **Agent Scaling**: Add more agent instances
2. **Task Scaling**: Increase task concurrency limits
3. **Resource Scaling**: Add more CPU/memory resources
4. **Network Scaling**: Optimize network configuration

### Security

Production security considerations:

1. **Authentication**: Enable strong authentication
2. **Authorization**: Configure fine-grained access control
3. **Encryption**: Enable data encryption
4. **Network Security**: Use TLS/SSL
5. **Audit Logging**: Enable comprehensive audit trails
6. **Regular Updates**: Keep dependencies updated

## Monitoring

### Health Checks

Monitor system health:

```bash
# Check system status
python main.py --status
```

### Metrics

Collect metrics with:

- Prometheus integration
- Custom monitoring systems
- Log analysis
- Performance profiling

### Logging

Configure logging for production:

1. **Log Level**: Set appropriate log level
2. **Log Rotation**: Configure log rotation
3. **Log Aggregation**: Use centralized logging
4. **Structured Logging**: Use structured log format
5. **Correlation IDs**: Enable request tracing

## Troubleshooting

### Common Issues

1. **Port Conflicts**: Check port availability
2. **Memory Issues**: Monitor memory usage
3. **Connection Issues**: Verify network connectivity
4. **Configuration Errors**: Validate configuration files
5. **Dependency Issues**: Check dependency versions

### Debug Mode

Enable debug mode:

```bash
# Set debug log level
export LOG_LEVEL=DEBUG
python main.py
```

### Performance Tuning

Optimize performance:

1. **Concurrency**: Adjust task concurrency limits
2. **Memory**: Configure appropriate memory limits
3. **Caching**: Enable caching where appropriate
4. **Database**: Optimize database configuration
5. **Network**: Optimize network settings

## Backup and Recovery

### Data Backup

Backup important data:

1. **Configuration Files**: Backup configuration
2. **State Data**: Backup persistent state
3. **Logs**: Archive log files
4. **Metrics**: Store historical metrics

### Disaster Recovery

Plan for disaster recovery:

1. **Redundancy**: Deploy multiple instances
2. **Backup Strategy**: Regular automated backups
3. **Recovery Plan**: Document recovery procedures
4. **Testing**: Regular recovery testing

## Maintenance

### Regular Maintenance

Schedule regular maintenance:

1. **Updates**: Apply security updates
2. **Cleanup**: Clean up old data
3. **Performance**: Monitor and optimize performance
4. **Security**: Review security settings
5. **Documentation**: Keep documentation updated

### Rolling Updates

Perform rolling updates:

1. **Preparation**: Prepare update plan
2. **Testing**: Test in staging environment
3. **Rollout**: Gradual rollout to production
4. **Monitoring**: Monitor during rollout
5. **Rollback**: Prepare rollback plan
'''
    
    def _get_development_content(self) -> str:
        return '''# A2A Fabric Development Guide

## Overview

This guide covers development practices for contributing to A2A Fabric.

## Development Environment

### Setup

1. **Clone Repository**:
   ```bash
   git clone https://github.com/aios/a2afabric.git
   cd a2afabric
   ```

2. **Create Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   pip install -e .
   ```

4. **Install Development Dependencies**:
   ```bash
   pip install -e ".[dev]"
   ```

### IDE Configuration

#### VS Code

Install recommended extensions:
- Python
- Pylance
- Python Docstring Generator
- GitLens

Configure settings:
```json
{
  "python.defaultInterpreterPath": "./venv/bin/python",
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": true,
  "python.formatting.provider": "black"
}
```

#### PyCharm

Configure:
- Set Python interpreter to venv
- Enable code inspection
- Configure code style with Black
- Set up test runner

## Code Style

### Formatting

Use Black for code formatting:

```bash
# Format all files
black .

# Format specific file
black path/to/file.py
```

Configuration in `pyproject.toml`:
```toml
[tool.black]
line-length = 88
target-version = ['py38']
```

### Linting

Use flake8 for linting:

```bash
# Lint all files
flake8 .

# Lint specific file
flake8 path/to/file.py
```

### Type Checking

Use mypy for type checking:

```bash
# Type check all files
mypy a2afabric

# Type check specific file
mypy path/to/file.py
```

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=a2afabric

# Run specific test file
pytest tests/test_eventbus.py

# Run specific test
pytest tests/test_eventbus.py::test_event_bus_publish_subscribe
```

### Writing Tests

Follow testing best practices:

1. **Test Structure**:
   ```python
   import pytest
   from a2afabric.core.a2abus import EventBus
   
   @pytest.mark.asyncio
   async def test_event_bus_basic():
       bus = EventBus()
       # Test implementation
       assert True
   ```

2. **Fixtures**: Use fixtures for common setup
3. **Async Tests**: Use `@pytest.mark.asyncio` for async tests
4. **Assertions**: Use clear assertions with descriptive messages
5. **Cleanup**: Clean up resources in teardown

### Test Coverage

Maintain high test coverage:

```bash
# Generate coverage report
pytest --cov=a2afabric --cov-report=html

# View coverage in browser
open htmlcov/index.html
```

Target: >90% coverage

## Documentation

### Code Documentation

Use docstrings for all public APIs:

```python
def example_function(param1: str, param2: int) -> bool:
    """
    Example function description.
    
    Args:
        param1: Description of param1
        param2: Description of param2
        
    Returns:
        bool: Description of return value
        
    Raises:
        ValueError: When param1 is invalid
    """
    pass
```

### API Documentation

Update API documentation when changing:
- Public APIs
- Configuration options
- Event types
- Error codes

### README Updates

Keep README updated with:
- Installation instructions
- Usage examples
- Configuration options
- Troubleshooting tips

## Contributing

### Workflow

1. **Fork Repository**: Create fork on GitHub
2. **Create Branch**: Create feature branch
3. **Make Changes**: Implement your changes
4. **Add Tests**: Write tests for new functionality
5. **Update Docs**: Update documentation
6. **Run Tests**: Ensure all tests pass
7. **Submit PR**: Create pull request

### Pull Request Process

1. **Description**: Clear description of changes
2. **Testing**: Evidence of testing
3. **Documentation**: Documentation updates
4. **Review**: Address review feedback
5. **Merge**: Merge after approval

### Code Review Guidelines

Review for:
- Functionality correctness
- Code style compliance
- Test coverage
- Documentation completeness
- Performance implications
- Security considerations

## Architecture

### Design Principles

Follow these design principles:

1. **Modularity**: Keep components loosely coupled
2. **Extensibility**: Design for extension
3. **Testability**: Make code testable
4. **Performance**: Consider performance implications
5. **Security**: Design with security in mind

### Component Design

When designing components:

1. **Interfaces**: Define clear interfaces
2. **Dependencies**: Minimize dependencies
3. **Configuration**: Make configurable
4. **Error Handling**: Handle errors gracefully
5. **Logging**: Add appropriate logging

### Event Design

When designing events:

1. **Naming**: Use clear, consistent naming
2. **Payload**: Structure payload data
3. **Versioning**: Consider versioning
4. **Documentation**: Document event schemas
5. **Testing**: Test event handling

## Performance

### Profiling

Profile code for performance:

```bash
# Use cProfile
python -m cProfile -o profile.stats main.py

# Analyze with snakeviz
pip install snakeviz
snakeviz profile.stats
```

### Optimization

Optimization strategies:

1. **Async**: Use async/await appropriately
2. **Caching**: Cache expensive operations
3. **Batching**: Batch operations when possible
4. **Memory**: Manage memory efficiently
5. **Network**: Optimize network usage

### Benchmarking

Create benchmarks for:

1. **Event Processing**: Event throughput
2. **Task Execution**: Task performance
3. **Memory Usage**: Memory efficiency
4. **CPU Usage**: CPU efficiency
5. **Scalability**: Scaling behavior

## Security

### Secure Coding

Follow secure coding practices:

1. **Input Validation**: Validate all inputs
2. **Error Handling**: Don't expose sensitive info
3. **Authentication**: Use strong authentication
4. **Authorization**: Implement proper authorization
5. **Encryption**: Encrypt sensitive data

### Security Testing

Test for security issues:

1. **Input Validation**: Test with malicious inputs
2. **Authentication**: Test authentication mechanisms
3. **Authorization**: Test access controls
4. **Data Exposure**: Check for data leaks
5. **Dependencies**: Check for vulnerable dependencies

## Debugging

### Debugging Tools

Use debugging tools:

1. **Logging**: Comprehensive logging
2. **Debugging**: Use debugger breakpoints
3. **Profiling**: Profile performance issues
4. **Monitoring**: Monitor runtime behavior
5. **Tracing**: Trace request flows

### Common Issues

Debug common issues:

1. **Async Issues**: Check async/await usage
2. **Memory Leaks**: Monitor memory usage
3. **Performance**: Profile slow operations
4. **Concurrency**: Check for race conditions
5. **Resource**: Monitor resource usage

## Release Process

### Versioning

Use semantic versioning:
- **MAJOR**: Breaking changes
- **MINOR**: New features (backward compatible)
- **PATCH**: Bug fixes (backward compatible)

### Release Checklist

Before release:

1. **Tests**: All tests pass
2. **Documentation**: Documentation updated
3. **Changelog**: Update changelog
4. **Version**: Update version numbers
5. **Security**: Security review completed
6. **Performance**: Performance testing done

### Release Steps

1. **Tag**: Create git tag
2. **Build**: Build distribution
3. **Test**: Test release
4. **Publish**: Publish to PyPI
5. **Announce**: Announce release

## Resources

### Documentation

- [Python Documentation](https://docs.python.org/)
- [AsyncIO Documentation](https://docs.python.org/3/library/asyncio.html)
- [pytest Documentation](https://docs.pytest.org/)

### Tools

- [Black Code Formatter](https://black.readthedocs.io/)
- [flake8 Linter](https://flake8.pycqa.org/)
- [mypy Type Checker](https://mypy.readthedocs.io/)
- [pytest Testing](https://docs.pytest.org/)

### Community

- [GitHub Issues](https://github.com/aios/a2afabric/issues)
- [GitHub Discussions](https://github.com/aios/a2afabric/discussions)
- [Stack Overflow](https://stackoverflow.com/questions/tagged/a2afabric)

## Getting Help

### Support Channels

1. **GitHub Issues**: Report bugs and request features
2. **Discussions**: Ask questions and share ideas
3. **Documentation**: Check documentation first
4. **Examples**: Review example code

### Contributing Guidelines

1. **Start Small**: Begin with small contributions
2. **Ask Questions**: Don't hesitate to ask
3. **Learn**: Learn from code reviews
4. **Collaborate**: Work with other contributors
5. **Persist**: Keep contributing regularly
'''


def main():
    """Main entry point for structure generator."""
    parser = argparse.ArgumentParser(
        description="Generate A2A Fabric project structure"
    )
    parser.add_argument(
        "--path", "-p",
        type=str,
        default=".",
        help="Base path for project structure"
    )
    parser.add_argument(
        "--no-examples",
        action="store_true",
        help="Skip example files"
    )
    parser.add_argument(
        "--no-tests",
        action="store_true",
        help="Skip test files"
    )
    parser.add_argument(
        "--no-docs",
        action="store_true",
        help="Skip documentation files"
    )
    
    args = parser.parse_args()
    
    # Create generator
    generator = A2AFabricStructureGenerator(args.path)
    
    # Generate structure
    generator.generate_structure(
        include_examples=not args.no_examples,
        include_tests=not args.no_tests,
        include_docs=not args.no_docs
    )


if __name__ == "__main__":
    main()
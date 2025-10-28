# AIOS Project Structure

This document describes the complete directory structure and organization of the AIOS project.

## Core Directory Structure

```
aios/
├── include/                           # C++ header files
│   ├── aioscore.hpp                   # Core AIOS kernel interface
│   ├── aiosgpu.hpp                    # GPU acceleration interface
│   ├── aiossecurity.hpp               # Security and access control
│   ├── aioscircuitbreaker.hpp         # Circuit breaker pattern implementation
│   └── aiosmetrics.hpp                # Metrics and monitoring interface
├── src/                               # C++ implementation files
│   ├── core.cpp                       # Core kernel implementation
│   ├── gpu.cpp                        # GPU acceleration implementation
│   ├── security.cpp                   # Security implementation
│   ├── circuitbreaker.cpp             # Circuit breaker implementation
│   ├── metrics.cpp                    # Metrics implementation
│   ├── resources/                     # Resource management
│   │   └── gpumanager.py              # GPU resource manager
│   ├── security/                      # Security subsystem
│   │   └── securitycore.hpp           # Core security interfaces
│   └── orchestrator/                  # A2A Fabric orchestrator
│       ├── workfloworchestrator.py    # Workflow orchestration engine
│       ├── tasks.py                   # Task management
│       ├── workers.py                 # Worker pool management
│       ├── graph.py                   # DAG execution graph
│       ├── state.py                   # State management
│       └── strategies/                # Execution strategies
│           ├── base.py                # Base strategy interface
│           ├── retry.py               # Retry strategies
│           └── circuit.py            # Circuit breaker strategies
├── python/                            # Python bindings and modules
│   ├── bindings.cpp                   # PyBind11 bindings
│   ├── pyproject.toml                 # Python package configuration
│   ├── aioscorepython/                # Core Python bindings
│   │   ├── __init__.py
│   │   ├── Engine.py                  # Main execution engine
│   │   ├── GPUManager.py              # GPU management interface
│   │   ├── GPUInfo.py                 # GPU information utilities
│   │   └── ...                        # Additional core modules
│   └── aiosworkflow/                  # Workflow and orchestration
│       ├── orchestrator.py            # Python orchestrator interface
│       ├── nodes.py                   # Workflow node definitions
│       └── ...                        # Additional workflow modules
├── tests/                             # Test suites
│   ├── testcore.cpp                   # Core C++ tests
│   ├── testscheduler.py               # Scheduler tests
│   ├── testgpu.py                     # GPU functionality tests
│   ├── testsecurity.py                # Security tests
│   ├── testcircuitbreaker.py          # Circuit breaker tests
│   ├── testtasksremotecompute.py      # Remote compute tests
│   └── testnumba.py                   # Numba integration tests
├── examples/                          # Usage examples
│   ├── core_demo.cpp                  # C++ core usage example
│   ├── python_demo.py                 # Python usage example
│   └── jupyter/                       # Jupyter notebook examples
│       └── notebook.ipynb
├── benchmarks/                        # Performance benchmarks
│   ├── benchmark_core.cpp             # Core performance benchmarks
│   └── benchmark_gpu.py               # GPU performance benchmarks
├── config/                            # Configuration files
│   ├── system_config.yaml             # System-wide configuration
│   ├── gpu-config.yaml                # GPU configuration
│   ├── compliancepolicies.yaml        # Compliance and security policies
│   ├── nvidiastackconfig.yaml         # NVIDIA stack configuration
│   └── centralizedconfig.py          # Centralized configuration management
├── docs/                              # Documentation
│   ├── architecture.md                # Architecture documentation
│   ├── operations.md                  # Operations guide
│   ├── security.md                    # Security documentation
│   ├── roadmap.md                     # Project roadmap
│   ├── api.md                         # API documentation
│   └── technologychoices.md           # Technology choices and rationale
├── thirdparty/                        # Third-party dependencies
│   ├── pybind11/                      # PyBind11 for Python bindings
│   └── otherlibs/                     # Other third-party libraries
├── CMakeLists.txt                     # CMake build configuration
├── Makefile                           # Make build configuration
├── README.md                          # Project README
├── LICENSE                            # MIT License
├── .gitignore                         # Git ignore file
├── .gitattributes                     # Git attributes
└── pre-commit-config.yaml             # Pre-commit hooks configuration

# Infrastructure and Deployment (Platform Repository)
platform/
├── helm/                              # Helm charts for Kubernetes deployment
│   ├── aios-core/                     # Core AIOS deployment
│   │   ├── Chart.yaml
│   │   ├── values.yaml
│   │   └── templates/
│   │       ├── deployment.yaml
│   │       ├── service.yaml
│   │       ├── hpa.yaml
│   │       └── serviceaccount.yaml
│   ├── aios-adaptation/               # Adaptation layer deployment
│   │   ├── Chart.yaml
│   │   ├── values.yaml
│   │   └── templates/
│   │       └── ...
│   ├── aios-compute-gpu/              # GPU compute deployment
│   │   ├── Chart.yaml
│   │   └── templates/
│   │       └── ...
│   └── nvidia-aios/                   # NVIDIA AI stack integration
│       ├── Chart.yaml
│       └── templates/
│           └── ...
├── kustomize/                         # Kustomize configurations
│   └── overlays/
│       └── dev/
│           └── kustomization.yaml
├── docker-compose/                    # Docker Compose configurations
│   └── docker-compose.dgx.yml         # DGX-specific compose file
├── observability-security-governance/  # Monitoring and security stack
│   ├── otel/                          # OpenTelemetry configuration
│   │   └── collector-config.yaml
│   ├── prometheus/                    # Prometheus monitoring
│   │   ├── prometheus.yml
│   │   └── rules/
│   │       └── aios-alerts.yml
│   ├── grafana/                       # Grafana dashboards
│   │   └── dashboards/
│   │       ├── aiosoverview.json
│   │       └── gpuoverview.json
│   ├── opa/                           # Open Policy Agent
│   │   └── policies/
│   │       ├── denyprivileged.rego
│   │       ├── requirelabels.rego
│   │       └── gatekeeper/
│   │           └── ...
│   ├── falco/                         # Runtime security monitoring
│   │   └── falcoruleslocal.yaml
│   └── k8s/                           # Kubernetes monitoring resources
│       ├── namespace.yaml
│       └── servicemonitors/
│           ├── aios-adaptation-sm.yaml
│           └── aios-compute-gpu-sm.yaml

# Documentation, CI, Project Management
.github/
├── workflows/                         # GitHub Actions workflows
│   ├── ci-core.yml                    # Core CI pipeline
│   ├── ci-compute-gpu.yml             # GPU compute CI pipeline
│   ├── helm-lint.yml                  # Helm chart linting
│   ├── e2e-smoke-compose.yml          # End-to-end smoke tests
│   ├── security-scan.yml              # Security scanning
│   └── nightly-tests.yml              # Nightly test suite
├── dependabot.yml                     # Dependabot configuration
├── CODEOWNERS                         # Code ownership rules
├── CONTRIBUTING.md                    # Contribution guidelines
├── operations.md                      # Operations documentation
└── roadmap.md                         # Project roadmap

# Plugins, Transport, Runtime/CLI
aios-plugins/                          # Plugin system
├── pyproject.toml                     # Python package configuration
├── README.md                          # Plugin system documentation
├── aiosplugins/                       # Plugin implementation
│   ├── __init__.py
│   ├── sdk.py                         # Plugin SDK
│   ├── loader.py                      # Plugin loader
│   ├── registry.yaml                  # Plugin registry
│   └── examples/                      # Example plugins
│       ├── echoplugin/                # Echo plugin example
│       │   └── plugin.py
│       └── mcpprovider/               # MCP provider example
│           └── plugin.py

aios-transport/                       # Transport layer
├── pyproject.toml                     # Python package configuration
├── aiostransport/                     # Transport implementation
│   ├── mcp/                           # Model Context Protocol
│   │   ├── server.py
│   │   ├── client.py
│   │   └── schema.py
│   ├── rpc/                           # RPC implementation
│   │   └── jsonrpc.py
│   ├── ws/                            # WebSocket implementation
│   │   ├── server.py
│   │   └── client.py
│   └── tests/                         # Transport tests
│       └── testmcplocal.py

aios-runtime/                          # Runtime and CLI
├── pyproject.toml                     # Python package configuration
├── aiosruntime/                       # Runtime implementation
│   ├── cli.py                         # Command-line interface
│   ├── envcheck.py                    # Environment validation
│   ├── installer.py                   # Installation utilities
│   ├── paths.py                       # Path management
│   ├── platform.py                    # Platform detection
│   └── tests/                         # Runtime tests
│       └── testenvcheck.py
│   └── entrypoints/                   # CLI entry points
│       ├── aios.cmd                   # Windows command entry
│       └── aios                       # Unix command entry

# Policies, Infrastructure Roles, Configuration
config/                                # Global configuration
├── centralizedconfig.py               # Centralized configuration management
├── compliancepolicies.yaml             # Compliance policies
├── finops-settings.yaml               # FinOps settings
└── nvidiastackconfig.yaml             # NVIDIA stack configuration

# Examples, Services, Pipelines
examples/                              # Additional examples
├── core_demo.cpp                      # C++ core demonstration
├── python_demo.py                     # Python demonstration
├── jupyter/                           # Jupyter notebooks
│   └── notebook.ipynb
├── productionrag.py                   # Production RAG example
└── ...                                # Additional examples

# Tests
tests/                                 # Comprehensive test suite
├── testcore.cpp                       # Core functionality tests
├── testnumba.py                       # Numba integration tests
├── testapi.py                         # API tests
├── testtasksremotecompute.py          # Remote compute tests
├── testgpu.py                         # GPU functionality tests
├── testsecurity.py                    # Security tests
└── testcircuitbreaker.py              # Circuit breaker tests
```

## A2A Fabric Integration

The A2A (Agent-to-Agent) Fabric is strategically integrated as the orchestration layer for AI workflows:

### Core Components

1. **Security Layer**
   - Zero Trust Framework
   - Access Control
   - Encryption Management
   - Advanced Posture Management

2. **Resilience Layer**
   - Circuit Breaker Patterns
   - Resilience Matrix
   - Dynamic Load Balancing
   - Model Router

3. **Governance Layer**
   - Data Lineage
   - Cost Optimization
   - Advanced Governance
   - Compliance Management

4. **Orchestration Layer**
   - Workflow Orchestrator
   - Task Management
   - Worker Pool Management
   - DAG Execution

### Infrastructure Integration

- **Kubernetes Native**: Full support for K8s deployment patterns
- **Helm Charts**: Modular deployment configurations
- **GitOps**: ArgoCD integration for continuous deployment
- **Multi-Cluster**: Support for distributed deployments
- **Observability**: OpenTelemetry, Prometheus, Grafana integration

## Technology Stack

### Core Technologies
- **C++23**: Core kernel implementation
- **Python 3.14**: Python bindings and high-level interfaces
- **CUDA**: GPU acceleration
- **NUMBA**: Just-in-time compilation
- **FastAPI**: REST API framework

### Infrastructure Technologies
- **Kubernetes**: Container orchestration
- **Helm**: Package management
- **Docker**: Containerization
- **Terraform**: Infrastructure as Code
- **GitHub Actions**: CI/CD pipelines

### Monitoring and Observability
- **OpenTelemetry**: Distributed tracing
- **Prometheus**: Metrics collection
- **Grafana**: Visualization
- **OPA**: Policy engine
- **Falco**: Runtime security

### NVIDIA Integration
- **NIM**: NVIDIA Inference Microservices
- **NeMo**: Neural modules
- **RAPIDS**: GPU-accelerated data science
- **cuGraph**: GPU graph analytics

## Development Workflow

1. **Development**: Local development with Docker Compose
2. **Testing**: Comprehensive test suite with CI/CD
3. **Staging**: Kubernetes staging environment
4. **Production**: Multi-cluster production deployment
5. **Monitoring**: Full observability stack

## Security Model

- **Zero Trust**: All communications require authentication
- **Capability-Based**: Fine-grained access control
- **Isolation**: MicroVM and container isolation
- **Compliance**: ISO 27001, HIPAA, SOC 2 ready

## Performance Considerations

- **Zero-Copy**: Memory optimization for GPU operations
- **Streaming**: Large dataset processing capabilities
- **Caching**: Multi-level caching strategy
- **Auto-scaling**: Dynamic resource allocation
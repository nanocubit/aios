# AIOS Makefile
# Provides convenient targets for building, testing, and deploying AIOS

.PHONY: help build clean test install dev-setup format lint docs docker run-dev stop-dev benchmark airbyte-setup airbyte-connections data-pipeline

# Default target
help:
	@echo "AIOS Build System"
	@echo ""
	@echo "Available targets:"
	@echo "  help          - Show this help message"
	@echo "  dev-setup     - Setup development environment"
	@echo "  build         - Build the project"
	@echo "  clean         - Clean build artifacts"
	@echo "  test          - Run tests"
	@echo "  test-unit     - Run unit tests only"
	@echo "  test-integration - Run integration tests only"
	@echo "  install       - Install the project"
	@echo "  format        - Format source code"
	@echo "  lint          - Run linting tools"
	@echo "  docs          - Generate documentation"
	@echo "  docker        - Build Docker image"
	@echo "  run-dev       - Run development environment"
	@echo "  stop-dev      - Stop development environment"
	@echo "  benchmark     - Run performance benchmarks"
	@echo "  package       - Create distribution packages"
	@echo "  airbyte-setup - Setup Airbyte data ingestion"
	@echo "  airbyte-connections - Configure Airbyte connections"
	@echo "  data-pipeline - Deploy complete data pipeline"
	@echo "  platform      - Deploy full platform with Airbyte"

# Variables
BUILD_DIR ?= build
BUILD_TYPE ?= Release
INSTALL_PREFIX ?= /usr/local
PYTHON ?= python3
CMAKE ?= cmake
NPROC ?= $(shell nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 4)

# Development setup
dev-setup:
	@echo "Setting up development environment..."
	@mkdir -p $(BUILD_DIR)
	@$(PYTHON) -m pip install --upgrade pip
	@$(PYTHON) -m pip install -r requirements-dev.txt
	@$(PYTHON) -m pip install -r python/requirements.txt
	@pre-commit install
	@echo "Development environment setup complete!"

# Build targets
build:
	@echo "Building AIOS..."
	@mkdir -p $(BUILD_DIR)
	@cd $(BUILD_DIR) && $(CMAKE) -DCMAKE_BUILD_TYPE=$(BUILD_TYPE) -DCMAKE_INSTALL_PREFIX=$(INSTALL_PREFIX) ..
	@cd $(BUILD_DIR) && $(CMAKE) --build . --parallel $(NPROC)
	@echo "Build completed successfully!"

clean:
	@echo "Cleaning build artifacts..."
	@rm -rf $(BUILD_DIR)
	@rm -rf python/build
	@rm -rf python/dist
	@find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@echo "Clean completed!"

# Test targets
test: test-unit test-integration

test-unit:
	@echo "Running unit tests..."
	@cd $(BUILD_DIR) && ctest --output-on-failure --parallel $(NPROC) -R "unit_*"

test-integration:
	@echo "Running integration tests..."
	@cd $(BUILD_DIR) && ctest --output-on-failure --parallel $(NPROC) -R "integration_*"

# Installation
install:
	@echo "Installing AIOS..."
	@cd $(BUILD_DIR) && $(CMAKE) --install . --strip
	@echo "Installation completed!"

# Code quality
format:
	@echo "Formatting source code..."
	@find . -name "*.cpp" -o -name "*.hpp" | xargs clang-format -i
	@find . -name "*.py" | xargs black
	@echo "Formatting completed!"

lint:
	@echo "Running linting tools..."
	@find . -name "*.cpp" -o -name "*.hpp" | xargs clang-tidy --warnings-as-errors=*
	@find . -name "*.py" | xargs pylint --errors-only
	@find . -name "*.py" | xargs mypy --strict
	@echo "Linting completed!"

# Documentation
docs:
	@echo "Generating documentation..."
	@mkdir -p docs/build
	@cd docs && doxygen Doxyfile
	@$(PYTHON) -m sphinx -b html docs docs/build/html
	@echo "Documentation generated in docs/build/html"

# Docker targets
docker:
	@echo "Building Docker image..."
	@docker build -t aios:latest .
	@echo "Docker image built successfully!"

# Development environment
run-dev:
	@echo "Starting development environment..."
	@docker-compose up -d
	@echo "Development environment started!"
	@echo "AIOS Core: http://localhost:8080"
	@echo "Grafana: http://localhost:3000"

stop-dev:
	@echo "Stopping development environment..."
	@docker-compose down
	@echo "Development environment stopped!"

# Performance benchmarks
benchmark:
	@echo "Running performance benchmarks..."
	@cd $(BUILD_DIR) && ctest --output-on-failure --parallel $(NPROC) -R "benchmark_*"
	@echo "Benchmarks completed!"

# Packaging
package:
	@echo "Creating distribution packages..."
	@cd $(BUILD_DIR) && cpack
	@echo "Packages created in $(BUILD_DIR)/_CPack_Packages/"

# Development helpers
deps:
	@echo "Installing dependencies..."
	@sudo apt-get update
	@sudo apt-get install -y \
		build-essential \
		cmake \
		ninja-build \
		pkg-config \
		python3-dev \
		python3-pip \
		libssl-dev \
		libfmt-dev \
		libspdlog-dev \
		nlohmann-json3-dev \
		cuda-toolkit-12-3 \
		cuda-cudart-dev-12-3 \
		cuda-cublas-dev-12-3 \
		cuda-curand-dev-12-3 \
		cuda-cusolver-dev-12-3 \
		cuda-cusparse-dev-12-3
	@echo "Dependencies installed!"

# Python development
python-build:
	@echo "Building Python packages..."
	@cd python && $(PYTHON) -m build
	@echo "Python packages built!"

python-install:
	@echo "Installing Python packages..."
	@cd python && $(PYTHON) -m pip install -e .
	@echo "Python packages installed!"

python-test:
	@echo "Running Python tests..."
	@cd python && $(PYTHON) -m pytest tests/ -v --cov=aioscorepython --cov=aiosworkflow
	@echo "Python tests completed!"

# GPU-specific targets
gpu-test:
	@echo "Running GPU tests..."
	@cd $(BUILD_DIR) && ctest --output-on-failure --parallel $(NPROC) -R "gpu_*"

gpu-benchmark:
	@echo "Running GPU benchmarks..."
	@cd $(BUILD_DIR) && ctest --output-on-failure --parallel $(NPROC) -R "gpu_benchmark_*"

# Security targets
security-scan:
	@echo "Running security scan..."
	@docker run --rm -v $(PWD):/app securecodewarrior/docker-security-scan /app
	@echo "Security scan completed!"

# CI/CD helpers
ci-build:
	@echo "CI Build..."
	@mkdir -p $(BUILD_DIR)
	@cd $(BUILD_DIR) && $(CMAKE) -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr/local ..
	@cd $(BUILD_DIR) && $(CMAKE) --build . --parallel $(NPROC)
	@echo "CI build completed!"

ci-test:
	@echo "CI Test..."
	@cd $(BUILD_DIR) && ctest --output-on-failure --parallel $(NPROC) --output-junit test-results.xml
	@echo "CI tests completed!"

ci-package:
	@echo "CI Package..."
	@cd $(BUILD_DIR) && cpack -G TGZ
	@echo "CI packaging completed!"

# Release targets
release-clean:
	@echo "Cleaning for release..."
	@git clean -fdx
	@rm -rf $(BUILD_DIR)
	@echo "Release clean completed!"

release-build:
	@echo "Building release..."
	@mkdir -p $(BUILD_DIR)
	@cd $(BUILD_DIR) && $(CMAKE) -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr/local ..
	@cd $(BUILD_DIR) && $(CMAKE) --build . --parallel $(NPROC)
	@echo "Release build completed!"

release-test:
	@echo "Testing release..."
	@cd $(BUILD_DIR) && ctest --output-on-failure --parallel $(NPROC)
	@echo "Release tests completed!"

release-package:
	@echo "Packaging release..."
	@cd $(BUILD_DIR) && cpack
	@echo "Release packages created!"

# All-in-one release target
release: release-clean release-build release-test release-package
	@echo "Release completed!"

# Help for specific targets
help-dev:
	@echo "Development Targets:"
	@echo "  dev-setup     - Setup development environment"
	@echo "  build         - Build the project"
	@echo "  test          - Run all tests"
	@echo "  format        - Format source code"
	@echo "  lint          - Run linting tools"
	@echo "  run-dev       - Run development environment"
	@echo "  stop-dev      - Stop development environment"

help-ci:
	@echo "CI/CD Targets:"
	@echo "  ci-build      - Build for CI"
	@echo "  ci-test       - Test for CI"
	@echo "  ci-package     - Package for CI"
	@echo "  security-scan  - Run security scan"

help-release:
	@echo "Release Targets:"
	@echo "  release       - Complete release process"
	@echo "  release-clean - Clean for release"
	@echo "  release-build - Build release"
	@echo "  release-test  - Test release"
	@echo "  release-package - Package release"

# Airbyte targets
airbyte-setup: platform
	@echo "🔧 Setting up Airbyte..."
	@kubectl apply -f charts/external-dependencies/airbyte/
	@echo "⏳ Waiting for Airbyte to be ready..."
	@kubectl wait --for=condition=ready pod -l app=airbyte-webapp -n airbyte --timeout=600s
	@echo "✅ Airbyte setup complete"

airbyte-connections: airbyte-setup
	@echo "🔗 Configuring Airbyte connections..."
	@kubectl apply -f config/airbyte-connections.yaml
	@echo "✅ Airbyte connections configured"

kafka-connect-setup: airbyte-setup
	@echo "🔧 Setting up Kafka Connect with Airbyte connectors..."
	@kubectl apply -f config/kafka-connect-airbyte-config.yaml
	@echo "⏳ Waiting for Kafka Connect to be ready..."
	@kubectl wait --for=condition=ready pod -l app=kafka-connect -n aios-system --timeout=300s
	@echo "✅ Kafka Connect setup complete"

data-pipeline: airbyte-connections kafka-connect-setup apps
	@echo "🚀 Deploying complete data pipeline..."
	@kubectl apply -f charts/platform/grafana-dashboards/airbyte-dashboard.yaml
	@echo "✅ Data pipeline deployed successfully"

platform: apps
	@echo "🚀 Deploying AIOS platform..."
	@helm upgrade --install aios-core deploy/helm/aios-enterprise/ --namespace aios-system --create-namespace
	@kubectl wait --for=condition=ready pod -l app=aios-core -n aios-system --timeout=300s
	@echo "✅ Platform deployed successfully"

apps:
	@echo "📦 Deploying AIOS applications..."
	@kubectl apply -f deploy/k8s/
	@echo "✅ Applications deployed"

# Airbyte development targets
airbyte-dev:
	@echo "🔧 Setting up Airbyte development environment..."
	@docker-compose -f docker-compose.airbyte.yml up -d
	@echo "✅ Airbyte dev environment started"
	@echo "Airbyte UI: http://localhost:8000"

airbyte-dev-stop:
	@echo "🛑 Stopping Airbyte development environment..."
	@docker-compose -f docker-compose.airbyte.yml down
	@echo "✅ Airbyte dev environment stopped"

# Airbyte testing targets
airbyte-test:
	@echo "🧪 Testing Airbyte integration..."
	@cd tests && python -m pytest test_airbyte_integration.py -v
	@echo "✅ Airbyte tests completed"

airbyte-test-e2e:
	@echo "🔄 Running Airbyte end-to-end tests..."
	@cd tests && python -m pytest test_airbyte_e2e.py -v --timeout=600
	@echo "✅ Airbyte E2E tests completed"

# Airbyte monitoring targets
airbyte-monitoring:
	@echo "📊 Setting up Airbyte monitoring..."
	@kubectl apply -f charts/platform/grafana-dashboards/airbyte-dashboard.yaml
	@kubectl apply -f charts/platform/prometheus-rules/airbyte-rules.yaml
	@echo "✅ Airbyte monitoring setup complete"

# Airbyte configuration targets
airbyte-config:
	@echo "⚙️ Applying Airbyte configuration..."
	@kubectl apply -f config/airbyte-connections.yaml
	@kubectl apply -f config/kafka-connect-airbyte-config.yaml
	@echo "✅ Airbyte configuration applied"

# Airbyte cleanup targets
airbyte-clean:
	@echo "🧹 Cleaning up Airbyte resources..."
	@kubectl delete -f config/airbyte-connections.yaml --ignore-not-found=true
	@kubectl delete -f config/kafka-connect-airbyte-config.yaml --ignore-not-found=true
	@kubectl delete -f charts/external-dependencies/airbyte/ --ignore-not-found=true
	@echo "✅ Airbyte cleanup completed"

# Production deployment targets
production: data-pipeline
	@echo "🚀 Deploying to production..."
	@kubectl apply -f deploy/k8s/nvidia-dgx-cloud.yaml
	@echo "✅ Production deployment complete"

staging: airbyte-connections
	@echo "🧪 Deploying to staging..."
	@helm upgrade --install aios-staging deploy/helm/aios-enterprise/ --namespace staging --create-namespace --values deploy/helm/aios-enterprise/values-staging.yaml
	@echo "✅ Staging deployment complete"

# Help for Airbyte targets
help-airbyte:
	@echo "Airbyte Targets:"
	@echo "  airbyte-setup      - Setup Airbyte infrastructure"
	@echo "  airbyte-connections - Configure Airbyte connections"
	@echo "  kafka-connect-setup - Setup Kafka Connect with Airbyte"
	@echo "  data-pipeline      - Deploy complete data pipeline"
	@echo "  platform           - Deploy full AIOS platform"
	@echo "  airbyte-dev        - Start Airbyte development environment"
	@echo "  airbyte-dev-stop   - Stop Airbyte development environment"
	@echo "  airbyte-test       - Run Airbyte integration tests"
	@echo "  airbyte-test-e2e   - Run Airbyte end-to-end tests"
	@echo "  airbyte-monitoring  - Setup Airbyte monitoring"
	@echo "  airbyte-config      - Apply Airbyte configuration"
	@echo "  airbyte-clean      - Clean up Airbyte resources"
	@echo "  production         - Deploy to production"
	@echo "  staging            - Deploy to staging"
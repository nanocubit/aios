# Production-Ready GitOps Pipeline for Knowledge Torus Platform

## Overview

Этот документ описывает полный production-ready GitOps конвейер для развертывания Knowledge Torus Platform с AIOS, RAG-KAG-CAG и всей инфраструктурой. Конвейер обеспечивает автоматизацию от кода до production с полным CI/CD, security scanning, и monitoring.

## 🚀 Архитектура GitOps Pipeline

```mermaid
graph TB
    subgraph "Development"
        A[Developer Push] --> B[GitHub Repository]
        B --> C[CI Pipeline]
    end
    
    subgraph "CI Pipeline"
        C --> D[Build & Test]
        D --> E[Security Scan]
        E --> F[Quality Gates]
        F --> G[Artifact Registry]
    end
    
    subgraph "GitOps Flow"
        G --> H[Helm Charts]
        H --> I[ArgoCD Applications]
        I --> J[Kubernetes Clusters]
    end
    
    subgraph "Production Infrastructure"
        J --> K[EKS Cluster]
        J --> L[Staging Cluster]
        J --> M[Dev Cluster]
        
        K --> N[Production Services]
        L --> O[Staging Services]
        M --> P[Dev Services]
    end
    
    subgraph "Monitoring & Observability"
        N --> Q[Prometheus/Grafana]
        O --> Q
        P --> Q
        Q --> R[Alerting]
        Q --> S[Logging]
    end
```

## 📁 Структура GitOps Repository

```
knowledge-torus-platform/
├── .github/
│   └── workflows/
│       ├── ci-pipeline.yaml              # Основной CI pipeline
│       ├── security-scan.yaml            # Security scanning
│       ├── performance-test.yaml          # Performance testing
│       └── release-automation.yaml       # Automated releases
├── terraform/                           # Infrastructure as Code
│   ├── main.tf                         # Root module
│   ├── variables.tf                     # Variables
│   ├── outputs.tf                       # Outputs
│   ├── environments/                     # Environment-specific configs
│   │   ├── dev.tfvars
│   │   ├── staging.tfvars
│   │   └── prod.tfvars
│   └── modules/                         # Reusable modules
│       ├── vpc/                         # VPC configuration
│       ├── eks/                         # EKS cluster
│       ├── rds/                         # PostgreSQL
│       ├── s3/                          # S3 buckets
│       ├── iam/                         # IAM roles
│       └── monitoring/                  # CloudWatch, SNS
├── helm-charts/                         # Helm charts
│   ├── knowledge-torus/                 # Main application chart
│   │   ├── Chart.yaml
│   │   ├── values.yaml
│   │   ├── values-dev.yaml
│   │   ├── values-staging.yaml
│   │   ├── values-prod.yaml
│   │   └── templates/
│   │       ├── rag-manager/
│   │       ├── kag-manager/
│   │       ├── cag-manager/
│   │       ├── qdrant-cluster/
│   │       ├── openspg-cluster/
│   │       ├── kafka-cluster/
│   │       └── monitoring/
│   ├── infrastructure/                  # Infrastructure charts
│   │   ├── argocd/                     # ArgoCD itself
│   │   ├── prometheus-stack/           # Monitoring stack
│   │   ├── elasticsearch-stack/         # Logging stack
│   │   └── cert-manager/               # Certificate management
│   └── dependencies/                   # External dependencies
│       ├── neo4j-aura/                 # Managed Neo4j
│       ├── redis-cloud/                 # Managed Redis
│       └── cloudflare-tunnel/          # Secure ingress
├── argocd/                            # ArgoCD configurations
│   ├── applications/                    # Application definitions
│   │   ├── 00-infrastructure.yaml       # Infrastructure apps
│   │   ├── 10-monitoring.yaml          # Monitoring stack
│   │   ├── 20-knowledge-torus.yaml     # Main application
│   │   └── 30-external-deps.yaml      # External dependencies
│   └── projects/                       # ArgoCD projects
│       ├── infrastructure.yaml           # Infrastructure team
│       ├── platform.yaml                # Platform team
│       └── applications.yaml            # Application team
├── scripts/                           # Utility scripts
│   ├── smoke-test.sh                   # Production validation
│   ├── backup-restore.sh               # Disaster recovery
│   ├── security-scan.sh                # Security validation
│   ├── performance-test.sh             # Load testing
│   └── rollback.sh                    # Emergency rollback
├── tests/                             # Test suites
│   ├── e2e/                          # End-to-end tests
│   ├── integration/                   # Integration tests
│   ├── performance/                   # Performance tests
│   └── security/                     # Security tests
├── docs/                             # Documentation
│   ├── runbooks/                     # Operational procedures
│   ├── architecture/                 # Architecture docs
│   └── api/                         # API specifications
├── config/                           # Configuration files
│   ├── .sops.yaml                   # SOPS encryption config
│   ├── monitoring/                   # Monitoring configs
│   └── security/                    # Security policies
├── Makefile                         # Single entry point
├── .terraform-version                # Terraform version
├── .kube-version                     # Kubernetes version
└── README.md                        # Getting started guide
```

## 🔧 CI/CD Pipeline Configuration

### Main CI Pipeline

```yaml
# .github/workflows/ci-pipeline.yaml
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: knowledge-torus

jobs:
  # Build and Test Job
  build-and-test:
    runs-on: ubuntu-latest
    outputs:
      image-digest: ${{ steps.build.outputs.digest }}
      image-tag: ${{ steps.meta.outputs.tags }}
    
    steps:
    - name: Checkout code
      uses: actions/checkout@v4
      with:
        fetch-depth: 0
    
    - name: Setup Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Setup Node.js
      uses: actions/setup-node@v4
      with:
        node-version: '18'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        npm install -g helm
    
    - name: Run unit tests
      run: |
        python -m pytest tests/unit/ -v --cov=aios --cov-report=xml
    
    - name: Run integration tests
      run: |
        python -m pytest tests/integration/ -v
    
    - name: Code quality checks
      run: |
        flake8 aios/
        black --check aios/
        mypy aios/
    
    - name: Build Docker image
      id: build
      uses: docker/build-push-action@v5
      with:
        context: .
        push: false
        tags: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:${{ github.sha }}
        cache-from: type=gha
        cache-to: type=gha,mode=max
    
    - name: Extract metadata
      id: meta
      uses: docker/metadata-action@v5
      with:
        images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
        tags: |
          type=ref,event=branch
          type=ref,event=pr
          type=sha,prefix={{branch}}-
    
    - name: Upload test results
      uses: actions/upload-artifact@v3
      if: always()
      with:
        name: test-results
        path: |
          test-results/
          coverage.xml

  # Security Scanning Job
  security-scan:
    runs-on: ubuntu-latest
    needs: build-and-test
    steps:
    - name: Checkout code
      uses: actions/checkout@v4
    
    - name: Run Trivy vulnerability scanner
      uses: aquasecurity/trivy-action@master
      with:
        image-ref: ${{ needs.build-and-test.outputs.image-tag }}
        format: 'sarif'
        output: 'trivy-results.sarif'
    
    - name: Upload Trivy scan results
      uses: github/codeql-action/upload-sarif@v2
      with:
        sarif_file: 'trivy-results.sarif'
    
    - name: Run Checkov IaC scanning
      uses: bridgecrewio/checkov-action@master
      with:
        directory: terraform/
        framework: terraform
        output_format: sarif
        output_file_path: 'checkov-results.sarif'
    
    - name: Upload Checkov results
      uses: github/codeql-action/upload-sarif@v2
      with:
        sarif_file: 'checkov-results.sarif'

  # Performance Testing Job
  performance-test:
    runs-on: ubuntu-latest
    needs: build-and-test
    if: github.ref == 'refs/heads/main'
    steps:
    - name: Checkout code
      uses: actions/checkout@v4
    
    - name: Deploy to staging
      run: |
        helm upgrade --install knowledge-torus-staging \
          ./helm-charts/knowledge-torus \
          --namespace knowledge-torus-staging \
          --create-namespace \
          --set image.tag=${{ needs.build-and-test.outputs.image-tag }} \
          --values ./helm-charts/knowledge-torus/values-staging.yaml
    
    - name: Wait for deployment
      run: |
        kubectl wait --for=condition=available \
          deployment/knowledge-torus-staging \
          --namespace knowledge-torus-staging \
          --timeout=300s
    
    - name: Run performance tests
      run: |
        python tests/performance/load_test.py \
          --target http://knowledge-torus-staging.example.com \
          --duration 300 \
          --concurrent-users 100
    
    - name: Upload performance results
      uses: actions/upload-artifact@v3
      with:
        name: performance-results
        path: performance-results/

  # Deploy to Production
  deploy-production:
    runs-on: ubuntu-latest
    needs: [build-and-test, security-scan, performance-test]
    if: github.ref == 'refs/heads/main'
    environment: production
    steps:
    - name: Checkout code
      uses: actions/checkout@v4
    
    - name: Configure AWS credentials
      uses: aws-actions/configure-aws-credentials@v2
      with:
        aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
        aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
        aws-region: us-west-2
    
    - name: Update kubeconfig
      run: |
        aws eks update-kubeconfig \
          --name knowledge-torus-prod \
          --region us-west-2
    
    - name: Deploy to production
      run: |
        helm upgrade --install knowledge-torus-prod \
          ./helm-charts/knowledge-torus \
          --namespace knowledge-torus-prod \
          --create-namespace \
          --set image.tag=${{ needs.build-and-test.outputs.image-tag }} \
          --values ./helm-charts/knowledge-torus/values-prod.yaml
    
    - name: Run smoke tests
      run: |
        ./scripts/smoke-test.sh --env prod
    
    - name: Notify deployment
      uses: 8398a7/action-slack@v3
      with:
        status: ${{ job.status }}
        channel: '#deployments'
        webhook_url: ${{ secrets.SLACK_WEBHOOK }}
```

### Security Scanning Pipeline

```yaml
# .github/workflows/security-scan.yaml
name: Security Scanning

on:
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM
  workflow_dispatch:

jobs:
  container-security:
    runs-on: ubuntu-latest
    steps:
    - name: Run container security scan
      uses: aquasecurity/trivy-action@master
      with:
        image-ref: 'ghcr.io/knowledge-torus/knowledge-torus:latest'
        format: 'json'
        output: 'container-scan.json'
    
    - name: Check for high severity vulnerabilities
      run: |
        python scripts/check_vulnerabilities.py \
          --scan-file container-scan.json \
          --max-severity HIGH

  dependency-security:
    runs-on: ubuntu-latest
    steps:
    - name: Checkout code
      uses: actions/checkout@v4
    
    - name: Run dependency check
      run: |
        pip install safety
        safety check --json --output safety-report.json
        npm audit --audit-level high --json > npm-audit.json
    
    - name: Upload security reports
      uses: actions/upload-artifact@v3
      with:
        name: security-reports
        path: |
          safety-report.json
          npm-audit.json
          container-scan.json

  infrastructure-security:
    runs-on: ubuntu-latest
    steps:
    - name: Checkout code
      uses: actions/checkout@v4
    
    - name: Run Terraform security scan
      run: |
        pip install checkov
        checkov -d terraform/ --framework terraform \
          --output json --output-file terraform-security.json
    
    - name: Run Kubernetes security scan
      run: |
        pip install kube-score
        kube-score score helm-charts/knowledge-torus/templates/*.yaml \
          --output-format ci > kube-score-results.json
    
    - name: Upload infrastructure security reports
      uses: actions/upload-artifact@v3
      with:
        name: infra-security-reports
        path: |
          terraform-security.json
          kube-score-results.json
```

## 🏗️ Infrastructure as Code

### Terraform Root Module

```hcl
# terraform/main.tf
terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.20"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.10"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.5"
    }
  }

  backend "s3" {
    bucket = "knowledge-torus-terraform-state"
    key    = "terraform.tfstate"
    region = "us-west-2"
    encrypt = true
    dynamodb_table = "terraform-locks"
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "Knowledge-Torus"
      Environment = var.environment
      ManagedBy   = "Terraform"
    }
  }
}

# VPC Module
module "vpc" {
  source = "./modules/vpc"

  environment = var.environment
  vpc_cidr    = var.vpc_cidr
  public_subnets  = var.public_subnets
  private_subnets = var.private_subnets
  availability_zones = var.availability_zones
}

# EKS Cluster Module
module "eks" {
  source = "./modules/eks"

  environment = var.environment
  cluster_name = "${var.cluster_name}-${var.environment}"
  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnet_ids
  
  node_groups = {
    knowledge_nodes = {
      desired_capacity = var.desired_capacity
      max_capacity     = var.max_capacity
      min_capacity     = var.min_capacity
      instance_types   = var.instance_types
      k8s_labels = {
        role = "knowledge-worker"
      }
    }
    
    gpu_nodes = {
      desired_capacity = var.gpu_desired_capacity
      max_capacity     = var.gpu_max_capacity
      min_capacity     = var.gpu_min_capacity
      instance_types   = var.gpu_instance_types
      k8s_labels = {
        role = "gpu-worker"
      }
    }
  }
}

# RDS PostgreSQL Module
module "rds" {
  source = "./modules/rds"

  environment = var.environment
  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.database_subnet_ids
  
  instance_class = var.db_instance_class
  allocated_storage = var.db_allocated_storage
  database_name = var.database_name
  username = var.db_username
}

# S3 Buckets Module
module "s3" {
  source = "./modules/s3"

  environment = var.environment
  
  buckets = {
    documents = {
      name_prefix = "knowledge-torus-documents"
      access_level = "private"
    }
    
    backups = {
      name_prefix = "knowledge-torus-backups"
      access_level = "private"
      lifecycle_rules = true
    }
    
    models = {
      name_prefix = "knowledge-torus-models"
      access_level = "private"
    }
  }
}

# Monitoring Module
module "monitoring" {
  source = "./modules/monitoring"

  environment = var.environment
  vpc_id     = module.vpc.vpc_id
  
  alert_email = var.alert_email
  slack_webhook = var.slack_webhook
}

# Kubernetes Provider Configuration
provider "kubernetes" {
  host                   = module.eks.cluster_endpoint
  cluster_ca_certificate = base64decode(module.eks.cluster_certificate_authority_data)
  token                  = data.aws_eks_cluster_auth.cluster.token
}

data "aws_eks_cluster_auth" "cluster" {
  name = module.eks.cluster_name
}

# Helm Provider for ArgoCD
provider "helm" {
  kubernetes {
    host                   = module.eks.cluster_endpoint
    cluster_ca_certificate = base64decode(module.eks.cluster_certificate_authority_data)
    token                  = data.aws_eks_cluster_auth.cluster.token
  }
}

# Install ArgoCD
resource "helm_release" "argocd" {
  name       = "argocd"
  repository = "https://argoproj.github.io/argo-helm"
  chart      = "argo-cd"
  namespace  = "argocd"
  version    = "5.43.0"

  create_namespace = true

  values = [
    templatefile("${path.module}/helm-values/argocd.yaml", {
      environment = var.environment
    })
  ]

  depends_on = [module.eks]
}
```

### Environment Variables

```hcl
# terraform/environments/prod.tfvars
environment = "prod"
aws_region = "us-west-2"

cluster_name = "knowledge-torus"
vpc_cidr = "10.0.0.0/16"

public_subnets = [
  "10.0.1.0/24",
  "10.0.2.0/24",
  "10.0.3.0/24"
]

private_subnets = [
  "10.0.11.0/24",
  "10.0.12.0/24",
  "10.0.13.0/24"
]

availability_zones = ["us-west-2a", "us-west-2b", "us-west-2c"]

# Node group configurations
desired_capacity = 3
max_capacity = 10
min_capacity = 2
instance_types = ["m5.xlarge", "m5.2xlarge"]

gpu_desired_capacity = 1
gpu_max_capacity = 3
gpu_min_capacity = 0
gpu_instance_types = ["p3.2xlarge", "p3.8xlarge"]

# Database configuration
db_instance_class = "db.r5.2xlarge"
db_allocated_storage = 1000
database_name = "knowledge_torus"
db_username = "knowledge_admin"

# Monitoring
alert_email = "alerts@knowledge-torus.com"
slack_webhook = var.slack_webhook
```

## 📦 Helm Charts Configuration

### Main Application Chart

```yaml
# helm-charts/knowledge-torus/Chart.yaml
apiVersion: v2
name: knowledge-torus
description: Knowledge Torus Platform with RAG-KAG-CAG
type: application
version: 1.0.0
appVersion: "1.0.0"

dependencies:
  - name: qdrant
    version: "0.7.0"
    repository: "https://qdrant.github.io/qdrant-helm"
    condition: qdrant.enabled
  
  - name: kafka
    version: "22.1.5"
    repository: "https://charts.bitnami.com/bitnami"
    condition: kafka.enabled
  
  - name: postgresql
    version: "12.5.9"
    repository: "https://charts.bitnami.com/bitnami"
    condition: postgresql.enabled
```

### Production Values

```yaml
# helm-charts/knowledge-torus/values-prod.yaml
global:
  imageRegistry: ghcr.io
  imagePullSecrets:
    - name: ghcr-secret

replicaCount: 3

image:
  repository: knowledge-torus/knowledge-torus
  pullPolicy: IfNotPresent
  tag: "latest"

service:
  type: ClusterIP
  port: 80
  targetPort: 8080

ingress:
  enabled: true
  className: "nginx"
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/rate-limit: "100"
  hosts:
    - host: knowledge-torus.example.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: knowledge-torus-tls
      hosts:
        - knowledge-torus.example.com

resources:
  limits:
    cpu: 2000m
    memory: 4Gi
  requests:
    cpu: 1000m
    memory: 2Gi

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 20
  targetCPUUtilizationPercentage: 70
  targetMemoryUtilizationPercentage: 80

# RAG Manager Configuration
ragManager:
  enabled: true
  replicaCount: 2
  resources:
    limits:
      cpu: 1000m
      memory: 2Gi
    requests:
      cpu: 500m
      memory: 1Gi
  config:
    llm:
      provider: "openai"
      model: "gpt-4"
      maxTokens: 4000
    vectorDb:
      type: "qdrant"
      endpoint: "http://qdrant:6333"
    cache:
      enabled: true
      ttlSeconds: 3600

# KAG Manager Configuration
kagManager:
  enabled: true
  replicaCount: 2
  resources:
    limits:
      cpu: 1000m
      memory: 2Gi
    requests:
      cpu: 500m
      memory: 1Gi
  config:
    graphDb:
      type: "openspg"
      endpoint: "http://openspg:8888"
    entityExtraction:
      model: "bert-base-ner"
      confidenceThreshold: 0.8

# CAG Manager Configuration
cagManager:
  enabled: true
  replicaCount: 1
  resources:
    limits:
      cpu: 1000m
      memory: 2Gi
    requests:
      cpu: 500m
      memory: 1Gi
  config:
    inference:
      algorithm: "pc_algorithm"
      confidenceThreshold: 0.8
    actionRecommendation:
      strategy: "utility_based"

# Qdrant Configuration
qdrant:
  enabled: true
  replicaCount: 3
  persistence:
    enabled: true
    size: 100Gi
    storageClass: "gp3"
  resources:
    limits:
      cpu: 2000m
      memory: 4Gi
    requests:
      cpu: 1000m
      memory: 2Gi

# Kafka Configuration
kafka:
  enabled: true
  replicaCount: 3
  persistence:
    enabled: true
    size: 50Gi
  resources:
    limits:
      cpu: 1000m
      memory: 2Gi
    requests:
      cpu: 500m
      memory: 1Gi

# PostgreSQL Configuration
postgresql:
  enabled: true
  auth:
    postgresPassword: ${POSTGRES_PASSWORD}
    database: "knowledge_torus"
  primary:
    persistence:
      enabled: true
      size: 100Gi
    resources:
      limits:
        cpu: 2000m
        memory: 4Gi
      requests:
        cpu: 1000m
        memory: 2Gi

# Monitoring Configuration
monitoring:
  enabled: true
  serviceMonitor:
    enabled: true
  prometheusRule:
    enabled: true
  grafanaDashboard:
    enabled: true

# Security Configuration
security:
  podSecurityContext:
    runAsNonRoot: true
    runAsUser: 1000
    fsGroup: 1000
  containerSecurityContext:
    allowPrivilegeEscalation: false
    readOnlyRootFilesystem: true
    capabilities:
      drop:
      - ALL
```

## 🚀 ArgoCD Configuration

### Infrastructure Applications

```yaml
# argocd/applications/00-infrastructure.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: infrastructure
  namespace: argocd
  finalizers:
  - resources-finalizer.argocd.argoproj.io
spec:
  project: infrastructure
  source:
    repoURL: https://github.com/knowledge-torus/knowledge-torus-platform.git
    targetRevision: main
    path: helm-charts/infrastructure
  destination:
    server: https://kubernetes.default.svc
    namespace: argocd
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
    - CreateNamespace=true
    retry:
      limit: 5
      backoff:
        duration: 5s
        factor: 2
        maxDuration: 3m
```

### Main Application

```yaml
# argocd/applications/20-knowledge-torus.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: knowledge-torus
  namespace: argocd
  finalizers:
  - resources-finalizer.argocd.argoproj.io
spec:
  project: applications
  source:
    repoURL: https://github.com/knowledge-torus/knowledge-torus-platform.git
    targetRevision: main
    path: helm-charts/knowledge-torus
    helm:
      valueFiles:
      - values-prod.yaml
      parameters:
      - name: image.tag
        value: "{{ .Values.image.tag }}"
  destination:
    server: https://kubernetes.default.svc
    namespace: knowledge-torus-prod
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
    - CreateNamespace=true
    - PrunePropagationPolicy=foreground
    retry:
      limit: 5
      backoff:
        duration: 5s
        factor: 2
        maxDuration: 3m
  hooks:
    - type: Sync
      hook: PostSync
      command:
        - /bin/sh
        - -c
        - "./scripts/smoke-test.sh --env prod"
```

## 🔧 Utility Scripts

### Smoke Test Script

```bash
#!/bin/bash
# scripts/smoke-test.sh

set -e

ENVIRONMENT=${1:-staging}
NAMESPACE="knowledge-torus-${ENVIRONMENT}"
BASE_URL="https://knowledge-torus-${ENVIRONMENT}.example.com"

echo "🧪 Running smoke tests for ${ENVIRONMENT} environment..."

# Wait for deployment to be ready
echo "⏳ Waiting for deployment to be ready..."
kubectl wait --for=condition=available \
  deployment/knowledge-torus \
  --namespace ${NAMESPACE} \
  --timeout=300s

# Health check
echo "🏥 Performing health check..."
HEALTH_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" ${BASE_URL}/health)
if [ $HEALTH_RESPONSE -ne 200 ]; then
    echo "❌ Health check failed with status code: ${HEALTH_RESPONSE}"
    exit 1
fi

# API functionality tests
echo "🔍 Testing API functionality..."

# Test RAG endpoint
RAG_RESPONSE=$(curl -s -X POST ${BASE_URL}/api/v1/rag/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is machine learning?"}')

if echo "$RAG_RESPONSE" | jq -e '.answer' > /dev/null; then
    echo "✅ RAG endpoint test passed"
else
    echo "❌ RAG endpoint test failed"
    exit 1
fi

# Test KAG endpoint
KAG_RESPONSE=$(curl -s -X POST ${BASE_URL}/api/v1/kag/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Find relationships between AI and machine learning"}')

if echo "$KAG_RESPONSE" | jq -e '.entities' > /dev/null; then
    echo "✅ KAG endpoint test passed"
else
    echo "❌ KAG endpoint test failed"
    exit 1
fi

# Test CAG endpoint
CAG_RESPONSE=$(curl -s -X POST ${BASE_URL}/api/v1/cag/analyze \
  -H "Content-Type: application/json" \
  -d '{"events": [{"type": "user_action", "data": "clicked_button"}]}')

if echo "$CAG_RESPONSE" | jq -e '.relations' > /dev/null; then
    echo "✅ CAG endpoint test passed"
else
    echo "❌ CAG endpoint test failed"
    exit 1
fi

# Performance test
echo "⚡ Running performance test..."
RESPONSE_TIME=$(curl -s -o /dev/null -w "%{time_total}" ${BASE_URL}/health)
if (( $(echo "$RESPONSE_TIME < 1.0" | bc -l) )); then
    echo "✅ Performance test passed (${RESPONSE_TIME}s)"
else
    echo "❌ Performance test failed (${RESPONSE_TIME}s > 1.0s)"
    exit 1
fi

echo "🎉 All smoke tests passed for ${ENVIRONMENT} environment!"
```

### Backup Script

```bash
#!/bin/bash
# scripts/backup-restore.sh

set -e

ENVIRONMENT=${1:-staging}
ACTION=${2:-backup}
NAMESPACE="knowledge-torus-${ENVIRONMENT}"
BACKUP_BUCKET="s3://knowledge-torus-backups/${ENVIRONMENT}"

case $ACTION in
  backup)
    echo "💾 Starting backup for ${ENVIRONMENT} environment..."
    
    # Backup PostgreSQL
    echo "📊 Backing up PostgreSQL..."
    kubectl exec -n ${NAMESPACE} deployment/postgresql \
      -- pg_dump -U knowledge_admin knowledge_torus | \
      gzip > /tmp/postgres-backup-$(date +%Y%m%d-%H%M%S).sql.gz
    
    aws s3 cp /tmp/postgres-backup-*.sql.gz ${BACKUP_BUCKET}/postgres/
    
    # Backup Qdrant
    echo "🔍 Backing up Qdrant..."
    kubectl exec -n ${NAMESPACE} deployment/qdrant \
      -- tar -czf /tmp/qdrant-backup-$(date +%Y%m%d-%H%M%S).tar.gz \
      /qdrant/storage
    
    aws s3 cp /tmp/qdrant-backup-*.tar.gz ${BACKUP_BUCKET}/qdrant/
    
    echo "✅ Backup completed successfully!"
    ;;
    
  restore)
    BACKUP_DATE=${3:-latest}
    echo "🔄 Starting restore for ${ENVIRONMENT} environment from ${BACKUP_DATE}..."
    
    # Restore PostgreSQL
    echo "📊 Restoring PostgreSQL..."
    aws s3 cp ${BACKUP_BUCKET}/postgres/postgres-backup-${BACKUP_DATE}.sql.gz /tmp/
    gunzip -c /tmp/postgres-backup-${BACKUP_DATE}.sql.gz | \
      kubectl exec -i -n ${NAMESPACE} deployment/postgresql \
      -- psql -U knowledge_admin knowledge_torus
    
    # Restore Qdrant
    echo "🔍 Restoring Qdrant..."
    aws s3 cp ${BACKUP_BUCKET}/qdrant/qdrant-backup-${BACKUP_DATE}.tar.gz /tmp/
    kubectl exec -i -n ${NAMESPACE} deployment/qdrant \
      -- tar -xzf /tmp/qdrant-backup-${BACKUP_DATE}.tar.gz -C /qdrant/
    
    echo "✅ Restore completed successfully!"
    ;;
    
  *)
    echo "Usage: $0 <environment> <backup|restore> [backup_date]"
    exit 1
    ;;
esac
```

## 📊 Monitoring and Observability

### Prometheus Configuration

```yaml
# config/monitoring/prometheus.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-config
  namespace: monitoring
data:
  prometheus.yml: |
    global:
      scrape_interval: 15s
      evaluation_interval: 15s
    
    rule_files:
      - "/etc/prometheus/rules/*.yml"
    
    alerting:
      alertmanagers:
        - static_configs:
            - targets:
              - alertmanager:9093
    
    scrape_configs:
      - job_name: 'knowledge-torus'
        kubernetes_sd_configs:
          - role: pod
            namespaces:
              names:
                - knowledge-torus-prod
        relabel_configs:
          - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
            action: keep
            regex: true
          - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
            action: replace
            target_label: __metrics_path__
            regex: (.+)
      
      - job_name: 'qdrant'
        static_configs:
          - targets: ['qdrant:6333']
        metrics_path: /metrics
      
      - job_name: 'kafka'
        static_configs:
          - targets: ['kafka:9092']
        metrics_path: /metrics
```

### Grafana Dashboard

```json
{
  "dashboard": {
    "title": "Knowledge Torus Platform Overview",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "legendFormat": "{{method}} {{status}}"
          }
        ]
      },
      {
        "title": "Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          }
        ]
      },
      {
        "title": "RAG Performance",
        "type": "graph",
        "targets": [
          {
            "expr": "rag_query_duration_seconds",
            "legendFormat": "RAG Query Duration"
          }
        ]
      },
      {
        "title": "KAG Performance",
        "type": "graph",
        "targets": [
          {
            "expr": "kag_query_duration_seconds",
            "legendFormat": "KAG Query Duration"
          }
        ]
      }
    ]
  }
}
```

## 🚨 Alerting Rules

```yaml
# config/monitoring/alerts.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-rules
  namespace: monitoring
data:
  knowledge-torus.yml: |
    groups:
    - name: knowledge-torus
      rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.1
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }} errors per second"
      
      - alert: HighResponseTime
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High response time detected"
          description: "95th percentile response time is {{ $value }} seconds"
      
      - alert: RAGQueryFailure
        expr: rate(rag_query_failures_total[5m]) > 0.05
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "RAG query failure rate high"
          description: "RAG query failure rate is {{ $value }} failures per second"
      
      - alert: KAGQueryFailure
        expr: rate(kag_query_failures_total[5m]) > 0.05
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "KAG query failure rate high"
          description: "KAG query failure rate is {{ $value }} failures per second"
```

## 🛠️ Makefile

```makefile
# Makefile - Single Entry Point for Operations

.PHONY: deps build test deploy clean

# Default target
all: deps build test

# Install dependencies
deps:
	@echo "🔧 Installing dependencies..."
	pip install -r requirements.txt
	helm repo add argo https://argoproj.github.io/argo-helm
	helm repo add bitnami https://charts.bitnami.com/bitnami
	helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
	helm repo update

# Build Docker images
build:
	@echo "🏗️ Building Docker images..."
	docker build -t knowledge-torus:latest .
	docker tag knowledge-torus:latest ghcr.io/knowledge-torus/knowledge-torus:latest

# Run tests
test:
	@echo "🧪 Running tests..."
	python -m pytest tests/ -v --cov=aios
	python -m pytest tests/integration/ -v

# Deploy to staging
deploy-staging:
	@echo "🚀 Deploying to staging..."
	helm upgrade --install knowledge-torus-staging \
		./helm-charts/knowledge-torus \
		--namespace knowledge-torus-staging \
		--create-namespace \
		--values ./helm-charts/knowledge-torus/values-staging.yaml

# Deploy to production
deploy-prod:
	@echo "🚀 Deploying to production..."
	helm upgrade --install knowledge-torus-prod \
		./helm-charts/knowledge-torus \
		--namespace knowledge-torus-prod \
		--create-namespace \
		--values ./helm-charts/knowledge-torus/values-prod.yaml

# Run smoke tests
smoke-test:
	@echo "🧪 Running smoke tests..."
	./scripts/smoke-test.sh staging

# Create backup
backup:
	@echo "💾 Creating backup..."
	./scripts/backup-restore.sh prod backup

# Security scan
security-scan:
	@echo "🔒 Running security scan..."
	trivy image knowledge-torus:latest
	checkov -d terraform/

# Performance test
performance-test:
	@echo "⚡ Running performance tests..."
	python tests/performance/load_test.py \
		--target http://knowledge-torus-staging.example.com \
		--duration 300 \
		--concurrent-users 100

# Clean up
clean:
	@echo "🧹 Cleaning up..."
	docker system prune -f
	kubectl delete namespace knowledge-torus-staging --ignore-not-found=true
	kubectl delete namespace knowledge-torus-prod --ignore-not-found=true

# Help
help:
	@echo "Available targets:"
	@echo "  deps           - Install dependencies"
	@echo "  build          - Build Docker images"
	@echo "  test           - Run tests"
	@echo "  deploy-staging - Deploy to staging"
	@echo "  deploy-prod    - Deploy to production"
	@echo "  smoke-test     - Run smoke tests"
	@echo "  backup         - Create backup"
	@echo "  security-scan  - Run security scan"
	@echo "  performance-test - Run performance tests"
	@echo "  clean          - Clean up resources"
	@echo "  help           - Show this help"
```

## 📋 Deployment Checklist

### Pre-deployment Checklist

- [ ] All tests passing in CI/CD
- [ ] Security scan completed with no critical vulnerabilities
- [ ] Performance tests meet SLA requirements
- [ ] Documentation updated
- [ ] Rollback plan prepared
- [ ] Stakeholders notified
- [ ] Backup of current deployment created

### Post-deployment Checklist

- [ ] Smoke tests passed
- [ ] Monitoring dashboards show healthy status
- [ ] No error alerts triggered
- [ ] Performance metrics within acceptable range
- [ ] User acceptance testing completed
- [ ] Documentation updated with deployment notes

## 🔄 Rollback Procedure

```bash
# Emergency rollback script
#!/bin/bash
# scripts/rollback.sh

ENVIRONMENT=${1:-staging}
PREVIOUS_VERSION=${2}

echo "🔄 Rolling back ${ENVIRONMENT} to version ${PREVIOUS_VERSION}..."

helm rollback knowledge-torus-${ENVIRONMENT} ${PREVIOUS_VERSION} \
  --namespace knowledge-torus-${ENVIRONMENT}

# Wait for rollback to complete
kubectl wait --for=condition=available \
  deployment/knowledge-torus \
  --namespace knowledge-torus-${ENVIRONMENT} \
  --timeout=300s

# Run smoke tests
./scripts/smoke-test.sh ${ENVIRONMENT}

echo "✅ Rollback completed successfully!"
```

Этот GitOps конвейер обеспечивает production-ready развертывание Knowledge Torus Platform с полным автоматизацией, мониторингом, security scanning, и operational procedures.
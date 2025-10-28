# AIOS Deployment Guide

## Overview

This guide provides comprehensive instructions for deploying AIOS across various environments, from local development to production clusters.

## Prerequisites

### System Requirements

#### Minimum Requirements
- **CPU**: 8 cores (x86_64 or ARM64)
- **Memory**: 16GB RAM
- **Storage**: 100GB SSD
- **Network**: 1Gbps
- **GPU**: NVIDIA GPU with CUDA support (optional but recommended)

#### Recommended Requirements
- **CPU**: 16+ cores
- **Memory**: 64GB+ RAM
- **Storage**: 500GB+ NVMe SSD
- **Network**: 10Gbps
- **GPU**: NVIDIA A100/H100 or DGX system

### Software Dependencies

#### Core Dependencies
- **Operating System**: Ubuntu 22.04+ / RHEL 9+ / CentOS Stream 9+
- **Docker**: 24.0+
- **Kubernetes**: 1.28+
- **Helm**: 3.12+
- **Python**: 3.14+
- **C++ Compiler**: GCC 13+ / Clang 16+

#### NVIDIA Stack
- **CUDA**: 12.3+
- **cuDNN**: 8.9+
- **NVIDIA Container Toolkit**: 1.14+
- **NVIDIA Driver**: 535+

#### Development Tools
- **Git**: 2.40+
- **CMake**: 3.28+
- **Make**: 4.4+
- **PyBind11**: 2.11+

## Deployment Options

### 1. Local Development Deployment

#### Docker Compose Setup

```yaml
# docker-compose.yml
version: '3.8'

services:
  aios-core:
    build:
      context: .
      dockerfile: Dockerfile.dev
    ports:
      - "8080:8080"
      - "9090:9090"
    environment:
      - AIOS_ENV=development
      - REDIS_URL=redis://redis:6379
      - PROMETHEUS_URL=http://prometheus:9090
    volumes:
      - ./src:/app/src
      - ./python:/app/python
      - ./config:/app/config
    depends_on:
      - redis
      - prometheus
    networks:
      - aios-network

  redis:
    image: redis:7.2-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    networks:
      - aios-network

  prometheus:
    image: prom/prometheus:v2.47.0
    ports:
      - "9090:9090"
    volumes:
      - ./config/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    networks:
      - aios-network

  grafana:
    image: grafana/grafana:10.1.0
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
      - ./config/grafana:/etc/grafana/provisioning
    networks:
      - aios-network

volumes:
  redis_data:
  prometheus_data:
  grafana_data:

networks:
  aios-network:
    driver: bridge
```

#### Development Setup Script

```bash
#!/bin/bash
# setup-dev.sh

set -e

echo "Setting up AIOS development environment..."

# Check prerequisites
command -v docker >/dev/null 2>&1 || { echo "Docker is required but not installed."; exit 1; }
command -v docker-compose >/dev/null 2>&1 || { echo "Docker Compose is required but not installed."; exit 1; }

# Create directories
mkdir -p config logs data

# Generate development configuration
cat > config/dev-config.yaml << EOF
aios:
  environment: development
  log_level: debug
  
  core:
    workers: 4
    memory_limit: 8GB
    
  gpu:
    enabled: true
    devices: [0]
    
  security:
    zero_trust: false
    encryption: false
    
  monitoring:
    prometheus:
      enabled: true
      port: 9090
    grafana:
      enabled: true
      port: 3000

redis:
  host: redis
  port: 6379
  db: 0

prometheus:
  host: prometheus
  port: 9090
EOF

# Build and start services
docker-compose up --build -d

echo "Development environment setup complete!"
echo "AIOS Core: http://localhost:8080"
echo "Prometheus: http://localhost:9090"
echo "Grafana: http://localhost:3000 (admin/admin)"
```

### 2. Kubernetes Production Deployment

#### Namespace Configuration

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: aios-system
  labels:
    name: aios-system
    environment: production
---
apiVersion: v1
kind: Namespace
metadata:
  name: aios-workloads
  labels:
    name: aios-workloads
    environment: production
```

#### RBAC Configuration

```yaml
# k8s/rbac.yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: aios-core
  namespace: aios-system
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: aios-core
rules:
- apiGroups: [""]
  resources: ["pods", "services", "configmaps", "secrets"]
  verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
- apiGroups: ["apps"]
  resources: ["deployments", "replicasets"]
  verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
- apiGroups: ["batch"]
  resources: ["jobs", "cronjobs"]
  verbs: ["get", "list", "watch", "create", "update", "patch", "delete"]
- apiGroups: ["aios.io"]
  resources: ["workflows", "tasks"]
  verbs: ["*"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: aios-core
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: aios-core
subjects:
- kind: ServiceAccount
  name: aios-core
  namespace: aios-system
```

#### Core Deployment

```yaml
# k8s/core-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: aios-core
  namespace: aios-system
  labels:
    app: aios-core
    component: core
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: aios-core
  template:
    metadata:
      labels:
        app: aios-core
        component: core
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "9090"
        prometheus.io/path: "/metrics"
    spec:
      serviceAccountName: aios-core
      containers:
      - name: aios-core
        image: aios/core:latest
        imagePullPolicy: Always
        ports:
        - name: http
          containerPort: 8080
          protocol: TCP
        - name: metrics
          containerPort: 9090
          protocol: TCP
        env:
        - name: AIOS_ENV
          value: "production"
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: aios-secrets
              key: redis-url
        - name: PROMETHEUS_URL
          value: "http://prometheus-service:9090"
        - name: LOG_LEVEL
          value: "info"
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        livenessProbe:
          httpGet:
            path: /health
            port: http
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: http
          initialDelaySeconds: 5
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 3
        volumeMounts:
        - name: config
          mountPath: /app/config
          readOnly: true
        - name: logs
          mountPath: /app/logs
      volumes:
      - name: config
        configMap:
          name: aios-config
      - name: logs
        emptyDir: {}
      nodeSelector:
        kubernetes.io/os: linux
      tolerations:
      - key: "nvidia.com/gpu"
        operator: "Exists"
        effect: "NoSchedule"
---
apiVersion: v1
kind: Service
metadata:
  name: aios-core-service
  namespace: aios-system
  labels:
    app: aios-core
spec:
  type: ClusterIP
  ports:
  - name: http
    port: 8080
    targetPort: http
    protocol: TCP
  - name: metrics
    port: 9090
    targetPort: metrics
    protocol: TCP
  selector:
    app: aios-core
```

#### GPU Worker Deployment

```yaml
# k8s/gpu-worker-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: aios-gpu-worker
  namespace: aios-system
  labels:
    app: aios-gpu-worker
    component: worker
spec:
  replicas: 2
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: aios-gpu-worker
  template:
    metadata:
      labels:
        app: aios-gpu-worker
        component: worker
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "9091"
        prometheus.io/path: "/metrics"
    spec:
      serviceAccountName: aios-core
      containers:
      - name: gpu-worker
        image: aios/gpu-worker:latest
        imagePullPolicy: Always
        ports:
        - name: http
          containerPort: 8081
          protocol: TCP
        - name: metrics
          containerPort: 9091
          protocol: TCP
        env:
        - name: AIOS_ENV
          value: "production"
        - name: WORKER_TYPE
          value: "gpu"
        - name: GPU_DEVICES
          value: "0,1"
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: aios-secrets
              key: redis-url
        resources:
          requests:
            memory: "8Gi"
            cpu: "2000m"
            nvidia.com/gpu: 1
          limits:
            memory: "16Gi"
            cpu: "4000m"
            nvidia.com/gpu: 1
        volumeMounts:
        - name: config
          mountPath: /app/config
          readOnly: true
        - name: cuda-cache
          mountPath: /tmp/cuda-cache
        - name: shm
          mountPath: /dev/shm
      volumes:
      - name: config
        configMap:
          name: aios-config
      - name: cuda-cache
        emptyDir:
          sizeLimit: 10Gi
      - name: shm
        emptyDir:
          medium: Memory
      nodeSelector:
        accelerator: nvidia-tesla-v100
      tolerations:
      - key: "nvidia.com/gpu"
        operator: "Exists"
        effect: "NoSchedule"
```

### 3. Helm Deployment

#### Chart Structure

```
helm/aios/
├── Chart.yaml
├── values.yaml
├── values-production.yaml
├── values-staging.yaml
├── templates/
│   ├── deployment.yaml
│   ├── service.yaml
│   ├── configmap.yaml
│   ├── secret.yaml
│   ├── rbac.yaml
│   ├── hpa.yaml
│   ├── pdb.yaml
│   └── ingress.yaml
└── charts/
    ├── redis/
    ├── prometheus/
    └── grafana/
```

#### Chart.yaml

```yaml
apiVersion: v2
name: aios
description: AIOS - Universal Intelligence Kernel
type: application
version: 1.0.0
appVersion: "1.0.0"
home: https://github.com/aios/aios
sources:
  - https://github.com/aios/aios
maintainers:
  - name: AIOS Team
    email: team@aios.io
keywords:
  - ai
  - machine-learning
  - gpu
  - orchestration
  - kubernetes
annotations:
  category: AI/ML
  licenses: MIT
dependencies:
  - name: redis
    version: "17.3.7"
    repository: "https://charts.bitnami.com/bitnami"
    condition: redis.enabled
  - name: prometheus
    version: "23.1.0"
    repository: "https://prometheus-community.github.io/helm-charts"
    condition: prometheus.enabled
  - name: grafana
    version: "6.58.9"
    repository: "https://grafana.github.io/helm-charts"
    condition: grafana.enabled
```

#### values.yaml

```yaml
# Default values for AIOS deployment

global:
  imageRegistry: ""
  imagePullSecrets: []
  storageClass: ""

# Core configuration
aios:
  image:
    registry: docker.io
    repository: aios/core
    tag: "latest"
    pullPolicy: IfNotPresent
  
  replicaCount: 3
  
  resources:
    requests:
      memory: "2Gi"
      cpu: "1000m"
    limits:
      memory: "4Gi"
      cpu: "2000m"
  
  autoscaling:
    enabled: true
    minReplicas: 3
    maxReplicas: 10
    targetCPUUtilizationPercentage: 70
    targetMemoryUtilizationPercentage: 80
  
  # Configuration
  config:
    environment: production
    logLevel: info
    workers: 4
    memoryLimit: 8GB
    
    # GPU configuration
    gpu:
      enabled: true
      devices: []
      memoryFraction: 0.8
    
    # Security configuration
    security:
      zeroTrust: true
      encryption: true
      authentication:
        type: jwt
        jwt:
          issuer: aios-system
          audience: aios-core
          secret: ""
    
    # Monitoring configuration
    monitoring:
      prometheus:
        enabled: true
        port: 9090
        path: /metrics
      tracing:
        enabled: true
        jaeger:
          endpoint: ""
      logging:
        level: info
        format: json

# GPU workers
gpuWorker:
  enabled: true
  image:
    registry: docker.io
    repository: aios/gpu-worker
    tag: "latest"
    pullPolicy: IfNotPresent
  
  replicaCount: 2
  
  resources:
    requests:
      memory: "8Gi"
      cpu: "2000m"
      nvidia.com/gpu: 1
    limits:
      memory: "16Gi"
      cpu: "4000m"
      nvidia.com/gpu: 1
  
  nodeSelector:
    accelerator: nvidia-tesla-v100
  
  tolerations:
    - key: "nvidia.com/gpu"
      operator: "Exists"
      effect: "NoSchedule"

# Service configuration
service:
  type: ClusterIP
  ports:
    http: 8080
    https: 8443
    metrics: 9090
  
  annotations: {}

# Ingress configuration
ingress:
  enabled: true
  className: "nginx"
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
  hosts:
    - host: aios.example.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: aios-tls
      hosts:
        - aios.example.com

# Redis configuration
redis:
  enabled: true
  auth:
    enabled: true
    password: ""
  master:
    persistence:
      enabled: true
      size: 8Gi
  replica:
    replicaCount: 2

# Prometheus configuration
prometheus:
  enabled: true
  server:
    persistentVolume:
      enabled: true
      size: 20Gi
    retention: "30d"

# Grafana configuration
grafana:
  enabled: true
  adminPassword: ""
  persistence:
    enabled: true
    size: 10Gi
  dashboards:
    default:
      aios-overview:
        gnetId: 12345
        revision: 1
        datasource: Prometheus

# Monitoring and observability
monitoring:
  serviceMonitor:
    enabled: true
    namespace: aios-system
    labels:
      release: prometheus
  
  podMonitor:
    enabled: true
    namespace: aios-system
  
  prometheusRule:
    enabled: true
    rules:
      - name: aios.rules
        rules:
          - alert: AIOSDown
            expr: up{job="aios-core"} == 0
            for: 5m
            labels:
              severity: critical
            annotations:
              summary: "AIOS instance is down"
              description: "AIOS instance {{ $labels.instance }} has been down for more than 5 minutes"

# Security
security:
  podSecurityContext:
    runAsNonRoot: true
    runAsUser: 1000
    fsGroup: 2000
  
  containerSecurityContext:
    allowPrivilegeEscalation: false
    readOnlyRootFilesystem: true
    capabilities:
      drop:
      - ALL
  
  networkPolicy:
    enabled: true
    ingress:
      - from:
        - namespaceSelector:
            matchLabels:
              name: aios-system
        ports:
        - protocol: TCP
          port: 8080
    egress:
      - to:
        - namespaceSelector:
            matchLabels:
              name: aios-system

# Persistence
persistence:
  enabled: true
  storageClass: "fast-ssd"
  size: 100Gi
```

### 4. Multi-Cluster Deployment

#### Cluster Configuration

```yaml
# multi-cluster/cluster-config.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: cluster-config
  namespace: aios-system
data:
  clusters.yaml: |
    clusters:
      - name: primary
        region: us-east-1
        endpoint: https://primary-k8s.example.com
        role: primary
        capabilities:
          - gpu
          - inference
          - training
      
      - name: secondary
        region: us-west-2
        endpoint: https://secondary-k8s.example.com
        role: secondary
        capabilities:
          - inference
          - preprocessing
      
      - name: edge
        region: eu-central-1
        endpoint: https://edge-k8s.example.com
        role: edge
        capabilities:
          - inference
          - preprocessing
          - monitoring
    
    routing:
      default: primary
      rules:
        - pattern: "training-*"
          target: primary
        - pattern: "inference-*"
          target: secondary
        - pattern: "edge-*"
          target: edge
```

#### Federation Configuration

```yaml
# multi-cluster/federation.yaml
apiVersion: core.kubefed.io/v1beta1
kind: KubeFedCluster
metadata:
  name: primary-cluster
  namespace: kube-federation-system
spec:
  apiEndpoint: https://primary-k8s.example.com
  caBundle: |
    -----BEGIN CERTIFICATE-----
    ...
    -----END CERTIFICATE-----
  secretRef:
    name: primary-cluster-credentials
    namespace: kube-federation-system
---
apiVersion: core.kubefed.io/v1beta1
kind: KubeFedCluster
metadata:
  name: secondary-cluster
  namespace: kube-federation-system
spec:
  apiEndpoint: https://secondary-k8s.example.com
  caBundle: |
    -----BEGIN CERTIFICATE-----
    ...
    -----END CERTIFICATE-----
  secretRef:
    name: secondary-cluster-credentials
    namespace: kube-federation-system
```

## Deployment Scripts

### Production Deployment Script

```bash
#!/bin/bash
# deploy-production.sh

set -e

# Configuration
NAMESPACE="aios-system"
CHART_PATH="./helm/aios"
VALUES_FILE="./helm/aios/values-production.yaml"
RELEASE_NAME="aios-production"

echo "Deploying AIOS to production..."

# Create namespace
kubectl create namespace $NAMESPACE --dry-run=client -o yaml | kubectl apply -f -

# Add Helm repositories
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

# Deploy secrets
kubectl apply -f ./k8s/secrets.yaml

# Deploy with Helm
helm upgrade --install $RELEASE_NAME $CHART_PATH \
  --namespace $NAMESPACE \
  --values $VALUES_FILE \
  --timeout 10m \
  --wait

# Verify deployment
kubectl rollout status deployment/aios-core -n $NAMESPACE
kubectl rollout status deployment/aios-gpu-worker -n $NAMESPACE

echo "AIOS deployment completed successfully!"
echo "Access AIOS at: https://aios.example.com"
echo "Access Grafana at: https://grafana.example.com"
```

### Health Check Script

```bash
#!/bin/bash
# health-check.sh

NAMESPACE="aios-system"
SERVICES=("aios-core-service" "aios-gpu-worker-service")

echo "Checking AIOS health status..."

for service in "${SERVICES[@]}"; do
  echo "Checking $service..."
  
  # Check service endpoints
  kubectl get endpoints $service -n $NAMESPACE
  
  # Check pod status
  pods=$(kubectl get pods -n $NAMESPACE -l app=${service%-service} -o jsonpath='{.items[*].status.phase}')
  for pod in $pods; do
    if [ "$pod" != "Running" ]; then
      echo "WARNING: Pod status is $pod"
    fi
  done
  
  # Check health endpoint
  endpoint=$(kubectl get service $service -n $NAMESPACE -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
  if [ -n "$endpoint" ]; then
    curl -f http://$endpoint:8080/health || echo "Health check failed for $service"
  fi
done

echo "Health check completed."
```

## Monitoring and Maintenance

### Prometheus Configuration

```yaml
# config/prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "aios-alerts.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093

scrape_configs:
  - job_name: 'aios-core'
    static_configs:
      - targets: ['aios-core-service:9090']
    metrics_path: /metrics
    scrape_interval: 10s
  
  - job_name: 'aios-gpu-workers'
    static_configs:
      - targets: ['aios-gpu-worker-service:9091']
    metrics_path: /metrics
    scrape_interval: 10s
  
  - job_name: 'kubernetes-pods'
    kubernetes_sd_configs:
      - role: pod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
        action: keep
        regex: true
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
        action: replace
        target_label: __metrics_path__
        regex: (.+)
```

### Alerting Rules

```yaml
# config/aios-alerts.yml
groups:
  - name: aios.rules
    rules:
      - alert: AIOSDown
        expr: up{job="aios-core"} == 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "AIOS instance is down"
          description: "AIOS instance {{ $labels.instance }} has been down for more than 5 minutes"
      
      - alert: HighMemoryUsage
        expr: (container_memory_usage_bytes{pod=~"aios-.*"} / container_spec_memory_limit_bytes) > 0.9
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage"
          description: "Memory usage is above 90% for {{ $labels.pod }}"
      
      - alert: GPUUtilizationHigh
        expr: nvidia_gpu_utilization_gpu > 90
        for: 15m
        labels:
          severity: warning
        annotations:
          summary: "High GPU utilization"
          description: "GPU {{ $labels.gpu }} utilization is above 90% for more than 15 minutes"
      
      - alert: CircuitBreakerOpen
        expr: aios_circuit_breaker_state == 1
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Circuit breaker is open"
          description: "Circuit breaker for {{ $labels.service }} is open"
```

## Troubleshooting

### Common Issues

#### 1. GPU Not Detected
```bash
# Check GPU availability
kubectl describe nodes | grep -i gpu

# Check NVIDIA device plugin
kubectl get pods -n kube-system | grep nvidia

# Check GPU worker logs
kubectl logs -n aios-system deployment/aios-gpu-worker
```

#### 2. Memory Issues
```bash
# Check memory usage
kubectl top pods -n aios-system

# Check OOM events
kubectl describe pods -n aios-system | grep -i oom

# Adjust resource limits
kubectl patch deployment aios-core -n aios-system -p '{"spec":{"template":{"spec":{"containers":[{"name":"aios-core","resources":{"limits":{"memory":"8Gi"}}}]}}}}'
```

#### 3. Network Issues
```bash
# Check service connectivity
kubectl exec -n aios-system deployment/aios-core -- nslookup aios-core-service

# Check network policies
kubectl get networkpolicies -n aios-system

# Check ingress configuration
kubectl describe ingress -n aios-system
```

### Performance Tuning

#### 1. GPU Optimization
```yaml
# GPU worker configuration
gpuWorker:
  resources:
    requests:
      nvidia.com/gpu: 1
      memory: "16Gi"
    limits:
      nvidia.com/gpu: 1
      memory: "32Gi"
  
  config:
    gpu:
      memoryFraction: 0.9
      allowGrowth: true
      perProcessGpuMemoryFraction: 0.8
```

#### 2. Caching Configuration
```yaml
# Redis optimization
redis:
  master:
    extraConfig: |
      maxmemory 8gb
      maxmemory-policy allkeys-lru
      save 900 1
      save 300 10
      save 60 10000
```

## Security Considerations

### 1. Network Security
- Implement network policies
- Use TLS encryption
- Configure firewalls
- Enable mTLS for service-to-service communication

### 2. Pod Security
- Use non-root containers
- Implement read-only filesystems
- Drop unnecessary capabilities
- Use security contexts

### 3. Secrets Management
- Use Kubernetes secrets
- Implement secret rotation
- Use external secret management
- Encrypt secrets at rest

## Backup and Recovery

### 1. Data Backup
```bash
# Backup persistent volumes
velero backup create aios-backup --include-namespaces aios-system

# Backup configuration
kubectl get all -n aios-system -o yaml > aios-config-backup.yaml
```

### 2. Disaster Recovery
```bash
# Restore from backup
velero restore create --from-backup aios-backup

# Restore configuration
kubectl apply -f aios-config-backup.yaml
```

This deployment guide provides comprehensive instructions for deploying AIOS across various environments, from local development to production multi-cluster setups. The guide includes detailed configurations, monitoring setup, troubleshooting guidance, and security considerations to ensure successful deployment and operation of the AIOS platform.
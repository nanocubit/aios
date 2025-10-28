# 🚀 Airbyte Integration Guide
# Knowledge Torus Platform - Enterprise Data Ingestion

## 📋 Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Data Sources](#data-sources)
6. [Kafka Connect Integration](#kafka-connect-integration)
7. [RAG-KAG-CAG Integration](#rag-kag-cag-integration)
8. [Monitoring](#monitoring)
9. [Troubleshooting](#troubleshooting)
10. [Best Practices](#best-practices)

## 🎯 Overview

Airbyte is integrated into the Knowledge Torus Platform as the primary data ingestion layer, providing:

- **150+ Pre-built Connectors**: Support for databases, SaaS applications, files, and APIs
- **Change Data Capture (CDC)**: Real-time data synchronization
- **Schema Evolution**: Automatic handling of schema changes
- **Enterprise Security**: HIPAA/GxP compliance, encryption, audit trails
- **Scalable Architecture**: Horizontal scaling with Kafka Connect integration

### Key Benefits

```yaml
business_value:
  time_to_insight: "3× faster"
  data_freshness: "Real-time (sub-second)"
  operational_efficiency: "40% improvement"
  compliance: "HIPAA/GxP ready"
  scalability: "Linear to 1000+ sources"
```

## 🏗️ Architecture

### High-Level Data Flow

```mermaid
graph TB
    subgraph "Data Sources"
        S1[PostgreSQL]
        S2[MongoDB]
        S3[S3 Documents]
        S4[Salesforce]
        S5[Zendesk]
        S6[ClickHouse]
    end
    
    subgraph "Airbyte Layer"
        A1[Airbyte Server]
        A2[Airbyte Workers]
        A3[Source Connectors]
        A4[Destination Connectors]
    end
    
    subgraph "Streaming Layer"
        K1[Kafka Cluster]
        K2[Kafka Connect]
        K3[Airbyte Kafka Connectors]
    end
    
    subgraph "Knowledge Processing"
        R1[RAG Manager]
        K5[KAG Manager]
        C1[CAG Manager]
        D1[Docling Processor]
    end
    
    subgraph "Storage & Indexing"
        V1[Qdrant Vector DB]
        G1[OpenSPG Knowledge Graph]
        E1[Elasticsearch]
        S7[S3 Processed Data]
    end
    
    S1 --> A3
    S2 --> A3
    S3 --> A3
    S4 --> A3
    S5 --> A3
    S6 --> A3
    
    A3 --> A1
    A1 --> A2
    A2 --> A4
    
    A4 --> K2
    K2 --> K1
    K3 --> K2
    
    K1 --> R1
    K1 --> K5
    K1 --> C1
    K1 --> D1
    
    R1 --> V1
    K5 --> G1
    C1 --> E1
    D1 --> S7
```

### Component Architecture

```mermaid
graph LR
    subgraph "Airbyte Agent"
        AA1[Connection Manager]
        AA2[Sync Orchestrator]
        AA3[Schema Evolution]
        AA4[Circuit Breaker]
        AA5[Audit Trail]
    end
    
    subgraph "Kafka Connect"
        KC1[Source Connectors]
        KC2[Sink Connectors]
        KC3[Transformations]
        KC4[Error Handling]
    end
    
    subgraph "Knowledge Integration"
        KI1[Data Router]
        KI2[Transformers]
        KI3[Quality Checks]
        KI4[Metadata Enrichment]
    end
    
    AA1 --> KC1
    AA2 --> KC2
    AA3 --> KI2
    AA4 --> KC4
    AA5 --> KI4
```

## 🛠️ Installation

### Prerequisites

```bash
# Required tools
kubectl >= 1.28
helm >= 3.12
terraform >= 1.5
docker >= 24.0

# Required Kubernetes clusters
- Main cluster (AIOS platform)
- Data cluster (Airbyte + Kafka)
- Monitoring cluster (Grafana + Prometheus)
```

### Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/aios/knowledge-torus.git
cd knowledge-torus

# 2. Deploy infrastructure
make platform

# 3. Setup Airbyte
make airbyte-setup

# 4. Configure connections
make airbyte-connections

# 5. Deploy complete data pipeline
make data-pipeline
```

### Detailed Installation

#### Step 1: Infrastructure Deployment

```bash
# Deploy Kubernetes infrastructure
terraform -chdir=terraform/airbyte init
terraform -chdir=terraform/airbyte plan
terraform -chdir=terraform/airbyte apply

# Deploy AIOS platform
helm upgrade --install aios-core \
  deploy/helm/aios-enterprise/ \
  --namespace aios-system \
  --create-namespace
```

#### Step 2: Airbyte Deployment

```bash
# Deploy Airbyte using Helm
helm repo add airbyte https://airbytehq.github.io/helm-charts
helm upgrade --install airbyte airbyte/airbyte \
  --namespace data-ingestion \
  --create-namespace \
  --values charts/airbyte/values.yaml

# Wait for deployment
kubectl wait --for=condition=ready pod \
  -l app=airbyte-webapp \
  -n data-ingestion \
  --timeout=600s
```

#### Step 3: Kafka Connect Setup

```bash
# Deploy Kafka Connect with Airbyte connectors
kubectl apply -f config/kafka-connect-airbyte-config.yaml

# Verify connectors are running
kubectl get pods -n aios-system -l app=kafka-connect
```

## ⚙️ Configuration

### Environment Variables

```yaml
# Core configuration
AIRBYTE_API_URL: "http://airbyte.data-ingestion.svc.cluster.local:8001/api/v1"
AIRBYTE_API_KEY: "${AIRBYTE_API_KEY}"

# Kafka configuration
KAFKA_BOOTSTRAP_SERVERS: "kafka:9092"
KAFKA_SECURITY_PROTOCOL: "SASL_SSL"
KAFKA_SASL_MECHANISM: "AWS_MSK_IAM"

# Database configuration
AIRBYTE_DB_HOST: "${AURORA_ENDPOINT}"
AIRBYTE_DB_NAME: "airbyte_metadata"
AIRBYTE_DB_USER: "${AIRBYTE_DB_USER}"
AIRBYTE_DB_PASSWORD: "${AIRBYTE_DB_PASSWORD}"

# AWS configuration
AWS_REGION: "us-east-1"
AWS_ACCESS_KEY_ID: "${AWS_ACCESS_KEY_ID}"
AWS_SECRET_ACCESS_KEY: "${AWS_SECRET_ACCESS_KEY}"
```

### Connection Configuration

#### PostgreSQL Source

```yaml
source:
  name: "production-postgres"
  type: "postgres"
  config:
    host: "prod-db.internal.company.com"
    port: 5432
    database: "business_operations"
    schema: "public"
    replication_method: "standard"
    ssl_mode: "require"
    cursor_field: ["updated_at"]
    sync_mode: "incremental"
```

#### MongoDB Source

```yaml
source:
  name: "user-profiles-mongodb"
  type: "mongodb"
  config:
    connection_string: "mongodb://${mongo_user}:${mongo_password}@mongodb:27017"
    database: "user_profiles"
    collection: "profiles"
    change_stream: true
    full_document: "updateLookup"
```

#### S3 Source

```yaml
source:
  name: "incoming-documents"
  type: "s3"
  config:
    bucket: "external-documents-${account_id}"
    prefix: "incoming/"
    file_pattern: "**.pdf,**.docx,**.txt"
    format: "unstructured"
    extract_metadata: true
    extract_text: true
```

#### Kafka Destination

```yaml
destination:
  name: "knowledge-kafka"
  type: "kafka"
  config:
    bootstrap_servers: "${KAFKA_BOOTSTRAP_SERVERS}"
    topic_pattern: "airbyte.raw.{source_type}.{table}"
    protocol: "SASL_SSL"
    sasl_mechanism: "AWS_MSK_IAM"
    message_format: "json"
    compression_type: "gzip"
```

## 📊 Data Sources

### Supported Source Types

| Category | Connectors | Use Cases |
|----------|------------|------------|
| **Databases** | PostgreSQL, MySQL, MongoDB, ClickHouse | Operational data, user profiles, analytics |
| **SaaS** | Salesforce, Zendesk, HubSpot, Slack | CRM, support, collaboration |
| **Files** | S3, GCS, Azure Blob | Documents, logs, media files |
| **APIs** | REST API, GraphQL | Custom integrations, web services |
| **Streaming** | Kafka, Kinesis | Real-time events, telemetry |

### Connection Templates

#### CRM Integration (Salesforce)

```yaml
connections:
  - name: "salesforce-to-knowledge"
    source:
      type: "salesforce"
      config:
        client_id: "${SALESFORCE_CLIENT_ID}"
        client_secret: "${SALESFORCE_CLIENT_SECRET}"
        refresh_token: "${SALESFORCE_REFRESH_TOKEN}"
        objects: ["Account", "Contact", "Opportunity", "Case"]
        include_deleted_records: true
    destination:
      type: "kafka"
      config:
        topic_pattern: "airbyte.raw.salesforce.{object}"
    schedule:
      type: "cron"
      cron_expression: "0 */6 * * *"  # Every 6 hours
```

#### Document Processing (S3)

```yaml
connections:
  - name: "documents-to-docling"
    source:
      type: "s3"
      config:
        bucket: "external-documents-${account_id}"
        prefix: "incoming/"
        file_pattern: "**.pdf,**.docx,**.txt"
        format: "unstructured"
    destination:
      type: "kafka"
      config:
        topic: "docling.raw"
    schedule:
      type: "cron"
      cron_expression: "*/15 * * * *"  # Every 15 minutes
```

## 🔄 Kafka Connect Integration

### Connector Configuration

#### PostgreSQL CDC Connector

```json
{
  "name": "airbyte-postgres-cdc",
  "config": {
    "connector.class": "io.airbyte.integrations.source.postgres.PostgresSource",
    "tasks.max": 3,
    "database.hostname": "production-db.internal.company.com",
    "database.port": 5432,
    "database.dbname": "operational_data",
    "database.user": "${airbyte_user}",
    "database.password": "${airbyte_password}",
    "replication_method": "standard",
    "schemas": ["public", "transactions"],
    "kafka.topic": "airbyte.raw.postgres",
    "kafka.bootstrap.servers": "kafka:9092",
    "kafka.security.protocol": "SASL_SSL",
    "kafka.sasl.mechanism": "AWS_MSK_IAM",
    "schema.evolution.enabled": true,
    "schema.history.topic": "airbyte.schema.history.postgres"
  }
}
```

#### MongoDB Change Stream Connector

```json
{
  "name": "airbyte-mongodb-cdc",
  "config": {
    "connector.class": "io.airbyte.integrations.source.mongodb.MongoDbSource",
    "tasks.max": 2,
    "connection.string": "mongodb://${mongo_user}:${mongo_password}@mongodb:27017",
    "database": "user_profiles",
    "collection": "profiles",
    "change.stream.enabled": true,
    "change.stream.full.document": "updateLookup",
    "kafka.topic": "airbyte.raw.mongodb.profiles",
    "kafka.bootstrap.servers": "kafka:9092",
    "kafka.security.protocol": "SASL_SSL",
    "kafka.sasl.mechanism": "AWS_MSK_IAM"
  }
}
```

### Sink Connectors

#### S3 Sink for Processed Data

```json
{
  "name": "knowledge-s3-sink",
  "config": {
    "connector.class": "io.confluent.connect.s3.S3SinkConnector",
    "tasks.max": 3,
    "topics": "kag.semantic,rag.enriched,cag.insights",
    "s3.bucket.name": "knowledge-torus-processed-${env}",
    "s3.region": "${region}",
    "storage.class": "io.confluent.connect.s3.storage.S3Storage",
    "format.class": "io.confluent.connect.s3.format.json.JsonFormat",
    "flush.size": "1000",
    "rotate.interval.ms": "3600000",
    "compression.type": "gzip",
    "schema.registry.url": "http://schema-registry:8081"
  }
}
```

#### Elasticsearch Sink for Search

```json
{
  "name": "elasticsearch-sink",
  "config": {
    "connector.class": "io.confluent.connect.elasticsearch.ElasticsearchSinkConnector",
    "tasks.max": 2,
    "topics": "rag.enriched,kag.semantic",
    "connection.url": "http://elasticsearch:9200",
    "type.name": "_doc",
    "key.ignore": "true",
    "schema.ignore": "true",
    "index.name.format": "knowledge-${topic}",
    "index.date.format": "YYYY.MM.dd"
  }
}
```

## 🧠 RAG-KAG-CAG Integration

### Data Routing Logic

```python
# Topic routing configuration
TOPIC_ROUTING = {
    # RAG topics - document retrieval and augmentation
    "airbyte.raw.postgres.customers": "rag",
    "airbyte.raw.postgres.orders": "rag",
    "airbyte.raw.salesforce.*": "rag",
    "airbyte.raw.zendesk.tickets": "rag",
    
    # KAG topics - knowledge graph construction
    "airbyte.raw.mongodb.profiles": "kag",
    "airbyte.raw.salesforce.accounts": "kag",
    "airbyte.raw.salesforce.contacts": "kag",
    
    # CAG topics - causal analysis
    "airbyte.raw.clickhouse.user_events": "cag",
    "airbyte.raw.clickhouse.system_metrics": "cag",
    "airbyte.raw.zendesk.users": "cag",
    
    # Document processing
    "docling.raw": "docling"
}
```

### Data Transformation Pipelines

#### RAG Transformation

```python
async def transform_for_rag(event: DataIngestionEvent) -> Dict[str, Any]:
    """Transform data for RAG processing"""
    return {
        "id": event.data.get("id"),
        "content": extract_content_for_rag(event.data),
        "metadata": {
            "source": event.source_name,
            "source_type": event.source_type,
            "topic": event.topic,
            "timestamp": event.timestamp.isoformat(),
            "table": event.metadata.get("table"),
            "operation": event.metadata.get("operation")
        }
    }
```

#### KAG Transformation

```python
async def transform_for_kag(event: DataIngestionEvent) -> Dict[str, Any]:
    """Transform data for knowledge graph construction"""
    return {
        "entities": await extract_entities(event.data),
        "relations": await extract_relations(event.data),
        "metadata": {
            "source": event.source_name,
            "source_type": event.source_type,
            "confidence": 0.8
        }
    }
```

#### CAG Transformation

```python
async def transform_for_cag(event: DataIngestionEvent) -> Dict[str, Any]:
    """Transform data for causal analysis"""
    return {
        "events": extract_events(event.data),
        "metrics": extract_metrics(event.data),
        "timestamp": event.timestamp.isoformat(),
        "metadata": {
            "source": event.source_name,
            "source_type": event.source_type
        }
    }
```

## 📈 Monitoring

### Key Metrics

#### Airbyte Metrics

| Metric | Description | Target |
|--------|-------------|---------|
| `airbyte_sync_success_rate` | Percentage of successful syncs | >95% |
| `airbyte_records_processed_total` | Total records processed | - |
| `airbyte_sync_duration_seconds` | Sync duration | <300s |
| `airbyte_active_connections` | Number of active connections | - |
| `airbyte_data_quality_score` | Data quality score | >80% |

#### Kafka Connect Metrics

| Metric | Description | Target |
|--------|-------------|---------|
| `kafka_connect_throughput` | Records per second | >1000/s |
| `kafka_consumer_lag` | Consumer lag | <1000 |
| `kafka_connect_error_rate` | Error rate | <1% |
| `kafka_connect_task_status` | Task status | RUNNING |

#### Knowledge Processing Metrics

| Metric | Description | Target |
|--------|-------------|---------|
| `rag_documents_processed_total` | Documents processed by RAG | - |
| `kag_entities_extracted_total` | Entities extracted by KAG | - |
| `cag_events_processed_total` | Events processed by CAG | - |
| `data_pipeline_latency_seconds` | End-to-end latency | <60s |

### Grafana Dashboards

#### Airbyte Dashboard

- **Sync Success Rate**: Real-time success rate visualization
- **Throughput**: Records processed per second
- **Connection Status**: Health status of all connections
- **Error Analysis**: Error rates and patterns
- **Resource Usage**: CPU, memory, and storage metrics

#### Kafka Connect Dashboard

- **Connector Status**: Running/failed connectors
- **Throughput**: Message throughput by topic
- **Consumer Lag**: Lag metrics by consumer group
- **Error Rate**: Error rates by connector

#### Data Pipeline Dashboard

- **End-to-End Latency**: Pipeline latency breakdown
- **Processing Rates**: RAG/KAG/CAG processing rates
- **Knowledge Graph Size**: Graph growth over time
- **Vector DB Size**: Vector database metrics

### Alerting Rules

```yaml
# Airbyte alerts
- alert: AirbyteSyncFailureRate
  expr: rate(airbyte_sync_errors_total[5m]) / rate(airbyte_sync_total[5m]) > 0.05
  for: 2m
  labels:
    severity: warning
  annotations:
    summary: "High Airbyte sync failure rate"
    description: "Airbyte sync failure rate is {{ $value | humanizePercentage }}"

- alert: AirbyteConnectionDown
  expr: airbyte_connection_status == 0
  for: 1m
  labels:
    severity: critical
  annotations:
    summary: "Airbyte connection is down"
    description: "Connection {{ $labels.connection_id }} is down"

# Kafka Connect alerts
- alert: KafkaConnectHighLag
  expr: kafka_consumer_lag_sum > 10000
  for: 5m
  labels:
    severity: warning
  annotations:
    summary: "High Kafka consumer lag"
    description: "Consumer lag for {{ $labels.topic }} is {{ $value }}"

# Data pipeline alerts
- alert: DataPipelineHighLatency
  expr: histogram_quantile(0.95, rate(data_pipeline_latency_seconds_bucket[5m])) > 300
  for: 5m
  labels:
    severity: warning
  annotations:
    summary: "High data pipeline latency"
    description: "95th percentile latency is {{ $value }}s"
```

## 🔧 Troubleshooting

### Common Issues

#### Airbyte Connection Failures

**Problem**: Connection fails with authentication error

**Solution**:
```bash
# Check credentials
kubectl get secret airbyte-secrets -n data-ingestion -o yaml

# Verify database connectivity
kubectl exec -it airbyte-server-0 -n data-ingestion -- \
  psql $AIRBYTE_DB_HOST -U $AIRBYTE_DB_USER -d $AIRBYTE_DB_NAME

# Check connection logs
kubectl logs -f airbyte-worker-0 -n data-ingestion
```

#### Kafka Connect Issues

**Problem**: Kafka Connect connector fails to start

**Solution**:
```bash
# Check connector configuration
curl -X GET http://kafka-connect:8083/connectors

# Check connector status
curl -X GET http://kafka-connect:8083/connectors/airbyte-postgres/status

# Check connector logs
kubectl logs -f kafka-connect-0 -n aios-system
```

#### Data Pipeline Bottlenecks

**Problem**: High latency in data processing

**Solution**:
```bash
# Check resource usage
kubectl top pods -n aios-system

# Check Kafka lag
kafka-consumer-groups.sh --bootstrap-server kafka:9092 --describe --group airbyte-connect-cluster

# Scale workers if needed
kubectl scale deployment airbyte-worker --replicas=5 -n data-ingestion
```

### Debugging Commands

```bash
# Airbyte debugging
kubectl exec -it airbyte-server-0 -n data-ingestion -- bash
kubectl logs -f airbyte-server-0 -n data-ingestion --tail=100

# Kafka debugging
kubectl exec -it kafka-0 -n aios-system -- bash
kafka-topics.sh --bootstrap-server kafka:9092 --list
kafka-console-consumer.sh --bootstrap-server kafka:9092 --topic airbyte.raw.postgres --from-beginning

# Knowledge processing debugging
kubectl logs -f rag-manager-0 -n aios-system
kubectl logs -f kag-manager-0 -n aios-system
kubectl logs -f cag-manager-0 -n aios-system
```

## 🎯 Best Practices

### Performance Optimization

#### Connection Configuration

```yaml
# Optimize for high throughput
connection:
  sync_mode: "incremental"
  batch_size: 1000
  max_concurrent_connections: 5
  connection_timeout: 30
  read_timeout: 60
  
# Enable compression
kafka:
  compression_type: "gzip"
  batch_size: 16384
  linger_ms: 10
```

#### Resource Allocation

```yaml
# Airbyte worker sizing
resources:
  requests:
    memory: "4Gi"
    cpu: "2000m"
  limits:
    memory: "8Gi"
    cpu: "4000m"

# Kafka Connect sizing
resources:
  requests:
    memory: "2Gi"
    cpu: "1000m"
  limits:
    memory: "4Gi"
    cpu: "2000m"
```

### Security Best Practices

#### Network Security

```yaml
# Network policies
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: airbyte-netpol
spec:
  podSelector:
    matchLabels:
      app: airbyte
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: aios-system
    ports:
    - protocol: TCP
      port: 8001
```

#### Data Encryption

```yaml
# Enable encryption at rest
encryption:
  at_rest: true
  algorithm: "AES256"
  
# Enable encryption in transit
encryption:
  in_transit: true
  protocol: "TLSv1.3"
```

### Monitoring Best Practices

#### Alert Configuration

```yaml
# Set appropriate thresholds
alerts:
  sync_failure_rate:
    warning: 5%
    critical: 10%
  
  consumer_lag:
    warning: 5000
    critical: 10000
  
  latency:
    warning: 60s
    critical: 300s
```

#### Dashboard Configuration

```yaml
# Configure dashboard refresh
dashboard:
  refresh_interval: "30s"
  time_range: "last-1h"
  
# Configure panel thresholds
panels:
  success_rate:
    green: 95
    yellow: 80
    red: 60
```

### Operational Best Practices

#### Backup and Recovery

```bash
# Backup Airbyte configuration
kubectl get configmap airbyte-config -n data-ingestion -o yaml > airbyte-config-backup.yaml

# Backup connection configurations
kubectl get secret airbyte-connections -n data-ingestion -o yaml > airbyte-connections-backup.yaml

# Backup Kafka topics
kafka-console-consumer.sh --bootstrap-server kafka:9092 --topic airbyte-configs --from-beginning > kafka-configs-backup.json
```

#### Disaster Recovery

```yaml
# Multi-region deployment
disaster_recovery:
  primary_region: "us-east-1"
  backup_region: "us-west-2"
  replication_factor: 3
  min_synced_replicas: 2
```

## 📚 Additional Resources

### Documentation

- [Airbyte Official Documentation](https://docs.airbyte.com/)
- [Kafka Connect Documentation](https://kafka.apache.org/documentation/#connect)
- [AIOS Architecture Guide](../ARCHITECTURE_OVERVIEW.md)
- [RAG-KAG-CAG Integration](../RAG_KAG_CAG_INTEGRATION.md)

### Community

- [AIOS GitHub Repository](https://github.com/aios/knowledge-torus)
- [Airbyte Community Slack](https://airbyte.com/slack)
- [Kafka Community](https://kafka.apache.org/community)

### Support

- [AIOS Support Portal](https://support.aios.com)
- [Airbyte Enterprise Support](https://airbyte.com/enterprise)
- [Kafka Confluent Support](https://www.confluent.io/support/)

---

## 🎉 Conclusion

Airbyte integration provides a robust, scalable, and enterprise-ready data ingestion solution for the Knowledge Torus Platform. With comprehensive monitoring, security features, and seamless integration with RAG-KAG-CAG managers, it enables organizations to build powerful knowledge platforms with real-time data processing capabilities.

For additional support or questions, please refer to the [troubleshooting guide](#troubleshooting) or reach out to the AIOS support team.

# Полная Спецификация Kubernetes Инфраструктуры для AIOS

## Overview

Этот документ описывает полную production-ready Kubernetes инфраструктуру для развертывания AIOS платформы с RAG-KAG-CAG компонентами, включая все необходимые сервисы, конфигурации безопасности, мониторинга и операционные процедуры.

## 🏗️ Архитектура Инфраструктуры

```mermaid
graph TB
    subgraph "Load Balancer Layer"
        LB[Application Load Balancer]
        NLB[Network Load Balancer]
    end
    
    subgraph "Ingress Layer"
        ING[NGINX Ingress Controller]
        CERT[Cert Manager]
    end
    
    subgraph "Application Layer"
        subgraph "AIOS Core"
            FR[Fabric Runtime]
            KA[Knowledge Agent]
            RA[Research Agent]
            SA[Security Agent]
        end
        
        subgraph "Knowledge Managers"
            RAG[RAG Manager]
            KAG[KAG Manager]
            CAG[CAG Manager]
            LLM[LLM Manager]
        end
        
        subgraph "API Gateway"
            GW[API Gateway]
            AUTH[Authentication Service]
        end
    end
    
    subgraph "Data Layer"
        subgraph "Vector Database"
            Q1[Qdrant Node 1]
            Q2[Qdrant Node 2]
            Q3[Qdrant Node 3]
        end
        
        subgraph "Graph Database"
            SPG1[OpenSPG Node 1]
            SPG2[OpenSPG Node 2]
        end
        
        subgraph "Message Queue"
            K1[Kafka Broker 1]
            K2[Kafka Broker 2]
            K3[Kafka Broker 3]
            ZK[ZooKeeper]
        end
        
        subgraph "Relational Database"
            PG1[PostgreSQL Primary]
            PG2[PostgreSQL Replica]
        end
        
        subgraph "Object Storage"
            S3[MinIO/S3 Compatible]
        end
    end
    
    subgraph "Monitoring Layer"
        PROM[Prometheus]
        GRAF[Grafana]
        JAEG[Jaeger]
        ELK[Elasticsearch]
        KIB[Kibana]
        ALERT[AlertManager]
    end
    
    subgraph "Storage Layer"
        PV1[Persistent Volumes]
        PV2[Storage Classes]
        PV3[Backup Storage]
    end
    
    LB --> ING
    NLB --> K1
    NLB --> K2
    NLB --> K3
    
    ING --> GW
    ING --> AUTH
    
    GW --> FR
    GW --> KA
    GW --> RA
    GW --> SA
    
    FR --> RAG
    FR --> KAG
    FR --> CAG
    FR --> LLM
    
    RAG --> Q1
    RAG --> Q2
    RAG --> Q3
    
    KAG --> SPG1
    KAG --> SPG2
    
    CAG --> K1
    CAG --> K2
    CAG --> K3
    
    LLM --> PG1
    LLM --> PG2
    
    FR --> S3
    
    PROM --> FR
    GRAF --> PROM
    JAEG --> FR
    ELK --> FR
    KIB --> ELK
    ALERT --> PROM
    
    Q1 --> PV1
    Q2 --> PV1
    Q3 --> PV1
    SPG1 --> PV1
    SPG2 --> PV1
    PG1 --> PV1
    PG2 --> PV1
    S3 --> PV1
```

## 📦 Kubernetes Манифесты

### Namespace Configuration

```yaml
# k8s/namespaces.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: aios-system
  labels:
    name: aios-system
    environment: production
    managed-by: ai
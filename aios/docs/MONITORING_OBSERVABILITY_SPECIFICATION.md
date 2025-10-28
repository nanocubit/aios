# Комплексная Система Мониторинга и Observability для AIOS

## Overview

Этот документ описывает полную систему мониторинга и observability для AIOS платформы, включая метрики, логирование, трассировку, алертинг и визуализацию для всех компонентов RAG-KAG-CAG и инфраструктуры.

## 🏗️ Архитектура Observability Stack

```mermaid
graph TB
    subgraph "Data Collection Layer"
        A1[Application Metrics]
        A2[Infrastructure Metrics]
        A3[Business Metrics]
        A4[Security Metrics]
        A5[Custom Metrics]
    end
    
    subgraph "Processing Layer"
        B1[Prometheus]
        B2[Jaeger]
        B3[Fluentd]
        B4[Elasticsearch]
        B5[ Loki]
    end
    
    subgraph "Storage Layer"
        C1[Prometheus TSDB]
        C2[Jaeger Storage]
        C3[Elasticsearch Cluster]
        C4[Loki Storage]
    end
    
    subgraph "Visualization Layer"
        D1[Grafana]
        D2[Kibana]
        D3[Jaeger UI]
        D4[Custom Dashboards]
    end
    
    subgraph "Alerting Layer"
        E1[AlertManager]
        E2[PagerDuty]
        E3[Slack]
        E4[Email]
        E5[Webhooks]
    end
    
    A1 --> B1
    A2 --> B1
    A3 --> B1
    A4 --> B1
    A5 --> B1
    
    A1 --> B2
    A2 --> B2
    A3 --> B2
    
    A1 --> B3
    A2 --> B3
    A3 --> B3
    A4 --> B3
    A5 --> B3
    
    B1 --> C1
    B2 --> C2
    B3 --> C4
    B4 --> C3
    B5 --> C4
    
    C1 --> D1
    C2 --> D3
    C3 --> D2
    C4 --> D2
    
    B1 --> E1
    E1 --> E2
    E1 --> E3
    E1 --> E4
    E1 --> E5
```

## 📊 Метрики и KPIs

### Application Metrics

```python
# aios/monitoring/metrics_collector.py
import asyncio
import logging
import time
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import json
from prometheus_client import Counter, Histogram, Gauge, Summary, CollectorRegistry

@dataclass
class MetricDefinition:
    """Определение метрики."""
    name: str
    description: str
    metric_type: str  # counter, histogram, gauge, summary
    labels: List[str] = field(default_factory=list)
    unit: str = ""

class AIOSMetricsCollector:
    """
    Комплексный сборщик метрик для AIOS платформы.
    """
    
    def __init__(self, registry: Optional[CollectorRegistry] = None):
        self.registry = registry or CollectorRegistry()
        self.logger = logging.getLogger(__name__)
        
        # Инициализация метрик
        self._initialize_rag_metrics()
        self._initialize_kag_metrics()
        self._initialize_cag_metrics()
        self._initialize_llm_metrics()
        self._initialize_infrastructure_metrics()
        self._initialize_business_metrics()
        self._initialize_security_metrics()
        
        # Агрегированные метрики
        self.aggregated_metrics = {}
        
        # Исторические данные
        self.metrics_history = {}
        
        self.logger.info("AIOS Metrics Collector initialized")
    
    def _initialize_rag_metrics(self):
        """Инициализация метрик RAG."""
        self.rag_metrics = {
            'queries_total': Counter(
                'aios_rag_queries_total',
                'Total number of RAG queries processed',
                ['agent', 'query_type', 'status'],
                registry=self.registry
            ),
            'query_duration': Histogram(
                'aios_rag_query_duration_seconds',
                'RAG query processing duration',
                ['agent', 'query_type'],
                buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0],
                registry=self.registry
            ),
            'retrieved_documents': Histogram(
                'aios_rag_retrieved_documents_count',
                'Number of documents retrieved per query',
                ['agent', 'query_type'],
                buckets=[1, 5, 10, 20, 50, 100],
                registry=self.registry
            ),
            'relevance_score': Histogram(
                'aios_rag_relevance_score',
                'Relevance score of retrieved documents',
                ['agent', 'source_type'],
                buckets=[0.1, 0.3, 0.5, 0.7, 0.9, 1.0],
                registry=self.registry
            ),
            'cache_hit_rate': Gauge(
                'aios_rag_cache_hit_rate',
                'RAG cache hit rate',
                ['agent', 'cache_level'],
                registry=self.registry
            ),
            'embedding_generation_duration': Histogram(
                'aios_rag_embedding_generation_duration_seconds',
                'Embedding generation duration',
                ['model', 'batch_size'],
                buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0],
                registry=self.registry
            )
        }
    
    def _initialize_kag_metrics(self):
        """Инициализация метрик KAG."""
        self.kag_metrics = {
            'graph_updates_total': Counter(
                'aios_kag_graph_updates_total',
                'Total number of graph updates',
                ['agent', 'update_type', 'status'],
                registry=self.registry
            ),
            'entities_extracted': Histogram(
                'aios_kag_entities_extracted_count',
                'Number of entities extracted per document',
                ['agent', 'document_type', 'model'],
                buckets=[1, 5, 10, 25, 50, 100],
                registry=self.registry
            ),
            'relations_extracted': Histogram(
                'aios_kag_relations_extracted_count',
                'Number of relations extracted per document',
                ['agent', 'document_type', 'model'],
                buckets=[1, 5, 10, 25, 50, 100],
                registry=self.registry
            ),
            'graph_query_duration': Histogram(
                'aios_kag_graph_query_duration_seconds',
                'Graph query processing duration',
                ['agent', 'query_type', 'complexity'],
                buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0],
                registry=self.registry
            ),
            'reasoning_depth': Histogram(
                'aios_kag_reasoning_depth',
                'Reasoning depth achieved',
                ['agent', 'reasoning_algorithm'],
                buckets=[1, 2, 3, 5, 7, 10],
                registry=self.registry
            ),
            'graph_size': Gauge(
                'aios_kag_graph_size',
                'Current graph size',
                ['metric_type'],  # nodes, edges, properties
                registry=self.registry
            )
        }
    
    def _initialize_cag_metrics(self):
        """Инициализация метрик CAG."""
        self.cag_metrics = {
            'causal_inferences_total': Counter(
                'aios_cag_causal_inferences_total',
                'Total number of causal inferences performed',
                ['agent', 'inference_type', 'status'],
                registry=self.registry
            ),
            'actions_recommended': Histogram(
                'aios_cag_actions_recommended_count',
                'Number of actions recommended per analysis',
                ['agent', 'context_type', 'strategy'],
                buckets=[1, 3, 5, 10, 20],
                registry=self.registry
            ),
            'causal_confidence': Histogram(
                'aios_cag_causal_confidence',
                'Confidence score of causal relationships',
                ['agent', 'relationship_type'],
                buckets=[0.1, 0.3, 0.5, 0.7, 0.9, 1.0],
                registry=self.registry
            ),
            'temporal_analysis_duration': Histogram(
                'aios_cag_temporal_analysis_duration_seconds',
                'Temporal analysis processing duration',
                ['agent', 'time_window'],
                buckets=[0.1, 0.5, 1.0, 2.0, 5.0],
                registry=self.registry
            ),
            'impact_prediction_accuracy': Gauge(
                'aios_cag_impact_prediction_accuracy',
                'Accuracy of impact predictions',
                ['agent', 'prediction_type'],
                registry=self.registry
            )
        }
    
    def _initialize_llm_metrics(self):
        """Инициализация метрик LLM."""
        self.llm_metrics = {
            'requests_total': Counter(
                'aios_llm_requests_total',
                'Total number of LLM requests',
                ['agent', 'provider', 'model', 'status'],
                registry=self.registry
            ),
            'request_duration': Histogram(
                'aios_llm_request_duration_seconds',
                'LLM request processing duration',
                ['agent', 'provider', 'model'],
                buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0],
                registry=self.registry
            ),
            'tokens_processed': Histogram(
                'aios_llm_tokens_processed_count',
                'Number of tokens processed per request',
                ['agent', 'provider', 'model', 'direction'],  # input, output
                buckets=[100, 500, 1000, 2000, 4000, 8000],
                registry=self.registry
            ),
            'cost_per_request': Histogram(
                'aios_llm_cost_per_request_dollars',
                'Cost per LLM request',
                ['agent', 'provider', 'model'],
                buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0],
                registry=self.registry
            ),
            'rate_limit_hits': Counter(
                'aios_llm_rate_limit_hits_total',
                'Total number of rate limit hits',
                ['agent', 'provider'],
                registry=self.registry
            ),
            'model_switches': Counter(
                'aios_llm_model_switches_total',
                'Total number of model switches',
                ['agent', 'from_provider', 'to_provider'],
                registry=self.registry
            )
        }
    
    def _initialize_infrastructure_metrics(self):
        """Инициализация инфраструктурных метрик."""
        self.infrastructure_metrics = {
            'kafka_messages_total': Counter(
                'aios_infrastructure_kafka_messages_total',
                'Total Kafka messages processed',
                ['topic', 'operation'],  # produce, consume
                registry=self.registry
            ),
            'kafka_lag': Gauge(
                'aios_infrastructure_kafka_lag_messages',
                'Kafka consumer lag',
                ['topic', 'consumer_group'],
                registry=self.registry
            ),
            'qdrant_operations_total': Counter(
                'aios_infrastructure_qdrant_operations_total',
                'Total Qdrant operations',
                ['operation', 'collection', 'status'],
                registry=self.registry
            ),
            'qdrant_response_time': Histogram(
                'aios_infrastructure_qdrant_response_time_seconds',
                'Qdrant operation response time',
                ['operation', 'collection'],
                buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0],
                registry=self.registry
            ),
            'openspg_operations_total': Counter(
                'aios_infrastructure_openspg_operations_total',
                'Total OpenSPG operations',
                ['operation', 'status'],
                registry=self.registry
            ),
            'database_connections': Gauge(
                'aios_infrastructure_database_connections',
                'Active database connections',
                ['database_type'],
                registry=self.registry
            ),
            'storage_operations': Counter(
                'aios_infrastructure_storage_operations_total',
                'Total storage operations',
                ['operation', 'bucket', 'status'],
                registry=self.registry
            )
        }
    
    def _initialize_business_metrics(self):
        """Инициализация бизнес-метрик."""
        self.business_metrics = {
            'user_sessions_total': Counter(
                'aios_business_user_sessions_total',
                'Total user sessions',
                ['user_type', 'session_status'],
                registry=self.registry
            ),
            'knowledge_queries_total': Counter(
                'aios_business_knowledge_queries_total',
                'Total knowledge queries',
                ['user_type', 'query_category', 'success'],
                registry=self.registry
            ),
            'user_satisfaction_score': Histogram(
                'aios_business_user_satisfaction_score',
                'User satisfaction score',
                ['query_type', 'user_segment'],
                buckets=[1.0, 2.0, 3.0, 4.0, 5.0],
                registry=self.registry
            ),
            'knowledge_coverage': Gauge(
                'aios_business_knowledge_coverage_percent',
                'Knowledge base coverage percentage',
                ['domain', 'topic'],
                registry=self.registry
            ),
            'response_quality_score': Histogram(
                'aios_business_response_quality_score',
                'Response quality score',
                ['agent', 'query_type'],
                buckets=[0.1, 0.3, 0.5, 0.7, 0.9, 1.0],
                registry=self.registry
            )
        }
    
    def _initialize_security_metrics(self):
        """Инициализация метрик безопасности."""
        self.security_metrics = {
            'authentication_attempts': Counter(
                'aios_security_authentication_attempts_total',
                'Total authentication attempts',
                ['user_type', 'method', 'result'],
                registry=self.registry
            ),
            'authorization_failures': Counter(
                'aios_security_authorization_failures_total',
                'Total authorization failures',
                ['user_type', 'resource', 'action'],
                registry=self.registry
            ),
            'security_events': Counter(
                'aios_security_events_total',
                'Total security events',
                ['event_type', 'severity', 'status'],
                registry=self.registry
            ),
            'threat_detections': Counter(
                'aios_security_threat_detections_total',
                'Total threat detections',
                ['threat_type', 'confidence_level'],
                registry=self.registry
            ),
            'data_access_events': Counter(
                'aios_security_data_access_events_total',
                'Total data access events',
                ['data_type', 'access_type', 'user_role'],
                registry=self.registry
            )
        }
    
    def record_rag_query(self, agent: str, query_type: str, status: str,
                         duration: float, documents_count: int,
                         relevance_scores: List[float]):
        """Запись метрик RAG запроса."""
        self.rag_metrics['queries_total'].labels(
            agent=agent, query_type=query_type, status=status
        ).inc()
        
        self.rag_metrics['query_duration'].labels(
            agent=agent, query_type=query_type
        ).observe(duration)
        
        self.rag_metrics['retrieved_documents'].labels(
            agent=agent, query_type=query_type
        ).observe(documents_count)
        
        for score in relevance_scores:
            self.rag_metrics['relevance_score'].labels(
                agent=agent, source_type='document'
            ).observe(score)
    
    def record_kag_update(self, agent: str, update_type: str, status: str,
                         entities_count: int, relations_count: int):
        """Запись метрик обновления графа знаний."""
        self.kag_metrics['graph_updates_total'].labels(
            agent=agent, update_type=update_type, status=status
        ).inc()
        
        self.kag_metrics['entities_extracted'].labels(
            agent=agent, document_type=update_type, model='default'
        ).observe(entities_count)
        
        self.kag_metrics['relations_extracted'].labels(
            agent=agent, document_type=update_type, model='default'
        ).observe(relations_count)
    
    def record_cag_analysis(self, agent: str, inference_type: str, status: str,
                           actions_count: int, confidence: float):
        """Запись метрик CAG анализа."""
        self.cag_metrics['causal_inferences_total'].labels(
            agent=agent, inference_type=inference_type, status=status
        ).inc()
        
        self.cag_metrics['actions_recommended'].labels(
            agent=agent, context_type='default', strategy='utility_based'
        ).observe(actions_count)
        
        self.cag_metrics['causal_confidence'].labels(
            agent=agent, relationship_type='causal'
        ).observe(confidence)
    
    def record_llm_request(self, agent: str, provider: str, model: str,
                          status: str, duration: float, input_tokens: int,
                          output_tokens: int, cost: float):
        """Запись метрик LLM запроса."""
        self.llm_metrics['requests_total'].labels(
            agent=agent, provider=provider, model=model, status=status
        ).inc()
        
        self.llm_metrics['request_duration'].labels(
            agent=agent, provider=provider, model=model
        ).observe(duration)
        
        self.llm_metrics['tokens_processed'].labels(
            agent=agent, provider=provider, model=model, direction='input'
        ).observe(input_tokens)
        
        self.llm_metrics['tokens_processed'].labels(
            agent=agent, provider=provider, model=model, direction='output'
        ).observe(output_tokens)
        
        self.llm_metrics['cost_per_request'].labels(
            agent=agent, provider=provider, model=model
        ).observe(cost)
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Получение сводки метрик."""
        return {
            'rag_metrics': self._get_rag_summary(),
            'kag_metrics': self._get_kag_summary(),
            'cag_metrics': self._get_cag_summary(),
            'llm_metrics': self._get_llm_summary(),
            'infrastructure_metrics': self._get_infrastructure_summary(),
            'business_metrics': self._get_business_summary(),
            'security_metrics': self._get_security_summary()
        }
    
    def _get_rag_summary(self) -> Dict[str, Any]:
        """Получение сводки RAG метрик."""
        # Реализация сбора метрик из Prometheus
        return {
            'total_queries': self._get_counter_value(self.rag_metrics['queries_total']),
            'average_duration': self._get_histogram_mean(self.rag_metrics['query_duration']),
            'cache_hit_rate': self._get_gauge_value(self.rag_metrics['cache_hit_rate']),
            'average_relevance': self._get_histogram_mean(self.rag_metrics['relevance_score'])
        }
    
    def _get_kag_summary(self) -> Dict[str, Any]:
        """Получение сводки KAG метрик."""
        return {
            'total_updates': self._get_counter_value(self.kag_metrics['graph_updates_total']),
            'graph_size': self._get_gauge_value(self.kag_metrics['graph_size']),
            'average_entities_per_update': self._get_histogram_mean(self.kag_metrics['entities_extracted']),
            'average_relations_per_update': self._get_histogram_mean(self.kag_metrics['relations_extracted'])
        }
    
    def _get_cag_summary(self) -> Dict[str, Any]:
        """Получение сводки CAG метрик."""
        return {
            'total_inferences': self._get_counter_value(self.cag_metrics['causal_inferences_total']),
            'average_confidence': self._get_histogram_mean(self.cag_metrics['causal_confidence']),
            'average_actions_per_analysis': self._get_histogram_mean(self.cag_metrics['actions_recommended'])
        }
    
    def _get_llm_summary(self) -> Dict[str, Any]:
        """Получение сводки LLM метрик."""
        return {
            'total_requests': self._get_counter_value(self.llm_metrics['requests_total']),
            'average_duration': self._get_histogram_mean(self.llm_metrics['request_duration']),
            'total_cost': self._get_histogram_sum(self.llm_metrics['cost_per_request']),
            'total_tokens': self._get_histogram_sum(self.llm_metrics['tokens_processed'])
        }
    
    def _get_infrastructure_summary(self) -> Dict[str, Any]:
        """Получение сводки инфраструктурных метрик."""
        return {
            'kafka_messages': self._get_counter_value(self.infrastructure_metrics['kafka_messages_total']),
            'qdrant_operations': self._get_counter_value(self.infrastructure_metrics['qdrant_operations_total']),
            'database_connections': self._get_gauge_value(self.infrastructure_metrics['database_connections'])
        }
    
    def _get_business_summary(self) -> Dict[str, Any]:
        """Получение сводки бизнес-метрик."""
        return {
            'user_sessions': self._get_counter_value(self.business_metrics['user_sessions_total']),
            'knowledge_queries': self._get_counter_value(self.business_metrics['knowledge_queries_total']),
            'average_satisfaction': self._get_histogram_mean(self.business_metrics['user_satisfaction_score']),
            'knowledge_coverage': self._get_gauge_value(self.business_metrics['knowledge_coverage'])
        }
    
    def _get_security_summary(self) -> Dict[str, Any]:
        """Получение сводки метрик безопасности."""
        return {
            'authentication_attempts': self._get_counter_value(self.security_metrics['authentication_attempts']),
            'authorization_failures': self._get_counter_value(self.security_metrics['authorization_failures']),
            'security_events': self._get_counter_value(self.security_metrics['security_events']),
            'threat_detections': self._get_counter_value(self.security_metrics['threat_detections'])
        }
    
    def _get_counter_value(self, counter) -> float:
        """Получение значения счетчика."""
        try:
            return sum(metric.samples[0].value for metric in counter.collect())
        except:
            return 0.0
    
    def _get_gauge_value(self, gauge) -> float:
        """Получение значения gauge."""
        try:
            return sum(metric.samples[0].value for metric in gauge.collect())
        except:
            return 0.0
    
    def _get_histogram_mean(self, histogram) -> float:
        """Получение среднего значения гистограммы."""
        try:
            samples = list(histogram.collect())[0].samples
            total_count = sum(s.value for s in samples if s.name.endswith('_count'))
            total_sum = sum(s.value for s in samples if s.name.endswith('_sum'))
            return total_sum / total_count if total_count > 0 else 0.0
        except:
            return 0.0
    
    def _get_histogram_sum(self, histogram) -> float:
        """Получение суммы значений гистограммы."""
        try:
            samples = list(histogram.collect())[0].samples
            return sum(s.value for s in samples if s.name.endswith('_sum'))
        except:
            return 0.0
```

## 🔍 Distributed Tracing

### Jaeger Tracing Configuration

```python
# aios/monitoring/tracing.py
import asyncio
import logging
import time
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime
import json
import uuid
from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.asyncio import AsyncioInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.instrumentation.urllib3 import URLLib3Instrumentor

@dataclass
class SpanContext:
    """Контекст трассировки."""
    trace_id: str
    span_id: str
    parent_span_id: Optional[str] = None
    operation_name: str = ""
    start_time: float = 0.0
    end_time: float = 0.0
    tags: Dict[str, Any] = None
    logs: List[Dict[str, Any]] = None
    status: str = "ok"  # ok, error, timeout

class AIOSTracingManager:
    """
    Менеджер распределенной трассировки для AIOS.
    """
    
    def __init__(self, jaeger_endpoint: str, service_name: str = "aios-platform"):
        self.jaeger_endpoint = jaeger_endpoint
        self.service_name = service_name
        self.logger = logging.getLogger(__name__)
        
        # Инициализация OpenTelemetry
        self._initialize_tracing()
        
        # Активные спаны
        self.active_spans: Dict[str, SpanContext] = {}
        
        # Конфигурация трассировки
        self.tracing_config = {
            'sample_rate': 1.0,  # 100% sampling for development
            'max_span_size': 1000,
            'timeout_seconds': 30,
            'batch_size': 512,
            'max_export_batch_size': 512
        }
        
        self.logger.info("AIOS Tracing Manager initialized")
    
    def _initialize_tracing(self):
        """Инициализация трассировки OpenTelemetry."""
        try:
            # Настройка TracerProvider
            trace.set_tracer_provider(TracerProvider())
            tracer_provider = trace.get_tracer_provider()
            
            # Настройка Jaeger exporter
            jaeger_exporter = JaegerExporter(
                endpoint=self.jaeger_endpoint,
                collector_endpoint=self.jaeger_endpoint,
                agent_host_name="localhost",
                agent_port=6831
            )
            
            # Настройка BatchSpanProcessor
            span_processor = BatchSpanProcessor(
                jaeger_exporter,
                max_export_batch_size=512,
                max_queue_size=2048,
                export_interval_millis=5000
            )
            
            tracer_provider.add_span_processor(span_processor)
            
            # Инструментация библиотек
            AsyncioInstrumentor().instrument()
            RequestsInstrumentor().instrument()
            URLLib3Instrumentor().instrument()
            
            self.tracer = trace.get_tracer(__name__)
            
            self.logger.info("OpenTelemetry tracing initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize tracing: {str(e)}")
            self.tracer = None
    
    def start_span(self, operation_name: str, parent_span: Optional[str] = None,
                  tags: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Начало нового спана."""
        if not self.tracer:
            return None
        
        try:
            # Создание спана
            span = self.tracer.start_span(operation_name)
            
            # Добавление тегов
            if tags:
                for key, value in tags.items():
                    span.set_attribute(key, str(value))
            
            # Создание контекста
            span_context = SpanContext(
                trace_id=format(span.get_trace_id(), '032x'),
                span_id=format(span.get_span_id(), '016x'),
                parent_span_id=parent_span,
                operation_name=operation_name,
                start_time=time.time(),
                tags=tags or {},
                logs=[]
            )
            
            # Сохранение активного спана
            span_id = span_context.span_id
            self.active_spans[span_id] = span_context
            
            return span_id
            
        except Exception as e:
            self.logger.error(f"Failed to start span: {str(e)}")
            return None
    
    def finish_span(self, span_id: str, status: str = "ok",
                   tags: Optional[Dict[str, Any]] = None,
                   logs: Optional[List[Dict[str, Any]]] = None):
        """Завершение спана."""
        if span_id not in self.active_spans:
            self.logger.warning(f"Span {span_id} not found in active spans")
            return
        
        try:
            span_context = self.active_spans[span_id]
            span_context.end_time = time.time()
            span_context.status = status
            
            # Добавление финальных тегов
            if tags:
                span_context.tags.update(tags)
            
            # Добавление логов
            if logs:
                span_context.logs.extend(logs)
            
            # Удаление из активных
            del self.active_spans[span_id]
            
            self.logger.debug(f"Finished span {span_id} with status {status}")
            
        except Exception as e:
            self.logger.error(f"Failed to finish span {span_id}: {str(e)}")
    
    def add_span_tag(self, span_id: str, key: str, value: Any):
        """Добавление тега к спану."""
        if span_id in self.active_spans:
            self.active_spans[span_id].tags[key] = str(value)
    
    def add_span_log(self, span_id: str, level: str, message: str,
                   attributes: Optional[Dict[str, Any]] = None):
        """Добавление лога к спану."""
        if span_id in self.active_spans:
            log_entry = {
                'timestamp': time.time(),
                'level': level,
                'message': message
            }
            if attributes:
                log_entry['attributes'] = attributes
            
            self.active_spans[span_id].logs.append(log_entry)
    
    def trace_rag_query(self, agent: str, query: str, query_type: str) -> Optional[str]:
        """Трассировка RAG запроса."""
        return self.start_span(
            operation_name=f"rag_query_{query_type}",
            tags={
                'agent': agent,
                'query_type': query_type,
                'query_length': len(query),
                'component': 'rag'
            }
        )
    
    def trace_kag_update(self, agent: str, update_type: str, document_id: str) -> Optional[str]:
        """Трассировка обновления KAG."""
        return self.start_span(
            operation_name=f"kag_update_{update_type}",
            tags={
                'agent': agent,
                'update_type': update_type,
                'document_id': document_id,
                'component': 'kag'
            }
        )
    
    def trace_cag_analysis(self, agent: str, analysis_type: str, context_size: int) -> Optional[str]:
        """Трассировка CAG анализа."""
        return self.start_span(
            operation_name=f"cag_analysis_{analysis_type}",
            tags={
                'agent': agent,
                'analysis_type': analysis_type,
                'context_size': context_size,
                'component': 'cag'
            }
        )
    
    def trace_llm_request(self, agent: str, provider: str, model: str,
                        prompt_length: int) -> Optional[str]:
        """Трассировка LLM запроса."""
        return self.start_span(
            operation_name="llm_request",
            tags={
                'agent': agent,
                'provider': provider,
                'model': model,
                'prompt_length': prompt_length,
                'component': 'llm'
            }
        )
    
    def get_active_spans(self) -> List[Dict[str, Any]]:
        """Получение списка активных спанов."""
        return [
            {
                'span_id': span.span_id,
                'trace_id': span.trace_id,
                'operation_name': span.operation_name,
                'start_time': span.start_time,
                'duration': time.time() - span.start_time,
                'tags': span.tags,
                'log_count': len(span.logs)
            }
            for span in self.active_spans.values()
        ]
    
    def get_trace_statistics(self) -> Dict[str, Any]:
        """Получение статистики трассировки."""
        return {
            'active_spans_count': len(self.active_spans),
            'total_spans_created': getattr(self, 'total_spans_created', 0),
            'average_span_duration': getattr(self, 'average_span_duration', 0.0),
            'error_rate': getattr(self, 'error_rate', 0.0),
            'tracing_enabled': self.tracer is not None
        }
```

## 📈 Grafana Dashboards

### Main AIOS Dashboard

```json
{
  "dashboard": {
    "id": null,
    "title": "AIOS Platform Overview",
    "tags": ["aios", "overview"],
    "timezone": "browser",
    "panels": [
      {
        "id": 1,
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(aios_rag_queries_total[5m])",
            "legendFormat": "{{agent}} - {{query_type}}"
          },
          {
            "expr": "rate(aios_kag_graph_updates_total[5m])",
            "legendFormat": "KAG Updates"
          },
          {
            "expr": "rate(aios_cag_causal_inferences_total[5m])",
            "legendFormat": "CAG Inferences"
          }
        ],
        "yAxes": [
          {
            "label": "Requests per second"
          }
        ]
      },
      {
        "id": 2,
        "title": "Response Time Distribution",
        "type": "heatmap",
        "targets": [
          {
            "expr": "rate(aios_rag_query_duration_seconds_bucket[5m])",
            "legendFormat": "{{le}}"
          }
        ]
      },
      {
        "id": 3,
        "title": "System Health",
        "type": "stat",
        "targets": [
          {
            "expr": "up{job=\"aios\"}",
            "legendFormat": "{{instance}}"
          }
        ],
        "fieldConfig": {
          "defaults": {
            "mappings": [
              {
                "options": {
                  "0": {
                    "text": "DOWN",
                    "color": "red"
                  },
                  "1": {
                    "text": "UP",
                    "color": "green"
                  }
                },
                "type": "value"
              }
            ]
          }
        }
      },
      {
        "id": 4,
        "title": "Knowledge Base Metrics",
        "type": "row",
        "panels": [
          {
            "title": "Graph Size",
            "type": "stat",
            "targets": [
              {
                "expr": "aios_kag_graph_size{metric_type=\"nodes\"}",
                "legendFormat": "Nodes"
              },
              {
                "expr": "aios_kag_graph_size{metric_type=\"edges\"}",
                "legendFormat": "Edges"
              }
            ]
          },
          {
            "title": "Cache Hit Rate",
            "type": "gauge",
            "targets": [
              {
                "expr": "aios_rag_cache_hit_rate",
                "legendFormat": "{{cache_level}}"
              }
            ],
            "fieldConfig": {
              "defaults": {
                "unit": "percent",
                "max": 100,
                "min": 0
              }
            }
          }
        ]
      },
      {
        "id": 5,
        "title": "LLM Performance",
        "type": "row",
        "panels": [
          {
            "title": "Request Duration",
            "type": "graph",
            "targets": [
              {
                "expr": "histogram_quantile(0.95, rate(aios_llm_request_duration_seconds_bucket[5m]))",
                "legendFormat": "95th percentile - {{provider}}"
              },
              {
                "expr": "histogram_quantile(0.50, rate(aios_llm_request_duration_seconds_bucket[5m]))",
                "legendFormat": "50th percentile - {{provider}}"
              }
            ]
          },
          {
            "title": "Cost Analysis",
            "type": "graph",
            "targets": [
              {
                "expr": "increase(aios_llm_cost_per_request_dollars[1h])",
                "legendFormat": "{{provider}} - {{model}}"
              }
            ],
            "yAxes": [
              {
                "label": "Cost ($)"
              }
            ]
          }
        ]
      },
      {
        "id": 6,
        "title": "Business Metrics",
        "type": "row",
        "panels": [
          {
            "title": "User Satisfaction",
            "type": "gauge",
            "targets": [
              {
                "expr": "avg(aios_business_user_satisfaction_score)",
                "legendFormat": "Average Score"
              }
            ],
            "fieldConfig": {
              "defaults": {
                "unit": "short",
                "max": 5,
                "min": 1
              }
            }
          },
          {
            "title": "Knowledge Coverage",
            "type": "piechart",
            "targets": [
              {
                "expr": "aios_business_knowledge_coverage_percent",
                "legendFormat": "{{domain}}"
              }
            ]
          }
        ]
      }
    ],
    "time": {
      "from": "now-1h",
      "to": "now"
    },
    "refresh": "30s"
  }
}
```

### RAG Performance Dashboard

```json
{
  "dashboard": {
    "id": null,
    "title": "RAG Performance Analysis",
    "tags": ["aios", "rag", "performance"],
    "panels": [
      {
        "id": 1,
        "title": "Query Processing Pipeline",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(aios_rag_queries_total[5m])",
            "legendFormat": "Total Queries"
          },
          {
            "expr": "rate(aios_rag_queries_total{status=\"success\"}[5m])",
            "legendFormat": "Successful Queries"
          },
          {
            "expr": "rate(aios_rag_queries_total{status=\"error\"}[5m])",
            "legendFormat": "Failed Queries"
          }
        ]
      },
      {
        "id": 2,
        "title": "Query Duration Breakdown",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, aios_rag_query_duration_seconds_bucket[5m])",
            "legendFormat": "95th percentile"
          },
          {
            "expr": "histogram_quantile(0.50, aios_rag_query_duration_seconds_bucket[5m])",
            "legendFormat": "50th percentile"
          },
          {
            "expr": "histogram_quantile(0.95, aios_rag_embedding_generation_duration_seconds_bucket[5m])",
            "legendFormat": "Embedding 95th percentile"
          }
        ]
      },
      {
        "id": 3,
        "title": "Retrieval Quality",
        "type": "heatmap",
        "targets": [
          {
            "expr": "rate(aios_rag_retrieved_documents_count_bucket[5m])",
            "legendFormat": "{{le}}"
          }
        ]
      },
      {
        "id": 4,
        "title": "Relevance Score Distribution",
        "type": "histogram",
        "targets": [
          {
            "expr": "rate(aios_rag_relevance_score_bucket[5m])",
            "legendFormat": "{{le}}"
          }
        ]
      },
      {
        "id": 5,
        "title": "Cache Performance",
        "type": "row",
        "panels": [
          {
            "title": "Hit Rate by Level",
            "type": "graph",
            "targets": [
              {
                "expr": "aios_rag_cache_hit_rate",
                "legendFormat": "{{cache_level}}"
              }
            ]
          },
          {
            "title": "Cache Size",
            "type": "stat",
            "targets": [
              {
                "expr": "aios_rag_cache_size",
                "legendFormat": "Entries"
              }
            ]
          }
        ]
      }
    ]
  }
}
```

## 🚨 Alerting Rules

### Prometheus Alerting Configuration

```yaml
# config/monitoring/alerts.yml
apiVersion: v1
kind: ConfigMap
metadata:
  name: aios-alerts
  namespace: monitoring
data:
  alerts.yml: |
    groups:
    - name: aios.platform.alerts
      rules:
      # RAG Alerts
      - alert: RAGHighErrorRate
        expr: rate(aios_rag_queries_total{status="error"}[5m]) / rate(aios_rag_queries_total[5m]) > 0.1
        for: 2m
        labels:
          severity: warning
          component: rag
        annotations:
          summary: "High RAG error rate detected"
          description: "RAG error rate is {{ $value | humanizePercentage }} for the last 5 minutes"
          runbook_url: "https://docs.aios.com/runbooks/rag-troubleshooting"
      
      - alert: RAGHighLatency
        expr: histogram_quantile(0.95, rate(aios_rag_query_duration_seconds_bucket[5m])) > 5.0
        for: 5m
        labels:
          severity: warning
          component: rag
        annotations:
          summary: "High RAG query latency"
          description: "95th percentile RAG query latency is {{ $value }}s"
      
      - alert: RAGLowCacheHitRate
        expr: aios_rag_cache_hit_rate < 0.7
        for: 10m
        labels:
          severity: info
          component: rag
        annotations:
          summary: "Low RAG cache hit rate"
          description: "RAG cache hit rate is {{ $value | humanizePercentage }}"
      
      # KAG Alerts
      - alert: KAGUpdateFailures
        expr: rate(aios_kag_graph_updates_total{status="error"}[5m]) > 0.05
        for: 3m
        labels:
          severity: warning
          component: kag
        annotations:
          summary: "KAG update failures detected"
          description: "KAG update error rate is {{ $value | humanizePercentage }}"
      
      - alert: KAGGraphSizeAnomaly
        expr: aios_kag_graph_size{metric_type="nodes"} < 100
        for: 15m
        labels:
          severity: info
          component: kag
        annotations:
          summary: "KAG graph size anomaly"
          description: "Knowledge graph has only {{ $value }} nodes"
      
      # CAG Alerts
      - alert: CAGInferenceFailures
        expr: rate(aios_cag_causal_inferences_total{status="error"}[5m]) > 0.05
        for: 3m
        labels:
          severity: warning
          component: cag
        annotations:
          summary: "CAG inference failures"
          description: "CAG inference error rate is {{ $value | humanizePercentage }}"
      
      - alert: CAGLowConfidence
        expr: histogram_quantile(0.50, rate(aios_cag_causal_confidence_bucket[5m])) < 0.5
        for: 10m
        labels:
          severity: info
          component: cag
        annotations:
          summary: "Low CAG confidence scores"
          description: "Median CAG confidence is {{ $value }}"
      
      # LLM Alerts
      - alert: LLMHighLatency
        expr: histogram_quantile(0.95, rate(aios_llm_request_duration_seconds_bucket[5m])) > 30.0
        for: 5m
        labels:
          severity: warning
          component: llm
        annotations:
          summary: "High LLM request latency"
          description: "95th percentile LLM latency is {{ $value }}s"
      
      - alert: LLMRateLimitHits
        expr: rate(aios_llm_rate_limit_hits_total[5m]) > 1.0
        for: 2m
        labels:
          severity: warning
          component: llm
        annotations:
          summary: "LLM rate limit hits"
          description: "Rate limit hit rate is {{ $value }} per second"
      
      - alert: LLMHighCost
        expr: increase(aios_llm_cost_per_request_dollars[1h]) > 100.0
        for: 0m
        labels:
          severity: warning
          component: llm
        annotations:
          summary: "High LLM cost detected"
          description: "Hourly LLM cost is ${{ $value }}"
      
      # Infrastructure Alerts
      - alert: KafkaConsumerLag
        expr: aios_infrastructure_kafka_lag_messages > 1000
        for: 5m
        labels:
          severity: warning
          component: kafka
        annotations:
          summary: "High Kafka consumer lag"
          description: "Consumer lag is {{ $value }} messages"
      
      - alert: QdrantHighLatency
        expr: histogram_quantile(0.95, rate(aios_infrastructure_qdrant_response_time_seconds_bucket[5m])) > 2.0
        for: 5m
        labels:
          severity: warning
          component: qdrant
        annotations:
          summary: "High Qdrant latency"
          description: "95th percentile Qdrant response time is {{ $value }}s"
      
      # Business Alerts
      - alert: LowUserSatisfaction
        expr: avg(aios_business_user_satisfaction_score) < 3.0
        for: 15m
        labels:
          severity: warning
          component: business
        annotations:
          summary: "Low user satisfaction score"
          description: "Average user satisfaction is {{ $value }}/5"
      
      - alert: HighQueryFailureRate
        expr: rate(aios_business_knowledge_queries_total{success="false"}[5m]) / rate(aios_business_knowledge_queries_total[5m]) > 0.15
        for: 5m
        labels:
          severity: warning
          component: business
        annotations:
          summary: "High query failure rate"
          description: "Query failure rate is {{ $value | humanizePercentage }}"
      
      # Security Alerts
      - alert: HighAuthenticationFailures
        expr: rate(aios_security_authentication_attempts_total{result="failure"}[5m]) > 10.0
        for: 2m
        labels:
          severity: warning
          component: security
        annotations:
          summary: "High authentication failure rate"
          description: "Authentication failure rate is {{ $value }} per second"
      
      - alert: SecurityThreatDetected
        expr: increase(aios_security_threat_detections_total[5m]) > 0
        for: 0m
        labels:
          severity: critical
          component: security
        annotations:
          summary: "Security threat detected"
          description: "{{ $value }} threats detected in the last 5 minutes"
```

## 📊 Log Management

### Fluentd Configuration

```yaml
# config/monitoring/fluentd.conf
<source>
  @type tail
  path /var/log/aios/*.log
  pos_file /var/log/fluentd/aios.log.pos
  tag aios.*
  format json
  time_key timestamp
  time_format %Y-%m-%dT%H:%M:%S.%NZ
</source>

# RAG Logs
<filter aios.**>
  @type grep
  <regexp>
    key component
    pattern ^rag$
  </regexp>
  add_tag_prefix rag
</filter>

# KAG Logs
<filter aios.**>
  @type grep
  <regexp>
    key component
    pattern ^kag$
  </regexp>
  add_tag_prefix kag
</filter>

# CAG Logs
<filter aios.**>
  @type grep
  <regexp>
    key component
    pattern ^cag$
  </regexp>
  add_tag_prefix cag
</filter>

# Error Logs
<filter aios.**>
  @type grep
  <regexp>
    key level
    pattern ^ERROR$
  </regexp>
  add_tag_prefix error
</filter>

# Output to Elasticsearch
<match **>
  @type elasticsearch
  host elasticsearch.monitoring.svc.cluster.local
  port 9200
  index_name aios-logs-%Y.%m.%d
  type_name _doc
  include_tag_key true
  tag_key @log_name
  <buffer>
    @type file
    path /var/log/fluentd-buffers/kubernetes.system.buffer
    flush_mode interval
    retry_type exponential_backoff
    flush_thread_count 2
    flush_interval 5s
    retry_forever
    retry_max_interval 30
    chunk_limit_size 2M
    queue_limit_length 8
    overflow_action block
  </buffer>
</match>
```

## 🔧 Deployment Configuration

### Monitoring Stack Deployment

```yaml
# deploy/monitoring/monitoring-stack.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: monitoring
---
# Prometheus
apiVersion: apps/v1
kind: Deployment
metadata:
  name: prometheus
  namespace: monitoring
spec:
  replicas: 2
  selector:
    matchLabels:
      app: prometheus
  template:
    metadata:
      labels:
        app: prometheus
    spec:
      containers:
      - name: prometheus
        image: prom/prometheus:v2.40.0
        ports:
        - containerPort: 9090
        args:
        - '--config.file=/etc/prometheus/prometheus.yml'
        - '--storage.tsdb.path=/prometheus'
        - '--web.console.libraries=/etc/prometheus/console_libraries'
        - '--web.console.templates=/etc/prometheus/consoles'
        - '--storage.tsdb.retention.time=30d'
        - '--web.enable-lifecycle'
        volumeMounts:
        - name: config
          mountPath: /etc/prometheus
        - name: storage
          mountPath: /prometheus
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
      volumes:
      - name: config
        configMap:
          name: prometheus-config
      - name: storage
        persistentVolumeClaim:
          claimName: prometheus-storage
---
# Grafana
apiVersion: apps/v1
kind: Deployment
metadata:
  name: grafana
  namespace: monitoring
spec:
  replicas: 2
  selector:
    matchLabels:
      app: grafana
  template:
    metadata:
      labels:
        app: grafana
    spec:
      containers:
      - name: grafana
        image: grafana/grafana:9.3.0
        ports:
        - containerPort: 3000
        env:
        - name: GF_SECURITY_ADMIN_PASSWORD
          valueFrom:
            secretKeyRef:
              name: grafana-secrets
              key: admin-password
        - name: GF_INSTALL_PLUGINS
          value: "grafana-piechart-panel,grafana-worldmap-panel"
        volumeMounts:
        - name: storage
          mountPath: /var/lib/grafana
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
      volumes:
      - name: storage
        persistentVolumeClaim:
          claimName: grafana-storage
---
# Jaeger
apiVersion: apps/v1
kind: Deployment
metadata:
  name: jaeger
  namespace: monitoring
spec:
  replicas: 1
  selector:
    matchLabels:
      app: jaeger
  template:
    metadata:
      labels:
        app: jaeger
    spec:
      containers:
      - name: jaeger
        image: jaegertracing/all-in-one:1.40
        ports:
        - containerPort: 16686
        - containerPort: 14268
        env:
        - name: COLLECTOR_ZIPKIN_HOST_PORT
          value: "9411"
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
```

Эта комплексная система мониторинга обеспечивает полную observability для AIOS платформы, позволяя отслеживать производительность, выявлять проблемы и оптимизировать работу всех компонентов RAG-KAG-CAG системы.
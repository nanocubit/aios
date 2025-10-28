# RAG-KAG-CAG Integration for AIOS

## Overview

Этот документ описывает интеграцию RAG (Retrieval-Augmented Generation), KAG (Knowledge-Augmented Generation), и CAG (Causal-Augmented Generation) менеджеров в архитектуру AIOS для создания полноценной когнитивной платформы.

## Архитектура Knowledge Core

```mermaid
graph TB
    subgraph "AIOS Knowledge Core"
        R1[RAG Manager]
        K1[KAG Manager] 
        C1[CAG Manager]
        L1[LLM Manager]
        D1[Docling Module]
    end
    
    subgraph "Infrastructure Layer"
        I1[Qdrant Vector DB]
        I2[OpenSPG Knowledge Graph]
        I3[Kafka Event Bus]
        I4[PostgreSQL Metadata]
        I5[S3 Document Storage]
    end
    
    subgraph "AIOS Core"
        A1[Event Bus]
        A2[Agent Manager]
        A3[Pipeline Manager]
    end
    
    R1 --> I1
    R1 --> L1
    K1 --> I2
    K1 --> I4
    C1 --> I3
    D1 --> I5
    
    A1 --> R1
    A1 --> K1
    A1 --> C1
```

## 1. RAG Manager Specification

### Core Responsibilities

1. **Document Retrieval**: Поиск релевантных документов из vector database
2. **Embedding Generation**: Создание эмбеддингов для текста
3. **Context Assembly**: Формирование контекста для LLM
4. **Response Generation**: Генерация ответов с использованием ретривленной информации
5. **Caching**: Кэширование результатов запросов и эмбеддингов

### Key Components

```python
class RagManager:
    """
    RAG Manager для AIOS - обрабатывает retrieval-augmented generation
    """
    
    def __init__(self, event_bus: EventBus, config: RagConfig):
        self.event_bus = event_bus
        self.config = config
        self.vector_client = QdrantClient(config.qdrant_endpoint)
        self.llm_client = LLMClient(config.llm_endpoint)
        self.cache = RedisCache(config.redis_endpoint)
        self.embeddings_cache = LRUCache(maxsize=config.max_cache_size)
    
    async def process_query(self, query: str, filters: Optional[Dict] = None) -> RagResult:
        """
        Основной метод обработки RAG запроса
        
        Args:
            query: Запрос пользователя
            filters: Опциональные фильтры для поиска
            
        Returns:
            RagResult: Результат с ответом и источниками
        """
        # 1. Проверка кэша
        cache_key = self._generate_cache_key(query, filters)
        cached_result = await self.cache.get(cache_key)
        if cached_result:
            return RagResult.from_dict(cached_result)
        
        # 2. Генерация эмбеддинга запроса
        query_embedding = await self._generate_embedding(query)
        
        # 3. Поиск релевантных документов
        retrieved_docs = await self._retrieve_documents(
            query_embedding, 
            self.config.max_retrieved_docs,
            filters
        )
        
        # 4. Формирование контекста
        context = self._assemble_context(retrieved_docs)
        
        # 5. Генерация ответа
        response = await self._generate_response(query, context)
        
        # 6. Сохранение в кэш
        result = RagResult(
            answer=response.answer,
            sources=retrieved_docs,
            confidence=response.confidence,
            processing_time=response.processing_time
        )
        await self.cache.set(cache_key, result.to_dict(), ttl=self.config.cache_ttl)
        
        # 7. Публикация события
        await self.event_bus.publish("rag.query_processed", {
            "query": query,
            "sources_count": len(retrieved_docs),
            "confidence": response.confidence,
            "processing_time": response.processing_time
        })
        
        return result
```

### Configuration Schema

```yaml
rag_manager:
  llm:
    provider: "openai"  # openai, anthropic, local
    model: "gpt-4"
    endpoint: "https://api.openai.com/v1"
    api_key: "${OPENAI_API_KEY}"
    max_tokens: 4000
    temperature: 0.7
  
  vector_db:
    type: "qdrant"  # qdrant, pinecone, weaviate
    endpoint: "http://qdrant:6333"
    collection: "documents"
    api_key: "${QDRANT_API_KEY}"
  
  embedding:
    model: "text-embedding-3-large"
    dimension: 3072
    batch_size: 100
  
  retrieval:
    max_documents: 10
    similarity_threshold: 0.7
    rerank: true
    rerank_model: "cross-encoder/ms-marco-MiniLM-L-6-v2"
  
  cache:
    enabled: true
    ttl_seconds: 3600
    max_size: 10000
    redis_url: "redis://redis:6379"
```

## 2. KAG Manager Specification

### Core Responsibilities

1. **Knowledge Graph Management**: Управление property graph сущностей и отношений
2. **Entity Extraction**: Извлечение сущностей из текста
3. **Relation Extraction**: Извлечение отношений между сущностями
4. **Graph Reasoning**: Логический вывод на основе графа знаний
5. **Knowledge Integration**: Интеграция новых знаний в граф

### Key Components

```python
class KagManager:
    """
    KAG Manager для AIOS - управляет knowledge-augmented generation
    """
    
    def __init__(self, event_bus: EventBus, config: KagConfig):
        self.event_bus = event_bus
        self.config = config
        self.graph_client = OpenSPGClient(config.openspg_endpoint)
        self.entity_extractor = EntityExtractor(config.entity_model)
        self.relation_extractor = RelationExtractor(config.relation_model)
        self.reasoning_engine = GraphReasoningEngine(config.reasoning_config)
    
    async def update_graph(self, text: str, source: str = "unknown") -> GraphUpdateResult:
        """
        Обновление графа знаний на основе текста
        
        Args:
            text: Текст для извлечения знаний
            source: Источник текста
            
        Returns:
            GraphUpdateResult: Результат обновления графа
        """
        # 1. Извлечение сущностей
        entities = await self.entity_extractor.extract(text)
        
        # 2. Извлечение отношений
        relations = await self.relation_extractor.extract(text, entities)
        
        # 3. Обновление графа
        update_result = await self.graph_client.update_graph(
            entities=entities,
            relations=relations,
            source=source
        )
        
        # 4. Валидация консистентности
        consistency_check = await self._validate_consistency(update_result)
        
        # 5. Публикация события
        await self.event_bus.publish("kag.graph_updated", {
            "entities_count": len(entities),
            "relations_count": len(relations),
            "source": source,
            "consistency_score": consistency_check.score
        })
        
        return GraphUpdateResult(
            entities_added=len(entities),
            relations_added=len(relations),
            consistency_score=consistency_check.score,
            update_id=update_result.update_id
        )
    
    async def query_graph(self, query: str, reasoning_depth: int = 3) -> GraphQueryResult:
        """
        Запрос к графу знаний с рассуждениями
        
        Args:
            query: Запрос к графу
            reasoning_depth: Глубина рассуждений
            
        Returns:
            GraphQueryResult: Результат запроса с путями рассуждений
        """
        # 1. Парсинг запроса
        parsed_query = await self._parse_query(query)
        
        # 2. Поиск в графе
        initial_results = await self.graph_client.query(parsed_query)
        
        # 3. Рассуждения на графе
        reasoning_results = await self.reasoning_engine.reason(
            initial_results,
            max_depth=reasoning_depth
        )
        
        # 4. Ранжирование результатов
        ranked_results = await self._rank_results(reasoning_results)
        
        return GraphQueryResult(
            answer=ranked_results.answer,
            reasoning_paths=ranked_results.paths,
            confidence=ranked_results.confidence,
            entities_involved=ranked_results.entities
        )
```

### Configuration Schema

```yaml
kag_manager:
  graph_db:
    type: "openspg"  # openspg, neo4j, janusgraph
    endpoint: "http://openspg:8888"
    api_key: "${OPENSPG_API_KEY}"
    database: "knowledge_graph"
  
  entity_extraction:
    model: "bert-base-ner"
    confidence_threshold: 0.8
    entity_types: ["PERSON", "ORG", "LOC", "MISC", "CONCEPT"]
  
  relation_extraction:
    model: "bert-base-re"
    confidence_threshold: 0.7
    relation_types: ["works_for", "located_in", "part_of", "related_to"]
  
  reasoning:
    engine: "pathfinding"  # pathfinding, embedding_based, neural
    max_depth: 5
    confidence_threshold: 0.6
    enable_temporal_reasoning: true
```

## 3. CAG Manager Specification

### Core Responsibilities

1. **Causal Inference**: Выявление причинно-следственных связей
2. **Causal Graph Management**: Управление графом причинно-следственных связей
3. **Action Recommendation**: Рекомендация действий на основе анализа
4. **Impact Prediction**: Прогнозирование последствий действий
5. **Temporal Analysis**: Временной анализ причинно-следственных цепочек

### Key Components

```python
class CagManager:
    """
    CAG Manager для AIOS - управляет causal-augmented generation
    """
    
    def __init__(self, event_bus: EventBus, config: CagConfig):
        self.event_bus = event_bus
        self.config = config
        self.causal_graph = CausalGraph()
        self.inference_engine = CausalInferenceEngine(config.inference_config)
        self.action_recommender = ActionRecommender(config.action_config)
        self.impact_predictor = ImpactPredictor(config.impact_config)
    
    async def apply_causal_inference(self, events: List[Event]) -> CausalInferenceResult:
        """
        Применение причинно-следственного вывода
        
        Args:
            events: Список событий для анализа
            
        Returns:
            CausalInferenceResult: Результат причинно-следственного анализа
        """
        # 1. Предварительная обработка событий
        processed_events = await self._preprocess_events(events)
        
        # 2. Выявление причинно-следственных связей
        causal_relations = await self.inference_engine.infer_relations(processed_events)
        
        # 3. Обновление графа
        await self.causal_graph.update_relations(causal_relations)
        
        # 4. Валидация связей
        validated_relations = await self._validate_causal_relations(causal_relations)
        
        # 5. Публикация события
        await self.event_bus.publish("cag.inference_applied", {
            "events_processed": len(events),
            "relations_found": len(validated_relations),
            "graph_nodes": self.causal_graph.node_count(),
            "graph_edges": self.causal_graph.edge_count()
        })
        
        return CausalInferenceResult(
            relations=validated_relations,
            confidence_scores=[r.confidence for r in validated_relations],
            temporal_patterns=await self._extract_temporal_patterns(validated_relations)
        )
    
    async def recommend_actions(self, context: Dict[str, Any], 
                           objectives: List[str]) -> ActionRecommendationResult:
        """
        Рекомендация действий на основе контекста и целей
        
        Args:
            context: Текущий контекст
            objectives: Список целей для достижения
            
        Returns:
            ActionRecommendationResult: Рекомендованные действия
        """
        # 1. Анализ текущего состояния
        current_state = await self._analyze_current_state(context)
        
        # 2. Поиск релевантных причинно-следственных цепочек
        relevant_chains = await self.causal_graph.find_relevant_chains(
            current_state, objectives
        )
        
        # 3. Генерация кандидатов действий
        action_candidates = await self._generate_action_candidates(relevant_chains)
        
        # 4. Оценка последствий
        impact_assessments = await self.impact_predictor.assess_impacts(
            action_candidates, current_state
        )
        
        # 5. Ранжирование действий
        ranked_actions = await self.action_recommender.rank_actions(
            action_candidates, impact_assessments, objectives
        )
        
        return ActionRecommendationResult(
            recommended_actions=ranked_actions,
            impact_predictions=impact_assessments,
            reasoning_paths=await self._explain_reasoning(ranked_actions, relevant_chains)
        )
```

### Configuration Schema

```yaml
cag_manager:
  inference:
    algorithm: "pc_algorithm"  # pc_algorithm, granger, neural_causal
    confidence_threshold: 0.8
    temporal_window: 3600  # seconds
    max_lag: 100  # maximum time lag for causality
  
  action_recommendation:
    strategy: "utility_based"  # utility_based, risk_aware, multi_objective
    max_actions: 10
    consider_constraints: true
    time_horizon: 86400  # 24 hours
  
  impact_prediction:
    model: "transformer_based"  # transformer_based, simulation, statistical
    prediction_horizon: 7  # days
    confidence_threshold: 0.7
    consider_secondary_effects: true
```

## 4. Integration with AIOS Fabric

### Agent Integration

```python
class KnowledgeAgent(Agent):
    """
    Специализированный агент для работы с RAG-KAG-CAG
    """
    
    def __init__(self, name: str, bus: EventBus):
        super().__init__(name, bus)
        self.rag_manager = RagManager(bus, self._load_rag_config())
        self.kag_manager = KagManager(bus, self._load_kag_config())
        self.cag_manager = CagManager(bus, self._load_cag_config())
    
    async def on_event(self, event: Event):
        """Обработка событий с использованием RAG-KAG-CAG"""
        
        if event.type == "knowledge_query":
            await self._handle_knowledge_query(event)
        elif event.type == "document_ingestion":
            await self._handle_document_ingestion(event)
        elif event.type == "causal_analysis":
            await self._handle_causal_analysis(event)
    
    async def _handle_knowledge_query(self, event: Event):
        """Обработка запроса к знаниям"""
        query = event.payload.get("query")
        
        # 1. RAG для базового ответа
        rag_result = await self.rag_manager.process_query(query)
        
        # 2. KAG для обогащения знаниями
        kag_result = await self.kag_manager.query_graph(query)
        
        # 3. CAG для причинно-следственного анализа
        cag_result = await self.cag_manager.recommend_actions(
            context={"query": query, "rag_result": rag_result.to_dict()},
            objectives=["provide_comprehensive_answer"]
        )
        
        # 4. Комбинированный ответ
        combined_result = self._combine_results(rag_result, kag_result, cag_result)
        
        # 5. Отправка ответа
        await self.emit("knowledge_response", {
            "query": query,
            "rag_result": rag_result.to_dict(),
            "kag_result": kag_result.to_dict(),
            "cag_result": cag_result.to_dict(),
            "combined_answer": combined_result.answer,
            "confidence": combined_result.confidence
        })
```

### Event Bus Integration

```python
# События для RAG-KAG-CAG системы
RAG_EVENTS = {
    "rag.query_processed": "RAG запрос обработан",
    "rag.document_indexed": "Документ проиндексирован",
    "rag.cache_hit": "Результат найден в кэше",
    "rag.cache_miss": "Результат не найден в кэше"
}

KAG_EVENTS = {
    "kag.graph_updated": "Граф знаний обновлен",
    "kag.entity_extracted": "Сущность извлечена",
    "kag.relation_extracted": "Отношение извлечено",
    "kag.reasoning_performed": "Рассуждение выполнено"
}

CAG_EVENTS = {
    "cag.inference_applied": "Причинно-следственный вывод применен",
    "cag.action_recommended": "Действие рекомендовано",
    "cag.impact_predicted": "Влияние предсказано",
    "cag.temporal_pattern_found": "Временной паттерн найден"
}
```

## 5. Production Deployment

### Kubernetes Configuration

```yaml
# knowledge-core-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: knowledge-core
  namespace: aios-system
spec:
  replicas: 3
  selector:
    matchLabels:
      app: knowledge-core
  template:
    metadata:
      labels:
        app: knowledge-core
    spec:
      containers:
      - name: rag-manager
        image: aios/knowledge-core:latest
        command: ["python", "-m", "aios.knowledge.rag_manager"]
        env:
        - name: RAG_CONFIG_PATH
          value: "/etc/aios/rag-config.yaml"
        - name: QDRANT_ENDPOINT
          value: "http://qdrant:6333"
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: aios-secrets
              key: openai-api-key
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
      
      - name: kag-manager
        image: aios/knowledge-core:latest
        command: ["python", "-m", "aios.knowledge.kag_manager"]
        env:
        - name: KAG_CONFIG_PATH
          value: "/etc/aios/kag-config.yaml"
        - name: OPENSPG_ENDPOINT
          value: "http://openspg:8888"
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
      
      - name: cag-manager
        image: aios/knowledge-core:latest
        command: ["python", "-m", "aios.knowledge.cag_manager"]
        env:
        - name: CAG_CONFIG_PATH
          value: "/etc/aios/cag-config.yaml"
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
```

### Monitoring Configuration

```yaml
# knowledge-core-monitoring.yaml
apiVersion: v1
kind: ServiceMonitor
metadata:
  name: knowledge-core-metrics
  namespace: aios-system
spec:
  selector:
    matchLabels:
      app: knowledge-core
  endpoints:
  - port: metrics
    interval: 30s
    path: /metrics
```

## 6. Performance Optimization

### Caching Strategy

1. **Multi-level Cache**: L1 (in-memory) → L2 (Redis) → L3 (Database)
2. **Embedding Cache**: Кэширование эмбеддингов для повторных запросов
3. **Result Cache**: Кэширование полных результатов RAG запросов
4. **Graph Cache**: Кэширование часто используемых путей в графе

### Scalability Considerations

1. **Horizontal Scaling**: Множественные инстансы менеджеров с load balancing
2. **Sharding**: Разделение данных по shard'ам для vector и graph databases
3. **Async Processing**: Асинхронная обработка всех операций
4. **Batch Operations**: Пакетная обработка индексации и обновлений

### Reliability Features

1. **Circuit Breaker**: Защита от каскадных сбоев
2. **Retry Logic**: Повторные попытки с экспоненциальным backoff
3. **Health Checks**: Регулярные проверки здоровья компонентов
4. **Graceful Degradation**: Плавное снижение функциональности при деградации

## 7. Security Considerations

### Data Protection

1. **Encryption**: Шифрование данных в rest и in transit
2. **Access Control**: RBAC для доступа к различным операциям
3. **Audit Logging**: Логирование всех операций с данными
4. **Data Masking**: Маскирование чувствительных данных в логах

### API Security

1. **Authentication**: JWT токены для API доступа
2. **Rate Limiting**: Ограничение частоты запросов
3. **Input Validation**: Валидация всех входных данных
4. **CORS**: Настройка CORS для web интерфейсов

## 8. Testing Strategy

### Unit Tests

```python
class TestRagManager(unittest.TestCase):
    """Unit тесты для RAG Manager"""
    
    def setUp(self):
        self.event_bus = MockEventBus()
        self.config = RagConfig()
        self.rag_manager = RagManager(self.event_bus, self.config)
    
    async def test_query_processing(self):
        """Тест обработки запроса"""
        query = "What is machine learning?"
        result = await self.rag_manager.process_query(query)
        
        self.assertIsNotNone(result.answer)
        self.assertGreater(len(result.sources), 0)
        self.assertGreater(result.confidence, 0.0)
    
    async def test_document_indexing(self):
        """Тест индексации документа"""
        doc_id = "test_doc_1"
        content = "Machine learning is a subset of AI."
        
        result = await self.rag_manager.index_document(doc_id, content)
        self.assertTrue(result.is_success())
```

### Integration Tests

```python
class TestKnowledgeIntegration(unittest.TestCase):
    """Интеграционные тесты для Knowledge Core"""
    
    async def test_rag_kag_integration(self):
        """Тест интеграции RAG и KAG"""
        # Индексация документа
        await self.rag_manager.index_document("doc1", test_content)
        
        # Обновление графа знаний
        await self.kag_manager.update_graph(test_content, "doc1")
        
        # Запрос с использованием обоих менеджеров
        rag_result = await self.rag_manager.process_query("What is AI?")
        kag_result = await self.kag_manager.query_graph("What is AI?")
        
        # Проверка консистентности результатов
        self._validate_result_consistency(rag_result, kag_result)
```

## 9. Next Steps

1. **Implementation**: Создание Python реализаций менеджеров
2. **Integration**: Интеграция с существующим A2A Fabric
3. **Testing**: Написание comprehensive test suite
4. **Documentation**: Создание API документации
5. **Deployment**: Настройка production развертывания
6. **Monitoring**: Настройка мониторинга и алертов
7. **Optimization**: Производительная оптимизация
8. **Security**: Аудит безопасности и hardening

Эта интеграция создаст мощную когнитивную платформу, объединяющую возможности RAG, KAG, и CAG для комплексной обработки знаний и принятия решений.

# Специализированные AIOS Агенты для RAG-KAG-CAG Workflow

## Overview

Этот документ описывает специализированных AIOS агентов, которые используют RAG-KAG-CAG менеджеры для выполнения сложных когнитивных задач. Каждый агент оптимизирован для конкретного типа workload и обеспечивает end-to-end обработку запросов.

## 🤖 Архитектура Специализированных Агентов

```mermaid
graph TB
    subgraph "Knowledge Agents"
        KA[Knowledge Agent]
        RA[Research Agent]
        AA[Analysis Agent]
        OA[Orchestration Agent]
    end
    
    subgraph "Domain Agents"
        DA[Document Agent]
        QA[Q&A Agent]
        SA[Security Agent]
        MA[Monitoring Agent]
    end
    
    subgraph "Workflow Agents"
        WA[Workflow Agent]
        PA[Pipeline Agent]
        CA[Coordination Agent]
    end
    
    subgraph "AIOS Core"
        RAG[RAG Manager]
        KAG[KAG Manager]
        CAG[CAG Manager]
        LLM[LLM Manager]
        EB[Event Bus]
    end
    
    KA --> RAG
    KA --> KAG
    KA --> CAG
    RA --> RAG
    RA --> KAG
    AA --> RAG
    AA --> CAG
    OA --> RAG
    OA --> KAG
    OA --> CAG
    
    DA --> RAG
    QA --> RAG
    QA --> KAG
    SA --> CAG
    MA --> EB
    
    RAG --> LLM
    KAG --> LLM
    CAG --> LLM
```

## 🧠 Knowledge Agent

### Основные обязанности

1. **Комплексная обработка запросов** - объединение RAG, KAG, CAG для полных ответов
2. **Управление знаниями** - индексация, обновление, валидация
3. **Контекстуальный поиск** - поиск с учетом контекста и истории
4. **Многомодальная интеграция** - работа с текстом, изображениями, аудио

### Реализация

```python
# aios/agents/knowledge_agent.py
import asyncio
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import json
import uuid

from ..a2afabric.core.agentbase import Agent, AgentMetadata, AgentConfig
from ..knowledge.rag_manager import RagManager
from ..knowledge.kag_manager import KagManager
from ..knowledge.cag_manager import CagManager
from ..knowledge.llm_manager import LLMManager

@dataclass
class KnowledgeQuery:
    """Структура запроса к знаниям."""
    query: str
    query_type: str = "knowledge_query"  # knowledge_query, document_search, fact_check
    context: Dict[str, Any] = None
    filters: Dict[str, Any] = None
    objectives: List[str] = None
    max_results: int = 10
    include_sources: bool = True
    include_reasoning: bool = True
    language: str = "en"

@dataclass
class KnowledgeResponse:
    """Структура ответа системы знаний."""
    query: str
    answer: str
    confidence: float
    sources: List[Dict[str, Any]]
    reasoning_paths: List[Dict[str, Any]]
    recommended_actions: List[Dict[str, Any]]
    related_queries: List[str]
    processing_time: float
    query_id: str
    timestamp: str

class KnowledgeAgent(Agent):
    """
    Специализированный агент для работы с знаниями.
    
    Обеспечивает:
    - Комплексную обработку запросов с RAG-KAG-CAG
    - Управление жизненным циклом знаний
    - Адаптивное обучение и оптимизацию
    - Многомодальную обработку
    """
    
    def __init__(self, name: str, bus, rag_manager: RagManager, 
                 kag_manager: KagManager, cag_manager: CagManager,
                 llm_manager: LLMManager):
        super().__init__(
            name=name,
            bus=bus,
            metadata=AgentMetadata(
                name=name,
                version="2.0.0",
                description="Advanced knowledge processing agent with RAG-KAG-CAG integration",
                capabilities=[
                    "knowledge_query",
                    "document_indexing",
                    "contextual_search",
                    "multimodal_processing",
                    "reasoning",
                    "action_recommendation"
                ],
                dependencies=["rag_manager", "kag_manager", "cag_manager", "llm_manager"],
                tags={"type": "knowledge", "tier": "advanced"}
            ),
            config=AgentConfig(
                max_concurrent_tasks=10,
                timeout_seconds=60,
                retry_attempts=3,
                enable_metrics=True,
                enable_tracing=True
            )
        )
        
        self.rag_manager = rag_manager
        self.kag_manager = kag_manager
        self.cag_manager = cag_manager
        self.llm_manager = llm_manager
        
        # Кэш запросов и ответов
        self.query_cache: Dict[str, KnowledgeResponse] = {}
        self.context_memory: Dict[str, Any] = {}
        
        # Метрики производительности
        self.performance_metrics = {
            'queries_processed': 0,
            'average_response_time': 0.0,
            'cache_hit_rate': 0.0,
            'confidence_distribution': {},
            'source_usage_stats': {}
        }
        
        self.logger = logging.getLogger(f"{__name__}.{name}")
    
    async def on_initialize(self):
        """Инициализация агента знаний."""
        # Загрузка предобученных моделей
        await self._load_pretrained_models()
        
        # Инициализация контекстной памяти
        await self._initialize_context_memory()
        
        # Настройка подписок на события
        await self._setup_event_subscriptions()
        
        self.logger.info(f"KnowledgeAgent {self.name} initialized")
    
    async def on_event(self, event):
        """Обработка событий."""
        try:
            event_type = event.payload.get('type')
            
            if event_type == 'knowledge_query':
                await self._handle_knowledge_query(event)
            elif event_type == 'document_ingestion':
                await self._handle_document_ingestion(event)
            elif event_type == 'knowledge_update':
                await self._handle_knowledge_update(event)
            elif event_type == 'context_update':
                await self._handle_context_update(event)
            else:
                self.logger.warning(f"Unknown event type: {event_type}")
                
        except Exception as e:
            self.logger.error(f"Error processing event {event.event_id}: {str(e)}")
            await self.emit("error", {
                'error': str(e),
                'event_id': event.event_id,
                'timestamp': datetime.now().isoformat()
            })
    
    async def _handle_knowledge_query(self, event):
        """Обработка запроса к знаниям."""
        query_data = KnowledgeQuery(**event.payload.get('query', {}))
        
        self.logger.info(f"Processing knowledge query: {query_data.query}")
        
        # Проверка кэша
        cache_key = self._generate_cache_key(query_data)
        if cache_key in self.query_cache:
            cached_response = self.query_cache[cache_key]
            await self._send_response(event.sender_id, cached_response)
            self.performance_metrics['cache_hit_rate'] += 1
            return
        
        start_time = datetime.now()
        
        try:
            # Этап 1: RAG обработка
            rag_result = await self._process_rag_query(query_data)
            
            # Этап 2: KAG обогащение
            kag_result = await self._process_kag_query(query_data, rag_result)
            
            # Этап 3: CAG анализ и рекомендации
            cag_result = await self._process_cag_analysis(query_data, rag_result, kag_result)
            
            # Этап 4: Комбинированный ответ
            combined_response = await self._combine_results(query_data, rag_result, kag_result, cag_result)
            
            # Этап 5: Оптимизация и обучение
            await self._optimize_from_query(query_data, combined_response)
            
            # Кэширование результата
            self.query_cache[cache_key] = combined_response
            
            # Обновление метрик
            processing_time = (datetime.now() - start_time).total_seconds()
            self._update_performance_metrics(combined_response, processing_time)
            
            # Отправка ответа
            await self._send_response(event.sender_id, combined_response)
            
            # Публикация события обработки
            await self.emit("knowledge_query_processed", {
                'query_id': combined_response.query_id,
                'query': query_data.query,
                'response_time': processing_time,
                'confidence': combined_response.confidence,
                'sources_used': len(combined_response.sources),
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            self.logger.error(f"Error processing knowledge query: {str(e)}")
            await self._send_error_response(event.sender_id, query_data.query, str(e))
    
    async def _process_rag_query(self, query_data: KnowledgeQuery) -> Dict[str, Any]:
        """Обработка запроса через RAG."""
        try:
            rag_result = await self.rag_manager.process_query(
                query=query_data.query,
                filters=query_data.filters
            )
            
            return {
                'success': True,
                'answer': rag_result.answer,
                'sources': rag_result.retrieved_chunks,
                'confidence': rag_result.confidence_score,
                'processing_time': rag_result.processing_time.total_seconds()
            }
        except Exception as e:
            self.logger.error(f"RAG processing failed: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'answer': None,
                'sources': [],
                'confidence': 0.0
            }
    
    async def _process_kag_query(self, query_data: KnowledgeQuery, 
                              rag_result: Dict[str, Any]) -> Dict[str, Any]:
        """Обработка запроса через KAG."""
        try:
            # Использование RAG результата для улучшения KAG запроса
            enhanced_query = self._enhance_query_with_rag(query_data.query, rag_result)
            
            kag_result = await self.kag_manager.query_graph(enhanced_query)
            
            return {
                'success': True,
                'entities': kag_result.entities,
                'relations': kag_result.relations,
                'reasoning_paths': kag_result.reasoning_paths,
                'confidence': kag_result.confidence,
                'processing_time': kag_result.processing_time
            }
        except Exception as e:
            self.logger.error(f"KAG processing failed: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'entities': [],
                'relations': [],
                'reasoning_paths': [],
                'confidence': 0.0
            }
    
    async def _process_cag_analysis(self, query_data: KnowledgeQuery,
                                 rag_result: Dict[str, Any], 
                                 kag_result: Dict[str, Any]) -> Dict[str, Any]:
        """Обработка через CAG для анализа и рекомендаций."""
        try:
            # Формирование контекста для CAG
            cag_context = {
                'query': query_data.query,
                'rag_answer': rag_result.get('answer'),
                'kag_entities': kag_result.get('entities', []),
                'user_context': query_data.context,
                'objectives': query_data.objectives or ['provide_comprehensive_answer']
            }
            
            cag_result = await self.cag_manager.recommend_actions(
                context=cag_context,
                objectives=query_data.objectives
            )
            
            return {
                'success': True,
                'causal_relations': cag_result.causal_relations,
                'recommended_actions': cag_result.recommended_actions,
                'impact_predictions': cag_result.impact_predictions,
                'confidence': cag_result.confidence,
                'reasoning_explanation': cag_result.reasoning_explanation
            }
        except Exception as e:
            self.logger.error(f"CAG processing failed: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'causal_relations': [],
                'recommended_actions': [],
                'impact_predictions': [],
                'confidence': 0.0
            }
    
    async def _combine_results(self, query_data: KnowledgeResponse,
                            rag_result: Dict[str, Any],
                            kag_result: Dict[str, Any],
                            cag_result: Dict[str, Any]) -> KnowledgeResponse:
        """Комбинирование результатов от всех менеджеров."""
        
        # Формирование основного ответа
        primary_answer = rag_result.get('answer', '')
        
        # Обогащение сущностями и отношениями из KAG
        entities = kag_result.get('entities', [])
        relations = kag_result.get('relations', [])
        
        # Добавление рекомендаций из CAG
        recommended_actions = cag_result.get('recommended_actions', [])
        
        # Комбинированная уверенность
        rag_confidence = rag_result.get('confidence', 0.0)
        kag_confidence = kag_result.get('confidence', 0.0)
        cag_confidence = cag_result.get('confidence', 0.0)
        
        combined_confidence = (
            rag_confidence * 0.5 +
            kag_confidence * 0.3 +
            cag_confidence * 0.2
        )
        
        # Формирование финального ответа
        if query_data.include_reasoning:
            enhanced_answer = await self._generate_enhanced_answer(
                primary_answer, entities, relations, recommended_actions
            )
        else:
            enhanced_answer = primary_answer
        
        # Формирование источников
        sources = []
        if query_data.include_sources:
            rag_sources = rag_result.get('sources', [])
            for source in rag_sources:
                sources.append({
                    'type': 'document',
                    'content': source.content,
                    'source': source.source,
                    'relevance_score': source.relevance_score
                })
        
        # Генерация связанных запросов
        related_queries = await self._generate_related_queries(
            query_data.query, entities, relations
        )
        
        return KnowledgeResponse(
            query=query_data.query,
            answer=enhanced_answer,
            confidence=combined_confidence,
            sources=sources,
            reasoning_paths=kag_result.get('reasoning_paths', []),
            recommended_actions=recommended_actions,
            related_queries=related_queries,
            processing_time=0.0,  # Будет обновлено извне
            query_id=str(uuid.uuid4()),
            timestamp=datetime.now().isoformat()
        )
    
    async def _generate_enhanced_answer(self, base_answer: str,
                                      entities: List[Dict],
                                      relations: List[Dict],
                                      actions: List[Dict]) -> str:
        """Генерация обогащенного ответа."""
        try:
            # Формирование промпта для LLM
            enhancement_prompt = f"""
            Enhance the following base answer with additional context:
            
            Base Answer: {base_answer}
            
            Key Entities: {json.dumps(entities, indent=2)}
            
            Important Relations: {json.dumps(relations, indent=2)}
            
            Recommended Actions: {json.dumps(actions, indent=2)}
            
            Provide a comprehensive, well-structured response that:
            1. Incorporates the base answer
            2. Explains key entities and their relationships
            3. Suggests relevant actions when appropriate
            4. Maintains factual accuracy
            5. Is clear and well-organized
            """
            
            llm_response = await self.llm_manager.generate_response(
                prompt=enhancement_prompt,
                max_tokens=2000,
                temperature=0.3
            )
            
            return llm_response.get('text', base_answer)
            
        except Exception as e:
            self.logger.error(f"Error generating enhanced answer: {str(e)}")
            return base_answer
    
    async def _generate_related_queries(self, query: str,
                                   entities: List[Dict],
                                   relations: List[Dict]) -> List[str]:
        """Генерация связанных запросов."""
        try:
            related_queries_prompt = f"""
            Generate 5 related queries for the following:
            
            Original Query: {query}
            
            Key Entities: {json.dumps([e.get('name', e.get('text', '')) for e in entities], indent=2)}
            
            Relations: {json.dumps(relations, indent=2)}
            
            Generate queries that:
            1. Are semantically related to the original
            2. Explore different aspects of the topic
            3. Might be useful for follow-up research
            4. Are diverse and comprehensive
            5. Are formulated as natural questions
            """
            
            llm_response = await self.llm_manager.generate_response(
                prompt=related_queries_prompt,
                max_tokens=500,
                temperature=0.7
            )
            
            # Парсинг ответа для извлечения запросов
            response_text = llm_response.get('text', '')
            queries = self._parse_queries_from_response(response_text)
            
            return queries[:5]  # Ограничение до 5 запросов
            
        except Exception as e:
            self.logger.error(f"Error generating related queries: {str(e)}")
            return []
    
    def _parse_queries_from_response(self, response: str) -> List[str]:
        """Парсинг запросов из ответа LLM."""
        import re
        
        # Поиск запросов в различных форматах
        patterns = [
            r'\d+\.\s*(.*?)(?=\n\d+\.|\n*$)',  # Нумерованный список
            r'"([^"]+)"',  # В кавычках
            r'•\s*(.*?)(?=•|\n*$)',  # Маркированный список
        ]
        
        queries = []
        for pattern in patterns:
            matches = re.findall(pattern, response, re.MULTILINE | re.DOTALL)
            queries.extend([match.strip() for match in matches if match.strip()])
        
        # Фильтрация и очистка
        cleaned_queries = []
        for query in queries:
            if len(query) > 10 and len(query) < 200:  # Разумная длина
                cleaned_queries.append(query)
        
        return cleaned_queries
    
    async def _handle_document_ingestion(self, event):
        """Обработка индексации документов."""
        try:
            document_data = event.payload.get('document', {})
            
            self.logger.info(f"Processing document ingestion: {document_data.get('id')}")
            
            # Индексация через RAG
            if self.rag_manager:
                await self.rag_manager.index_document(
                    document_id=document_data.get('id'),
                    content=document_data.get('content'),
                    metadata=document_data.get('metadata', {})
                )
            
            # Обновление графа знаний через KAG
            if self.kag_manager:
                await self.kag_manager.update_graph(
                    text=document_data.get('content'),
                    source=document_data.get('id')
                )
            
            # Анализ причинно-следственных связей через CAG
            if self.cag_manager:
                await self.cag_manager.apply_causal_inference({
                    'events': [{
                        'type': 'document_ingestion',
                        'document_id': document_data.get('id'),
                        'timestamp': datetime.now().isoformat()
                    }]
                })
            
            # Оповещение о завершении
            await self.emit("document_ingested", {
                'document_id': document_data.get('id'),
                'status': 'completed',
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            self.logger.error(f"Error in document ingestion: {str(e)}")
            await self.emit("document_ingestion_error", {
                'document_id': event.payload.get('document', {}).get('id'),
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
    
    async def _optimize_from_query(self, query_data: KnowledgeQuery, 
                                response: KnowledgeResponse):
        """Оптимизация на основе обработанного запроса."""
        try:
            # Обновление контекстной памяти
            if query_data.context:
                self.context_memory.update(query_data.context)
            
            # Адаптация весов confidence
            self._adapt_confidence_weights(response)
            
            # Оптимизация кэша
            await self._optimize_cache()
            
            # Обучение на обратной связи (если доступна)
            if hasattr(query_data, 'feedback') and query_data.feedback:
                await self._learn_from_feedback(query_data, response)
                
        except Exception as e:
            self.logger.error(f"Error in optimization: {str(e)}")
    
    def _generate_cache_key(self, query_data: KnowledgeQuery) -> str:
        """Генерация ключа для кэша."""
        import hashlib
        
        key_data = {
            'query': query_data.query,
            'filters': query_data.filters,
            'objectives': query_data.objectives,
            'max_results': query_data.max_results
        }
        
        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _update_performance_metrics(self, response: KnowledgeResponse, 
                                processing_time: float):
        """Обновление метрик производительности."""
        self.performance_metrics['queries_processed'] += 1
        
        # Обновление среднего времени ответа
        current_avg = self.performance_metrics['average_response_time']
        n = self.performance_metrics['queries_processed']
        new_avg = (current_avg * (n - 1) + processing_time) / n
        self.performance_metrics['average_response_time'] = new_avg
        
        # Обновление распределения confidence
        confidence_bucket = f"{int(response.confidence * 10) * 10}%"
        if confidence_bucket not in self.performance_metrics['confidence_distribution']:
            self.performance_metrics['confidence_distribution'][confidence_bucket] = 0
        self.performance_metrics['confidence_distribution'][confidence_bucket] += 1
        
        # Обновление статистики источников
        for source in response.sources:
            source_type = source.get('type', 'unknown')
            if source_type not in self.performance_metrics['source_usage_stats']:
                self.performance_metrics['source_usage_stats'][source_type] = 0
            self.performance_metrics['source_usage_stats'][source_type] += 1
    
    async def _send_response(self, recipient: str, response: KnowledgeResponse):
        """Отправка ответа."""
        await self.send_message(recipient, {
            'type': 'knowledge_response',
            'response': response.__dict__,
            'timestamp': datetime.now().isoformat()
        })
    
    async def _send_error_response(self, recipient: str, query: str, error: str):
        """Отправка ответа об ошибке."""
        await self.send_message(recipient, {
            'type': 'knowledge_error',
            'query': query,
            'error': error,
            'timestamp': datetime.now().isoformat()
        })
    
    def get_status(self) -> Dict[str, Any]:
        """Получение статуса агента."""
        base_status = super().get_status()
        
        # Добавление специфичных метрик
        base_status['knowledge_metrics'] = self.performance_metrics
        base_status['cache_size'] = len(self.query_cache)
        base_status['context_memory_size'] = len(self.context_memory)
        
        return base_status
```

## 🔬 Research Agent

### Основные обязанности

1. **Глубокое исследование** - многоуровневый анализ тем
2. **Синтез информации** - объединение данных из множественных источников
3. **Генерация инсайтов** - выявление паттернов и трендов
4. **Академическая строгость** - проверка фактов и цитирование источников

### Реализация

```python
# aios/agents/research_agent.py
import asyncio
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import json
import uuid

from .knowledge_agent import KnowledgeAgent, KnowledgeQuery, KnowledgeResponse

@dataclass
class ResearchRequest:
    """Структура исследовательского запроса."""
    topic: str
    research_depth: int = 3
    scope: str = "comprehensive"  # comprehensive, focused, exploratory
    time_period: Optional[str] = None
    geographic_scope: Optional[str] = None
    quality_threshold: float = 0.8
    include_academic_sources: bool = True
    include_industry_sources: bool = True
    max_sources: int = 50
    synthesis_approach: str = "analytical"  # analytical, comparative, chronological

@dataclass
class ResearchResult:
    """Структура результата исследования."""
    topic: str
    executive_summary: str
    key_findings: List[Dict[str, Any]]
    detailed_analysis: str
    sources: List[Dict[str, Any]]
    insights: List[str]
    recommendations: List[str]
    methodology: str
    limitations: List[str]
    confidence_score: float
    research_id: str
    timestamp: str
    processing_time: float

class ResearchAgent(KnowledgeAgent):
    """
    Специализированный исследовательский агент.
    
    Обеспечивает:
    - Глубокое многоуровневое исследование
    - Академическую строгость и проверку фактов
    - Синтез информации из множественных источников
    - Генерацию инсайтов и рекомендаций
    """
    
    def __init__(self, name: str, bus, rag_manager, kag_manager, cag_manager, llm_manager):
        super().__init__(name, bus, rag_manager, kag_manager, cag_manager, llm_manager)
        
        # Исследовательские метрики
        self.research_metrics = {
            'research_projects_completed': 0,
            'average_research_time': 0.0,
            'sources_analyzed': 0,
            'insight_generation_rate': 0.0,
            'fact_verification_accuracy': 0.0
        }
        
        # База знаний исследовательских методологий
        self.research_methodologies = {
            'literature_review': {
                'description': 'Systematic review of academic and industry literature',
                'sources': ['academic_papers', 'industry_reports', 'patents'],
                'quality_criteria': ['peer_reviewed', 'citation_count', 'recency']
            },
            'comparative_analysis': {
                'description': 'Comparison of different approaches or solutions',
                'sources': ['case_studies', 'benchmarks', 'expert_opinions'],
                'quality_criteria': ['methodology_rigor', 'sample_size', 'objectivity']
            },
            'trend_analysis': {
                'description': 'Analysis of temporal trends and patterns',
                'sources': ['time_series_data', 'surveys', 'market_reports'],
                'quality_criteria': ['data_quality', 'statistical_significance', 'trend_consistency']
            }
        }
    
    async def on_event(self, event):
        """Обработка событий исследовательского агента."""
        try:
            event_type = event.payload.get('type')
            
            if event_type == 'research_request':
                await self._handle_research_request(event)
            elif event_type == 'literature_review':
                await self._handle_literature_review(event)
            elif event_type == 'comparative_study':
                await self._handle_comparative_study(event)
            elif event_type == 'trend_analysis':
                await self._handle_trend_analysis(event)
            else:
                # Делегирование базовому KnowledgeAgent
                await super().on_event(event)
                
        except Exception as e:
            self.logger.error(f"Error processing research event {event.event_id}: {str(e)}")
    
    async def _handle_research_request(self, event):
        """Обработка исследовательского запроса."""
        research_data = ResearchRequest(**event.payload.get('research', {}))
        
        self.logger.info(f"Starting research on: {research_data.topic}")
        
        start_time = datetime.now()
        
        try:
            # Этап 1: Планирование исследования
            research_plan = await self._plan_research(research_data)
            
            # Этап 2: Сбор информации
            collected_data = await self._collect_research_data(research_plan)
            
            # Этап 3: Анализ и синтез
            analysis_results = await self._analyze_and_synthesize(collected_data, research_data)
            
            # Этап 4: Генерация инсайтов
            insights = await self._generate_insights(analysis_results, research_data)
            
            # Этап 5: Формирование отчета
            research_result = await self._generate_research_report(
                research_data, research_plan, collected_data, analysis_results, insights
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            research_result.processing_time = processing_time
            
            # Обновление метрик
            self._update_research_metrics(research_result, processing_time)
            
            # Отправка результата
            await self._send_research_result(event.sender_id, research_result)
            
            # Публикация события
            await self.emit("research_completed", {
                'research_id': research_result.research_id,
                'topic': research_data.topic,
                'processing_time': processing_time,
                'sources_analyzed': len(research_result.sources),
                'confidence_score': research_result.confidence_score,
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            self.logger.error(f"Error in research: {str(e)}")
            await self._send_research_error(event.sender_id, research_data.topic, str(e))
    
    async def _plan_research(self, research_data: ResearchRequest) -> Dict[str, Any]:
        """Планирование исследовательского процесса."""
        try:
            planning_prompt = f"""
            Create a comprehensive research plan for the following topic:
            
            Topic: {research_data.topic}
            Research Depth: {research_data.research_depth}
            Scope: {research_data.scope}
            Time Period: {research_data.time_period}
            Geographic Scope: {research_data.geographic_scope}
            
            Create a structured plan that includes:
            1. Research questions to investigate
            2. Information sources to explore
            3. Methodology for each phase
            4. Quality criteria for source evaluation
            5. Timeline and milestones
            6. Risk factors and limitations
            
            Provide the plan in JSON format.
            """
            
            llm_response = await self.llm_manager.generate_response(
                prompt=planning_prompt,
                max_tokens=1500,
                temperature=0.3
            )
            
            # Парсинг плана
            research_plan = json.loads(llm_response.get('text', '{}'))
            
            # Валидация и дополнение плана
            validated_plan = await self._validate_research_plan(research_plan, research_data)
            
            return validated_plan
            
        except Exception as e:
            self.logger.error(f"Error planning research: {str(e)}")
            return self._get_default_research_plan(research_data)
    
    async def _collect_research_data(self, research_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Сбор исследовательских данных."""
        collected_data = {
            'academic_sources': [],
            'industry_sources': [],
            'empirical_data': [],
            'expert_opinions': [],
            'historical_data': []
        }
        
        # Параллельный сбор из различных источников
        collection_tasks = []
        
        # Сбор академических источников
        if research_plan.get('include_academic', True):
            academic_task = asyncio.create_task(
                self._collect_academic_sources(research_plan)
            )
            collection_tasks.append(('academic', academic_task))
        
        # Сбор индустриальных источников
        if research_plan.get('include_industry', True):
            industry_task = asyncio.create_task(
                self._collect_industry_sources(research_plan)
            )
            collection_tasks.append(('industry', industry_task))
        
        # Сбор эмпирических данных
        empirical_task = asyncio.create_task(
            self._collect_empirical_data(research_plan)
        )
        collection_tasks.append(('empirical', empirical_task))
        
        # Ожидание завершения всех задач
        for source_type, task in collection_tasks:
            try:
                result = await task
                collected_data[f'{source_type}_sources'] = result
            except Exception as e:
                self.logger.error(f"Error collecting {source_type} sources: {str(e)}")
        
        return collected_data
    
    async def _collect_academic_sources(self, research_plan: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Сбор академических источников."""
        try:
            # Формирование запросов для академического поиска
            search_queries = research_plan.get('research_questions', [])
            
            academic_sources = []
            for query in search_queries:
                # Поиск через RAG с фильтрацией академических источников
                rag_result = await self.rag_manager.process_query(
                    query=query,
                    filters={'source_type': 'academic', 'peer_reviewed': True}
                )
                
                if rag_result.retrieved_chunks:
                    for chunk in rag_result.retrieved_chunks:
                        if chunk.relevance_score > 0.7:
                            academic_sources.append({
                                'title': chunk.metadata.get('title', ''),
                                'authors': chunk.metadata.get('authors', []),
                                'publication': chunk.metadata.get('publication', ''),
                                'year': chunk.metadata.get('year', ''),
                                'abstract': chunk.content[:500],
                                'relevance_score': chunk.relevance_score,
                                'citation_count': chunk.metadata.get('citation_count', 0),
                                'doi': chunk.metadata.get('doi', '')
                            })
            
            # Сортировка по релевантности и цитируемости
            academic_sources.sort(key=lambda x: (x['relevance_score'], x['citation_count']), reverse=True)
            
            return academic_sources[:20]  # Ограничение до 20 источников
            
        except Exception as e:
            self.logger.error(f"Error collecting academic sources: {str(e)}")
            return []
    
    async def _collect_industry_sources(self, research_plan: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Сбор индустриальных источников."""
        try:
            # Поиск индустриальных отчетов и исследований
            industry_queries = [
                f"industry report {research_plan.get('topic')}",
                f"market analysis {research_plan.get('topic')}",
                f"case study {research_plan.get('topic')}"
            ]
            
            industry_sources = []
            for query in industry_queries:
                rag_result = await self.rag_manager.process_query(
                    query=query,
                    filters={'source_type': 'industry', 'published_after': '2020-01-01'}
                )
                
                for chunk in rag_result.retrieved_chunks:
                    if chunk.relevance_score > 0.6:
                        industry_sources.append({
                            'title': chunk.metadata.get('title', ''),
                            'company': chunk.metadata.get('company', ''),
                            'report_type': chunk.metadata.get('report_type', ''),
                            'publication_date': chunk.metadata.get('publication_date', ''),
                            'summary': chunk.content[:500],
                            'relevance_score': chunk.relevance_score,
                            'data_quality': chunk.metadata.get('data_quality', 'medium')
                        })
            
            return industry_sources[:15]  # Ограничение до 15 источников
            
        except Exception as e:
            self.logger.error(f"Error collecting industry sources: {str(e)}")
            return []
    
    async def _collect_empirical_data(self, research_plan: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Сбор эмпирических данных."""
        try:
            # Поиск данных исследований, экспериментов, статистики
            empirical_queries = [
                f"empirical study {research_plan.get('topic')}",
                f"experimental data {research_plan.get('topic')}",
                f"statistical analysis {research_plan.get('topic')}"
            ]
            
            empirical_data = []
            for query in empirical_queries:
                rag_result = await self.rag_manager.process_query(
                    query=query,
                    filters={'source_type': 'empirical', 'methodology': 'experimental'}
                )
                
                for chunk in rag_result.retrieved_chunks:
                    if chunk.relevance_score > 0.5:
                        empirical_data.append({
                            'study_title': chunk.metadata.get('title', ''),
                            'methodology': chunk.metadata.get('methodology', ''),
                            'sample_size': chunk.metadata.get('sample_size', 0),
                            'statistical_significance': chunk.metadata.get('statistical_significance', False),
                            'findings': chunk.content[:500],
                            'relevance_score': chunk.relevance_score,
                            'quality_rating': chunk.metadata.get('quality_rating', 'medium')
                        })
            
            return empirical_data[:10]  # Ограничение до 10 источников
            
        except Exception as e:
            self.logger.error(f"Error collecting empirical data: {str(e)}")
            return []
    
    async def _analyze_and_synthesize(self, collected_data: Dict[str, Any],
                                   research_data: ResearchRequest) -> Dict[str, Any]:
        """Анализ и синтез собранных данных."""
        try:
            # Комбинирование всех источников
            all_sources = (
                collected_data.get('academic_sources', []) +
                collected_data.get('industry_sources', []) +
                collected_data.get('empirical_data', [])
            )
            
            # Синтез через KAG для выявления связей
            synthesis_text = await self._synthesize_sources(all_sources)
            
            # Обновление графа знаний
            await self.kag_manager.update_graph(synthesis_text, "research_synthesis")
            
            # Анализ причинно-следственных связей
            causal_analysis = await self.cag_manager.apply_causal_inference({
                'events': [{
                    'type': 'research_data',
                    'sources_count': len(all_sources),
                    'topic': research_data.topic,
                    'timestamp': datetime.now().isoformat()
                }]
            })
            
            # Генерация комплексного анализа
            analysis_prompt = f"""
            Analyze and synthesize the following research data:
            
            Topic: {research_data.topic}
            Research Depth: {research_data.research_depth}
            
            Academic Sources: {len(collected_data.get('academic_sources', []))} papers found
            Industry Sources: {len(collected_data.get('industry_sources', []))} reports found
            Empirical Data: {len(collected_data.get('empirical_data', []))} studies found
            
            Causal Analysis: {json.dumps(causal_analysis.get('relations', []), indent=2)}
            
            Provide a comprehensive analysis that includes:
            1. Key themes and patterns across sources
            2. Consensus and controversies in the field
            3. Methodological strengths and limitations
            4. Practical implications and applications
            5. Research gaps and future directions
            
            Structure the analysis with clear sections and evidence-based conclusions.
            """
            
            llm_response = await self.llm_manager.generate_response(
                prompt=analysis_prompt,
                max_tokens=3000,
                temperature=0.2
            )
            
            return {
                'synthesis_text': llm_response.get('text', ''),
                'key_themes': await self._extract_key_themes(llm_response.get('text', '')),
                'consensus_points': await self._extract_consensus(llm_response.get('text', '')),
                'controversies': await self._extract_controversies(llm_response.get('text', '')),
                'methodological_analysis': await self._analyze_methodologies(all_sources),
                'practical_implications': await self._extract_implications(llm_response.get('text', '')),
                'research_gaps': await self._identify_research_gaps(llm_response.get('text', ''))
            }
            
        except Exception as e:
            self.logger.error(f"Error in analysis and synthesis: {str(e)}")
            return {'synthesis_text': '', 'error': str(e)}
    
    async def _generate_insights(self, analysis_results: Dict[str, Any],
                              research_data: ResearchRequest) -> List[str]:
        """Генерация инсайтов на основе анализа."""
        try:
            insights_prompt = f"""
            Generate actionable insights based on the following research analysis:
            
            Topic: {research_data.topic}
            
            Key Themes: {json.dumps(analysis_results.get('key_themes', []), indent=2)}
            Consensus Points: {json.dumps(analysis_results.get('consensus_points', []), indent=2)}
            Controversies: {json.dumps(analysis_results.get('controversies', []), indent=2)}
            Research Gaps: {json.dumps(analysis_results.get('research_gaps', []), indent=2)}
            
            Generate insights that are:
            1. Evidence-based and well-supported
            2. Actionable and practical
            3. Forward-looking and strategic
            4. Specific and measurable
            5. Relevant to stakeholders
            
            Provide 5-7 insights in JSON format.
            """
            
            llm_response = await self.llm_manager.generate_response(
                prompt=insights_prompt,
                max_tokens=1000,
                temperature=0.4
            )
            
            # Парсинг инсайтов
            insights_text = llm_response.get('text', '')
            insights = self._parse_insights(insights_text)
            
            return insights
            
        except Exception as e:
            self.logger.error(f"Error generating insights: {str(e)}")
            return []
    
    async def _generate_research_report(self, research_data: ResearchRequest,
                                    research_plan: Dict[str, Any],
                                    collected_data: Dict[str, Any],
                                    analysis_results: Dict[str, Any],
                                    insights: List[str]) -> ResearchResult:
        """Генерация финального отчета исследования."""
        try:
            # Генерация executive summary
            executive_summary = await self._generate_executive_summary(
                research_data, analysis_results, insights
            )
            
            # Формирование ключевых находок
            key_findings = await self._extract_key_findings(analysis_results)
            
            # Детальный анализ
            detailed_analysis = analysis_results.get('synthesis_text', '')
            
            # Комбинирование всех источников
            all_sources = (
                collected_data.get('academic_sources', []) +
                collected_data.get('industry_sources', []) +
                collected_data.get('empirical_data', [])
            )
            
            # Генерация рекомендаций
            recommendations = await self._generate_recommendations(
                research_data, analysis_results, insights
            )
            
            # Оценка confidence
            confidence_score = await self._calculate_research_confidence(
                research_data, collected_data, analysis_results
            )
            
            # Определение методологии
            methodology = research_plan.get('methodology', 'Mixed-methods research')
            
            # Определение ограничений
            limitations = await self._identify_limitations(research_data, collected_data)
            
            return ResearchResult(
                topic=research_data.topic,
                executive_summary=executive_summary,
                key_findings=key_findings,
                detailed_analysis=detailed_analysis,
                sources=all_sources,
                insights=insights,
                recommendations=recommendations,
                methodology=methodology,
                limitations=limitations,
                confidence_score=confidence_score,
                research_id=str(uuid.uuid4()),
                timestamp=datetime.now().isoformat(),
                processing_time=0.0  # Будет обновлено извне
            )
            
        except Exception as e:
            self.logger.error(f"Error generating research report: {str(e)}")
            raise
    
    async def _send_research_result(self, recipient: str, result: ResearchResult):
        """Отправка результата исследования."""
        await self.send_message(recipient, {
            'type': 'research_result',
            'result': result.__dict__,
            'timestamp': datetime.now().isoformat()
        })
    
    async def _send_research_error(self, recipient: str, topic: str, error: str):
        """Отправка ошибки исследования."""
        await self.send_message(recipient, {
            'type': 'research_error',
            'topic': topic,
            'error': error,
            'timestamp': datetime.now().isoformat()
        })
    
    def _update_research_metrics(self, result: ResearchResult, processing_time: float):
        """Обновление исследовательских метрик."""
        self.research_metrics['research_projects_completed'] += 1
        
        # Обновление среднего времени исследования
        current_avg = self.research_metrics['average_research_time']
        n = self.research_metrics['research_projects_completed']
        new_avg = (current_avg * (n - 1) + processing_time) / n
        self.research_metrics['average_research_time'] = new_avg
        
        # Обновление других метрик
        self.research_metrics['sources_analyzed'] += len(result.sources)
        self.research_metrics['insight_generation_rate'] = len(result.insights) / processing_time
        self.research_metrics['fact_verification_accuracy'] = result.confidence_score
    
    def get_status(self) -> Dict[str, Any]:
        """Получение статуса исследовательского агента."""
        base_status = super().get_status()
        
        # Добавление исследовательских метрик
        base_status['research_metrics'] = self.research_metrics
        base_status['research_methodologies'] = list(self.research_methodologies.keys())
        
        return base_status
```

## 🛡️ Security Agent

### Основные обязанности

1. **Мониторинг безопасности** - обнаружение угроз и аномалий
2. **Анализ рисков** - оценка и классификация рисков
3. **Управление доступом** - контроль и аудит доступа
4. **Инцидент-менеджмент** - реагирование на инциденты безопасности

### Реализация

```python
# aios/agents/security_agent.py
import asyncio
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import json
import uuid

from .knowledge_agent import KnowledgeAgent

@dataclass
class SecurityEvent:
    """Структура события безопасности."""
    event_id: str
    event_type: str  # threat, anomaly, policy_v
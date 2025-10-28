"""
Airbyte Integration for Knowledge Agent
RAG-KAG-CAG Managers integration with Airbyte data ingestion
"""

import asyncio
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from dataclasses import dataclass

from a2afabric.core.agentbase import Agent
from a2afabric.core.runtime import FabricRuntime

logger = logging.getLogger(__name__)

@dataclass
class DataIngestionEvent:
    """Data ingestion event from Airbyte"""
    source_type: str
    source_name: str
    topic: str
    data: Dict[str, Any]
    metadata: Dict[str, Any]
    timestamp: datetime

class AirbyteKnowledgeIntegration:
    """
    Integration layer between Airbyte and RAG-KAG-CAG managers
    Handles data ingestion events and routes them to appropriate processors
    """
    
    def __init__(self, knowledge_agent: Agent, runtime: FabricRuntime):
        self.knowledge_agent = knowledge_agent
        self.runtime = runtime
        self.event_bus = runtime.get_event_bus()
        
        # Data routing configuration
        self.topic_routing = {
            # RAG topics
            "airbyte.raw.postgres.customers": "rag",
            "airbyte.raw.postgres.orders": "rag",
            "airbyte.raw.postgres.products": "rag",
            "airbyte.raw.salesforce.*": "rag",
            "airbyte.raw.zendesk.tickets": "rag",
            
            # KAG topics
            "airbyte.raw.mongodb.profiles": "kag",
            "airbyte.raw.salesforce.accounts": "kag",
            "airbyte.raw.salesforce.contacts": "kag",
            
            # CAG topics
            "airbyte.raw.clickhouse.user_events": "cag",
            "airbyte.raw.clickhouse.system_metrics": "cag",
            "airbyte.raw.zendesk.users": "cag",
            
            # Document processing
            "docling.raw": "docling"
        }
        
        # Data transformation pipelines
        self.transformation_pipelines = {
            "rag": self._transform_for_rag,
            "kag": self._transform_for_kag,
            "cag": self._transform_for_cag,
            "docling": self._transform_for_docling
        }
        
        # Processing statistics
        self.processing_stats = {
            "total_events": 0,
            "rag_events": 0,
            "kag_events": 0,
            "cag_events": 0,
            "docling_events": 0,
            "errors": 0
        }
        
        logger.info("🔗 AirbyteKnowledgeIntegration initialized")

    async def start(self) -> None:
        """Start the integration service"""
        # Subscribe to Airbyte events
        await self.event_bus.subscribe("airbyte_data_received", self._handle_airbyte_data)
        await self.event_bus.subscribe("airbyte_sync_completed", self._handle_sync_completed)
        await self.event_bus.subscribe("airbyte_schema_change", self._handle_schema_change)
        
        # Start periodic statistics reporting
        asyncio.create_task(self._report_statistics())
        
        logger.info("✅ AirbyteKnowledgeIntegration started")

    async def _handle_airbyte_data(self, event) -> None:
        """Handle incoming data from Airbyte"""
        try:
            data = event.payload
            ingestion_event = DataIngestionEvent(
                source_type=data.get("source_type"),
                source_name=data.get("source_name"),
                topic=data.get("topic"),
                data=data.get("data", {}),
                metadata=data.get("metadata", {}),
                timestamp=datetime.fromisoformat(data.get("timestamp", datetime.now(timezone.utc).isoformat()))
            )
            
            # Route data to appropriate processor
            processor_type = self._route_data(ingestion_event.topic)
            
            if processor_type:
                await self._process_data(ingestion_event, processor_type)
            else:
                logger.warning(f"🤷 No processor found for topic: {ingestion_event.topic}")
                
        except Exception as e:
            logger.error(f"❌ Error handling Airbyte data: {e}")
            self.processing_stats["errors"] += 1

    async def _handle_sync_completed(self, event) -> None:
        """Handle Airbyte sync completion"""
        try:
            data = event.payload
            connection_id = data.get("connection_id")
            records_processed = data.get("records_processed", 0)
            
            logger.info(f"📊 Airbyte sync completed: {connection_id}, records: {records_processed}")
            
            # Trigger knowledge graph updates if needed
            if self._should_update_knowledge_graph(connection_id):
                await self._trigger_knowledge_graph_update(connection_id)
                
        except Exception as e:
            logger.error(f"❌ Error handling sync completion: {e}")

    async def _handle_schema_change(self, event) -> None:
        """Handle schema changes from Airbyte"""
        try:
            data = event.payload
            connection_id = data.get("connection_id")
            changes = data.get("changes", [])
            
            logger.warning(f"⚠️ Schema change detected: {connection_id}, changes: {changes}")
            
            # Update knowledge graph schema
            await self._update_knowledge_graph_schema(connection_id, changes)
            
            # Notify relevant managers
            await self._notify_schema_change(connection_id, changes)
            
        except Exception as e:
            logger.error(f"❌ Error handling schema change: {e}")

    def _route_data(self, topic: str) -> Optional[str]:
        """Route data topic to appropriate processor"""
        for pattern, processor in self.topic_routing.items():
            if self._match_pattern(topic, pattern):
                return processor
        return None

    def _match_pattern(self, topic: str, pattern: str) -> bool:
        """Match topic against pattern with wildcards"""
        if "*" in pattern:
            pattern_parts = pattern.split("*")
            return topic.startswith(pattern_parts[0])
        return topic == pattern

    async def _process_data(self, event: DataIngestionEvent, processor_type: str) -> None:
        """Process data with appropriate transformer"""
        try:
            # Transform data
            transformer = self.transformation_pipelines.get(processor_type)
            if not transformer:
                logger.error(f"❌ No transformer found for processor: {processor_type}")
                return
            
            transformed_data = await transformer(event)
            
            # Send to appropriate manager
            if processor_type == "rag":
                await self._send_to_rag_manager(transformed_data)
            elif processor_type == "kag":
                await self._send_to_kag_manager(transformed_data)
            elif processor_type == "cag":
                await self._send_to_cag_manager(transformed_data)
            elif processor_type == "docling":
                await self._send_to_docling_processor(transformed_data)
            
            # Update statistics
            self.processing_stats["total_events"] += 1
            self.processing_stats[f"{processor_type}_events"] += 1
            
        except Exception as e:
            logger.error(f"❌ Error processing data: {e}")
            self.processing_stats["errors"] += 1

    async def _transform_for_rag(self, event: DataIngestionEvent) -> Dict[str, Any]:
        """Transform data for RAG processing"""
        transformed = {
            "id": event.data.get("id"),
            "content": self._extract_content_for_rag(event.data),
            "metadata": {
                "source": event.source_name,
                "source_type": event.source_type,
                "topic": event.topic,
                "timestamp": event.timestamp.isoformat(),
                "original_data": event.data
            }
        }
        
        # Add document-specific metadata
        if event.source_type == "postgres":
            transformed["metadata"]["table"] = event.metadata.get("table")
            transformed["metadata"]["operation"] = event.metadata.get("operation")
        elif event.source_type == "salesforce":
            transformed["metadata"]["object_type"] = event.metadata.get("object")
            transformed["metadata"]["record_type"] = event.data.get("RecordType")
            
        return transformed

    async def _transform_for_kag(self, event: DataIngestionEvent) -> Dict[str, Any]:
        """Transform data for KAG processing"""
        transformed = {
            "entities": await self._extract_entities(event.data),
            "relations": await self._extract_relations(event.data),
            "metadata": {
                "source": event.source_name,
                "source_type": event.source_type,
                "topic": event.topic,
                "timestamp": event.timestamp.isoformat(),
                "confidence": 0.8
            }
        }
        
        return transformed

    async def _transform_for_cag(self, event: DataIngestionEvent) -> Dict[str, Any]:
        """Transform data for CAG processing"""
        transformed = {
            "events": self._extract_events(event.data),
            "metrics": self._extract_metrics(event.data),
            "timestamp": event.timestamp.isoformat(),
            "metadata": {
                "source": event.source_name,
                "source_type": event.source_type,
                "topic": event.topic
            }
        }
        
        return transformed

    async def _transform_for_docling(self, event: DataIngestionEvent) -> Dict[str, Any]:
        """Transform data for document processing"""
        transformed = {
            "document_id": event.data.get("id"),
            "content": event.data.get("content"),
            "metadata": event.data.get("metadata", {}),
            "source": {
                "bucket": event.metadata.get("bucket"),
                "key": event.metadata.get("key"),
                "size": event.metadata.get("size"),
                "content_type": event.metadata.get("content_type")
            },
            "processing_options": {
                "extract_tables": True,
                "extract_images": True,
                "ocr_enabled": True
            }
        }
        
        return transformed

    def _extract_content_for_rag(self, data: Dict[str, Any]) -> str:
        """Extract content for RAG from various data types"""
        content_parts = []
        
        # Extract text fields
        text_fields = ["description", "content", "text", "body", "subject"]
        for field in text_fields:
            if field in data and data[field]:
                content_parts.append(str(data[field]))
        
        # Extract structured data as JSON
        if not content_parts:
            content_parts.append(json.dumps(data, indent=2))
        
        return " ".join(content_parts)

    async def _extract_entities(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract entities for knowledge graph"""
        entities = []
        
        # Extract person entities
        person_fields = ["name", "customer_name", "contact_name", "user_name"]
        for field in person_fields:
            if field in data and data[field]:
                entities.append({
                    "type": "PERSON",
                    "name": data[field],
                    "confidence": 0.9
                })
        
        # Extract organization entities
        org_fields = ["company", "organization", "account_name"]
        for field in org_fields:
            if field in data and data[field]:
                entities.append({
                    "type": "ORGANIZATION",
                    "name": data[field],
                    "confidence": 0.8
                })
        
        # Extract location entities
        location_fields = ["city", "country", "address"]
        for field in location_fields:
            if field in data and data[field]:
                entities.append({
                    "type": "LOCATION",
                    "name": data[field],
                    "confidence": 0.7
                })
        
        return entities

    async def _extract_relations(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract relations for knowledge graph"""
        relations = []
        
        # Extract customer-order relations
        if "customer_id" in data and "order_id" in data:
            relations.append({
                "subject": data["customer_id"],
                "object": data["order_id"],
                "relation": "PLACED_ORDER",
                "confidence": 0.9
            })
        
        # Extract user-account relations
        if "user_id" in data and "account_id" in data:
            relations.append({
                "subject": data["user_id"],
                "object": data["account_id"],
                "relation": "BELONGS_TO",
                "confidence": 0.8
            })
        
        return relations

    def _extract_events(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract events for causal analysis"""
        events = []
        
        # Extract user events
        if "event_type" in data:
            events.append({
                "type": data["event_type"],
                "user_id": data.get("user_id"),
                "timestamp": data.get("timestamp"),
                "properties": data.get("properties", {})
            })
        
        # Extract system events
        if "metric_name" in data:
            events.append({
                "type": "system_metric",
                "metric": data["metric_name"],
                "value": data.get("value"),
                "timestamp": data.get("timestamp")
            })
        
        return events

    def _extract_metrics(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract metrics for causal analysis"""
        metrics = []
        
        # Extract numeric fields as metrics
        for key, value in data.items():
            if isinstance(value, (int, float)) and not key.endswith("_id"):
                metrics.append({
                    "name": key,
                    "value": value,
                    "timestamp": data.get("timestamp")
                })
        
        return metrics

    async def _send_to_rag_manager(self, data: Dict[str, Any]) -> None:
        """Send data to RAG manager"""
        await self.event_bus.publish("rag_data_received", {
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    async def _send_to_kag_manager(self, data: Dict[str, Any]) -> None:
        """Send data to KAG manager"""
        await self.event_bus.publish("kag_data_received", {
            "entities": data.get("entities", []),
            "relations": data.get("relations", []),
            "metadata": data.get("metadata", {}),
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    async def _send_to_cag_manager(self, data: Dict[str, Any]) -> None:
        """Send data to CAG manager"""
        await self.event_bus.publish("cag_data_received", {
            "events": data.get("events", []),
            "metrics": data.get("metrics", []),
            "timestamp": data.get("timestamp"),
            "metadata": data.get("metadata", {})
        })

    async def _send_to_docling_processor(self, data: Dict[str, Any]) -> None:
        """Send data to document processor"""
        await self.event_bus.publish("document_processing_request", {
            "document": data,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    def _should_update_knowledge_graph(self, connection_id: str) -> bool:
        """Check if knowledge graph should be updated"""
        # Define which connections trigger knowledge graph updates
        kg_connections = [
            "mongodb-to-kafka-kag",
            "salesforce-to-kafka-crm",
            "postgres-to-kafka-rag"
        ]
        return connection_id in kg_connections

    async def _trigger_knowledge_graph_update(self, connection_id: str) -> None:
        """Trigger knowledge graph update"""
        await self.event_bus.publish("knowledge_graph_update_requested", {
            "connection_id": connection_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    async def _update_knowledge_graph_schema(self, connection_id: str, changes: List[Dict[str, Any]]) -> None:
        """Update knowledge graph schema"""
        await self.event_bus.publish("knowledge_graph_schema_update", {
            "connection_id": connection_id,
            "changes": changes,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    async def _notify_schema_change(self, connection_id: str, changes: List[Dict[str, Any]]) -> None:
        """Notify managers about schema changes"""
        await self.event_bus.publish("schema_change_notification", {
            "connection_id": connection_id,
            "changes": changes,
            "affected_managers": ["rag", "kag", "cag"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    async def _report_statistics(self) -> None:
        """Report processing statistics periodically"""
        while True:
            try:
                await asyncio.sleep(300)  # Report every 5 minutes
                
                stats = self.processing_stats.copy()
                stats["timestamp"] = datetime.now(timezone.utc).isoformat()
                
                await self.event_bus.publish("airbyte_integration_stats", stats)
                
                logger.info(f"📊 Airbyte Integration Stats: {stats}")
                
            except Exception as e:
                logger.error(f"❌ Error reporting statistics: {e}")
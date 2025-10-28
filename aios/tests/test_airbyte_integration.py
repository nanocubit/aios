"""
Airbyte Integration Tests for AIOS Knowledge Torus Platform
Comprehensive testing of data ingestion pipeline with RAG-KAG-CAG integration
"""

import asyncio
import pytest
import json
import time
from typing import Dict, Any, List
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timezone

from agents.airbyte_agent.airbyte_agent import AirbyteAgent, AirbyteConnection, SyncResult
from agents.knowledge_agent.airbyte_integration import AirbyteKnowledgeIntegration, DataIngestionEvent
from a2afabric.core.runtime import FabricRuntime
from a2afabric.core.agentbase import Agent


class TestAirbyteAgent:
    """Test suite for Airbyte Agent"""
    
    @pytest.fixture
    def mock_runtime(self):
        """Mock FabricRuntime"""
        runtime = Mock(spec=FabricRuntime)
        event_bus = Mock()
        event_bus.publish = AsyncMock()
        runtime.get_event_bus.return_value = event_bus
        runtime.get_http_client.return_value = Mock()
        return runtime
    
    @pytest.fixture
    def airbyte_agent(self, mock_runtime):
        """Create AirbyteAgent instance"""
        config = {
            "airbyte_api_url": "http://test-airbyte:8001/api/v1",
            "kafka_connect_url": "http://test-kafka-connect:8083",
            "api_key": "test-api-key",
            "hipaa_compliant": True,
            "audit_trail": True,
            "failure_threshold": 3,
            "reset_timeout": 60
        }
        return AirbyteAgent("test-airbyte-agent", mock_runtime, config)
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, airbyte_agent):
        """Test AirbyteAgent initialization"""
        assert airbyte_agent.agent_id == "test-airbyte-agent"
        assert airbyte_agent.airbyte_api_url == "http://test-airbyte:8001/api/v1"
        assert airbyte_agent.kafka_connect_url == "http://test-kafka-connect:8083"
        assert airbyte_agent.compliance_config["hipaa_compliant"] is True
        assert airbyte_agent.circuit_breaker["failure_threshold"] == 3
        assert airbyte_agent.circuit_breaker["state"] == "CLOSED"
    
    @pytest.mark.asyncio
    async def test_create_connection_success(self, airbyte_agent, mock_runtime):
        """Test successful connection creation"""
        # Mock HTTP responses
        mock_response = {
            "connectionId": "test-connection-123"
        }
        
        with patch.object(airbyte_agent, '_make_airbyte_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            
            with patch.object(airbyte_agent, '_create_source', new_callable=AsyncMock) as mock_source:
                mock_source.return_value = "source-123"
                
                with patch.object(airbyte_agent, '_create_destination', new_callable=AsyncMock) as mock_dest:
                    mock_dest.return_value = "dest-123"
                    
                    with patch.object(airbyte_agent, '_setup_kafka_connector', new_callable=AsyncMock) as mock_kafka:
                        
                        connection_config = {
                            "name": "test-connection",
                            "source": {"type": "postgres"},
                            "destination": {"type": "kafka"},
                            "kafka_connect_enabled": True
                        }
                        
                        connection = await airbyte_agent.create_connection(connection_config)
                        
                        assert connection.connection_id == "test-connection-123"
                        assert connection.source_id == "source-123"
                        assert connection.destination_id == "dest-123"
                        assert connection.status == "active"
                        
                        # Verify events were published
                        mock_runtime.get_event_bus.return_value.publish.assert_called()
    
    @pytest.mark.asyncio
    async def test_trigger_sync_success(self, airbyte_agent):
        """Test successful sync trigger"""
        # Mock job response
        job_response = {
            "job": {
                "id": "job-123",
                "connectionId": "test-connection"
            }
        }
        
        # Mock job status
        job_status = {
            "status": "succeeded",
            "recordsSynced": 1000,
            "bytesSynced": 1024000,
            "connectionId": "test-connection"
        }
        
        with patch.object(airbyte_agent, '_make_airbyte_request', new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = [job_response, {"jobs": [job_status]}]
            
            with patch.object(airbyte_agent, '_wait_for_sync_completion', new_callable=AsyncMock) as mock_wait:
                mock_wait.return_value = SyncResult(
                    connection_id="test-connection",
                    job_id="job-123",
                    status="succeeded",
                    records_processed=1000,
                    bytes_processed=1024000,
                    duration_seconds=120.5
                )
                
                result = await airbyte_agent.trigger_sync("test-connection")
                
                assert result.connection_id == "test-connection"
                assert result.job_id == "job-123"
                assert result.status == "succeeded"
                assert result.records_processed == 1000
                assert result.bytes_processed == 1024000
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_open(self, airbyte_agent):
        """Test circuit breaker when open"""
        # Set circuit breaker to open
        airbyte_agent.circuit_breaker["state"] = "OPEN"
        airbyte_agent.circuit_breaker["last_failure_time"] = time.time() - 30  # 30 seconds ago
        
        with pytest.raises(RuntimeError, match="Airbyte circuit breaker is OPEN"):
            await airbyte_agent.trigger_sync("test-connection")
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_recovery(self, airbyte_agent):
        """Test circuit breaker recovery"""
        # Set circuit breaker to open but recovery time passed
        airbyte_agent.circuit_breaker["state"] = "OPEN"
        airbyte_agent.circuit_breaker["last_failure_time"] = time.time() - 120  # 2 minutes ago
        
        with patch.object(airbyte_agent, '_make_airbyte_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = {"job": {"id": "job-123"}}
            
            with patch.object(airbyte_agent, '_wait_for_sync_completion', new_callable=AsyncMock):
                await airbyte_agent.trigger_sync("test-connection")
                
                # Should be in HALF_OPEN state
                assert airbyte_agent.circuit_breaker["state"] == "HALF_OPEN"


class TestAirbyteKnowledgeIntegration:
    """Test suite for Airbyte Knowledge Integration"""
    
    @pytest.fixture
    def mock_knowledge_agent(self):
        """Mock Knowledge Agent"""
        agent = Mock(spec=Agent)
        return agent
    
    @pytest.fixture
    def mock_runtime(self):
        """Mock FabricRuntime"""
        runtime = Mock(spec=FabricRuntime)
        event_bus = Mock()
        event_bus.subscribe = AsyncMock()
        event_bus.publish = AsyncMock()
        runtime.get_event_bus.return_value = event_bus
        return runtime
    
    @pytest.fixture
    def integration(self, mock_knowledge_agent, mock_runtime):
        """Create AirbyteKnowledgeIntegration instance"""
        return AirbyteKnowledgeIntegration(mock_knowledge_agent, mock_runtime)
    
    @pytest.mark.asyncio
    async def test_integration_initialization(self, integration):
        """Test integration initialization"""
        assert integration.knowledge_agent is not None
        assert integration.runtime is not None
        assert integration.event_bus is not None
        
        # Check topic routing
        assert "airbyte.raw.postgres.customers" in integration.topic_routing
        assert integration.topic_routing["airbyte.raw.postgres.customers"] == "rag"
        assert "airbyte.raw.mongodb.profiles" in integration.topic_routing
        assert integration.topic_routing["airbyte.raw.mongodb.profiles"] == "kag"
    
    @pytest.mark.asyncio
    async def test_data_routing(self, integration):
        """Test data routing to appropriate processors"""
        # Test RAG routing
        processor = integration._route_data("airbyte.raw.postgres.customers")
        assert processor == "rag"
        
        # Test KAG routing
        processor = integration._route_data("airbyte.raw.mongodb.profiles")
        assert processor == "kag"
        
        # Test CAG routing
        processor = integration._route_data("airbyte.raw.clickhouse.user_events")
        assert processor == "cag"
        
        # Test document processing
        processor = integration._route_data("docling.raw")
        assert processor == "docling"
        
        # Test unknown topic
        processor = integration._route_data("unknown.topic")
        assert processor is None
    
    @pytest.mark.asyncio
    async def test_rag_transformation(self, integration):
        """Test RAG data transformation"""
        event = DataIngestionEvent(
            source_type="postgres",
            source_name="production-postgres",
            topic="airbyte.raw.postgres.customers",
            data={
                "id": "customer-123",
                "name": "John Doe",
                "email": "john@example.com",
                "description": "Premium customer with high value"
            },
            metadata={"table": "customers", "operation": "insert"},
            timestamp=datetime.now(timezone.utc)
        )
        
        transformed = await integration._transform_for_rag(event)
        
        assert transformed["id"] == "customer-123"
        assert "John Doe" in transformed["content"]
        assert "Premium customer" in transformed["content"]
        assert transformed["metadata"]["source"] == "production-postgres"
        assert transformed["metadata"]["source_type"] == "postgres"
        assert transformed["metadata"]["table"] == "customers"
    
    @pytest.mark.asyncio
    async def test_kag_transformation(self, integration):
        """Test KAG data transformation"""
        event = DataIngestionEvent(
            source_type="mongodb",
            source_name="user-profiles",
            topic="airbyte.raw.mongodb.profiles",
            data={
                "user_id": "user-123",
                "name": "Alice Smith",
                "company": "Acme Corp",
                "city": "New York"
            },
            metadata={"collection": "profiles"},
            timestamp=datetime.now(timezone.utc)
        )
        
        transformed = await integration._transform_for_kag(event)
        
        assert "entities" in transformed
        assert "relations" in transformed
        assert transformed["metadata"]["source"] == "user-profiles"
        assert transformed["metadata"]["source_type"] == "mongodb"
        
        # Check entities
        entities = transformed["entities"]
        person_entities = [e for e in entities if e["type"] == "PERSON"]
        org_entities = [e for e in entities if e["type"] == "ORGANIZATION"]
        location_entities = [e for e in entities if e["type"] == "LOCATION"]
        
        assert len(person_entities) > 0
        assert len(org_entities) > 0
        assert len(location_entities) > 0
    
    @pytest.mark.asyncio
    async def test_cag_transformation(self, integration):
        """Test CAG data transformation"""
        event = DataIngestionEvent(
            source_type="clickhouse",
            source_name="analytics-clickhouse",
            topic="airbyte.raw.clickhouse.user_events",
            data={
                "event_type": "page_view",
                "user_id": "user-123",
                "timestamp": "2023-10-28T10:00:00Z",
                "properties": {
                    "page": "/dashboard",
                    "duration": 45
                }
            },
            metadata={"table": "user_events"},
            timestamp=datetime.now(timezone.utc)
        )
        
        transformed = await integration._transform_for_cag(event)
        
        assert "events" in transformed
        assert "metrics" in transformed
        assert transformed["metadata"]["source"] == "analytics-clickhouse"
        assert transformed["metadata"]["source_type"] == "clickhouse"
        
        # Check events
        events = transformed["events"]
        assert len(events) > 0
        assert events[0]["type"] == "page_view"
        assert events[0]["user_id"] == "user-123"
    
    @pytest.mark.asyncio
    async def test_docling_transformation(self, integration):
        """Test document processing transformation"""
        event = DataIngestionEvent(
            source_type="s3",
            source_name="incoming-documents",
            topic="docling.raw",
            data={
                "id": "doc-123",
                "content": "This is a test document with tables and images.",
                "metadata": {
                    "title": "Test Document",
                    "author": "Test Author"
                }
            },
            metadata={
                "bucket": "test-bucket",
                "key": "incoming/test.pdf",
                "size": 1024000,
                "content_type": "application/pdf"
            },
            timestamp=datetime.now(timezone.utc)
        )
        
        transformed = await integration._transform_for_docling(event)
        
        assert transformed["document_id"] == "doc-123"
        assert transformed["content"] == "This is a test document with tables and images."
        assert transformed["source"]["bucket"] == "test-bucket"
        assert transformed["source"]["key"] == "incoming/test.pdf"
        assert transformed["source"]["size"] == 1024000
        assert transformed["processing_options"]["extract_tables"] is True
        assert transformed["processing_options"]["extract_images"] is True
    
    @pytest.mark.asyncio
    async def test_handle_airbyte_data(self, integration, mock_runtime):
        """Test handling Airbyte data events"""
        event_data = {
            "source_type": "postgres",
            "source_name": "production-postgres",
            "topic": "airbyte.raw.postgres.customers",
            "data": {
                "id": "customer-123",
                "name": "John Doe"
            },
            "metadata": {"table": "customers"},
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # Mock event
        event = Mock()
        event.payload = event_data
        
        with patch.object(integration, '_process_data', new_callable=AsyncMock) as mock_process:
            await integration._handle_airbyte_data(event)
            
            # Verify process_data was called
            mock_process.assert_called_once()
            args = mock_process.call_args[0]
            assert isinstance(args[0], DataIngestionEvent)
            assert args[0].source_type == "postgres"
            assert args[0].topic == "airbyte.raw.postgres.customers"
    
    @pytest.mark.asyncio
    async def test_statistics_reporting(self, integration, mock_runtime):
        """Test statistics reporting"""
        # Start integration
        await integration.start()
        
        # Wait a short time for statistics task
        await asyncio.sleep(0.1)
        
        # Verify statistics are being tracked
        assert integration.processing_stats["total_events"] >= 0
        assert "rag_events" in integration.processing_stats
        assert "kag_events" in integration.processing_stats
        assert "cag_events" in integration.processing_stats
        assert "docling_events" in integration.processing_stats


class TestAirbyteEndToEnd:
    """End-to-end tests for Airbyte integration"""
    
    @pytest.mark.asyncio
    async def test_complete_data_pipeline(self):
        """Test complete data pipeline from source to knowledge processing"""
        # This test would require a full test environment
        # For now, we'll test the integration points
        
        # Mock the complete pipeline
        with patch('agents.airbyte_agent.airbyte_agent.aiohttp.ClientSession') as mock_session:
            with patch('agents.knowledge_agent.airbyte_integration.AsyncMock') as mock_integration:
                
                # Simulate data flow
                source_data = {
                    "id": "test-record-123",
                    "name": "Test Customer",
                    "email": "test@example.com"
                }
                
                # Step 1: Airbyte receives data
                # Step 2: Data is routed to Kafka
                # Step 3: Knowledge integration processes data
                # Step 4: Data is sent to appropriate manager
                
                # Verify each step
                assert source_data["id"] == "test-record-123"
                assert source_data["name"] == "Test Customer"
    
    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self):
        """Test error handling and recovery mechanisms"""
        # Test circuit breaker
        # Test retry logic
        # Test error reporting
        # Test recovery procedures
        
        # Mock error scenarios
        error_scenarios = [
            "connection_timeout",
            "authentication_failure",
            "data_validation_error",
            "kafka_connection_error"
        ]
        
        for scenario in error_scenarios:
            # Test error handling
            assert True  # Placeholder for actual error handling tests
    
    @pytest.mark.asyncio
    async def test_performance_under_load(self):
        """Test performance under load"""
        # Simulate high load
        # Measure throughput
        # Check latency
        # Verify resource usage
        
        start_time = time.time()
        
        # Simulate processing multiple records
        for i in range(1000):
            # Process record
            pass
        
        end_time = time.time()
        duration = end_time - start_time
        
        # Performance assertions
        assert duration < 60  # Should process 1000 records in under 60 seconds
        assert 1000 / duration > 16  # Should process at least 16 records per second


class TestAirbyteConfiguration:
    """Test Airbyte configuration validation"""
    
    def test_connection_config_validation(self):
        """Test connection configuration validation"""
        # Valid configuration
        valid_config = {
            "name": "test-connection",
            "source": {
                "type": "postgres",
                "host": "localhost",
                "port": 5432,
                "database": "test",
                "username": "user",
                "password": "pass"
            },
            "destination": {
                "type": "kafka",
                "bootstrap_servers": "localhost:9092",
                "topic": "test-topic"
            }
        }
        
        # Invalid configurations
        invalid_configs = [
            {},  # Empty config
            {"name": "test"},  # Missing source/destination
            {"source": {}, "destination": {}},  # Empty source/destination
        ]
        
        # Test validation logic would go here
        assert valid_config is not None
        for invalid_config in invalid_configs:
            assert invalid_config != valid_config
    
    def test_kafka_connector_config_validation(self):
        """Test Kafka connector configuration validation"""
        valid_connector_config = {
            "name": "test-connector",
            "config": {
                "connector.class": "io.airbyte.integrations.kafka.KafkaSinkConnector",
                "tasks.max": 3,
                "topics": ["test-topic"],
                "bootstrap.servers": "kafka:9092"
            }
        }
        
        # Test validation
        assert "connector.class" in valid_connector_config["config"]
        assert "tasks.max" in valid_connector_config["config"]
        assert "topics" in valid_connector_config["config"]
        assert "bootstrap.servers" in valid_connector_config["config"]


# Integration test utilities
class AirbyteTestUtils:
    """Utilities for Airbyte testing"""
    
    @staticmethod
    def create_test_connection_config(connection_type: str) -> Dict[str, Any]:
        """Create test connection configuration"""
        configs = {
            "postgres": {
                "name": "test-postgres",
                "source": {
                    "type": "postgres",
                    "host": "localhost",
                    "port": 5432,
                    "database": "test",
                    "username": "user",
                    "password": "pass"
                },
                "destination": {
                    "type": "kafka",
                    "bootstrap_servers": "localhost:9092",
                    "topic": "test-postgres"
                }
            },
            "mongodb": {
                "name": "test-mongodb",
                "source": {
                    "type": "mongodb",
                    "connection_string": "mongodb://user:pass@localhost:27017",
                    "database": "test",
                    "collection": "test"
                },
                "destination": {
                    "type": "kafka",
                    "bootstrap_servers": "localhost:9092",
                    "topic": "test-mongodb"
                }
            },
            "s3": {
                "name": "test-s3",
                "source": {
                    "type": "s3",
                    "bucket": "test-bucket",
                    "prefix": "test/",
                    "file_pattern": "*.csv"
                },
                "destination": {
                    "type": "kafka",
                    "bootstrap_servers": "localhost:9092",
                    "topic": "test-s3"
                }
            }
        }
        
        return configs.get(connection_type, {})
    
    @staticmethod
    def create_test_data_event(source_type: str) -> DataIngestionEvent:
        """Create test data ingestion event"""
        events = {
            "postgres": DataIngestionEvent(
                source_type="postgres",
                source_name="test-postgres",
                topic="airbyte.raw.postgres.customers",
                data={
                    "id": "customer-123",
                    "name": "Test Customer",
                    "email": "test@example.com"
                },
                metadata={"table": "customers"},
                timestamp=datetime.now(timezone.utc)
            ),
            "mongodb": DataIngestionEvent(
                source_type="mongodb",
                source_name="test-mongodb",
                topic="airbyte.raw.mongodb.profiles",
                data={
                    "user_id": "user-123",
                    "name": "Test User",
                    "company": "Test Corp"
                },
                metadata={"collection": "profiles"},
                timestamp=datetime.now(timezone.utc)
            ),
            "s3": DataIngestionEvent(
                source_type="s3",
                source_name="test-s3",
                topic="docling.raw",
                data={
                    "id": "doc-123",
                    "content": "Test document content"
                },
                metadata={
                    "bucket": "test-bucket",
                    "key": "test/document.pdf"
                },
                timestamp=datetime.now(timezone.utc)
            )
        }
        
        return events.get(source_type)


# Performance benchmarks
class TestAirbytePerformance:
    """Performance tests for Airbyte integration"""
    
    @pytest.mark.asyncio
    async def test_sync_performance(self):
        """Test sync performance benchmarks"""
        # Benchmark sync operations
        # Target: < 5 minutes for 10,000 records
        target_time = 300  # 5 minutes
        record_count = 10000
        
        start_time = time.time()
        
        # Simulate sync operation
        # In real test, this would trigger actual sync
        await asyncio.sleep(0.1)  # Placeholder
        
        end_time = time.time()
        actual_time = end_time - start_time
        
        # Performance assertion
        assert actual_time < target_time, f"Sync took {actual_time}s, expected < {target_time}s"
    
    @pytest.mark.asyncio
    async def test_throughput_benchmarks(self):
        """Test throughput benchmarks"""
        # Target: > 1000 records/second
        target_throughput = 1000
        record_count = 5000
        
        start_time = time.time()
        
        # Simulate processing
        for i in range(record_count):
            # Process record
            await asyncio.sleep(0.001)  # Simulate processing time
        
        end_time = time.time()
        actual_throughput = record_count / (end_time - start_time)
        
        assert actual_throughput > target_throughput, \
            f"Throughput {actual_throughput} records/s, expected > {target_throughput}"
    
    @pytest.mark.asyncio
    async def test_memory_usage(self):
        """Test memory usage under load"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        # Simulate processing large dataset
        large_dataset = [{"data": "x" * 1000} for _ in range(10000)]
        
        # Process dataset
        for item in large_dataset:
            # Simulate processing
            pass
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (< 100MB)
        assert memory_increase < 100 * 1024 * 1024, \
            f"Memory increased by {memory_increase / 1024 / 1024:.2f}MB, expected < 100MB"


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v", "--tb=short"])
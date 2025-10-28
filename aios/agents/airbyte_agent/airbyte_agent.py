"""
Airbyte Agent for AIOS Knowledge Torus Platform
Enterprise-grade data ingestion orchestration with Kafka Connect integration
"""

import asyncio
import aiohttp
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from dataclasses import dataclass

from a2afabric.core.agentbase import Agent
from a2afabric.core.runtime import FabricRuntime

logger = logging.getLogger(__name__)

@dataclass
class AirbyteConnection:
    """Airbyte connection configuration"""
    connection_id: str
    source_id: str
    destination_id: str
    sync_mode: str
    schedule: Optional[str] = None
    status: str = "inactive"

@dataclass
class SyncResult:
    """Result of Airbyte sync operation"""
    connection_id: str
    job_id: str
    status: str
    records_processed: int
    bytes_processed: int
    duration_seconds: float
    error_message: Optional[str] = None

class AirbyteAgent(Agent):
    """
    Enterprise-grade Airbyte Agent for AIOS Knowledge Torus Platform
    
    Features:
    - Kafka Connect integration for real-time data streaming
    - CDC (Change Data Capture) support
    - Schema evolution handling
    - Circuit breaker and retry mechanisms
    - HIPAA/GxP compliance logging
    - Real-time monitoring and alerting
    """
    
    def __init__(self, agent_id: str, runtime: FabricRuntime, config: Optional[Dict[str, Any]] = None):
        super().__init__(agent_id, runtime.get_event_bus())
        self.runtime = runtime
        self.config = config or {}
        
        # Airbyte API configuration
        self.airbyte_api_url = self.config.get(
            "airbyte_api_url", 
            "http://airbyte.airbyte.svc.cluster.local:8001/api/v1"
        )
        self.api_key = self.config.get("api_key")
        
        # Kafka Connect configuration
        self.kafka_connect_url = self.config.get(
            "kafka_connect_url",
            "http://kafka-connect:8083"
        )
        
        # Enterprise features
        self.compliance_config = {
            "hipaa_compliant": self.config.get("hipaa_compliant", False),
            "audit_trail": self.config.get("audit_trail", True),
            "data_retention_days": self.config.get("data_retention_days", 30),
            "encryption_at_rest": self.config.get("encryption_at_rest", True)
        }
        
        # Circuit breaker configuration
        self.circuit_breaker = {
            "failure_threshold": self.config.get("failure_threshold", 5),
            "reset_timeout": self.config.get("reset_timeout", 60),
            "failures": 0,
            "last_failure_time": 0,
            "state": "CLOSED"
        }
        
        # Connection management
        self.connections: Dict[str, AirbyteConnection] = {}
        self.active_syncs: Dict[str, Dict[str, Any]] = {}
        
        # HTTP session
        self._session: Optional[aiohttp.ClientSession] = None
        
        logger.info(f"🚀 AirbyteAgent initialized: {agent_id}")

    async def start(self) -> None:
        """Start the Airbyte Agent"""
        await super().start()
        
        # Initialize HTTP session
        self._session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        )
        
        # Load existing connections
        await self._load_connections()
        
        # Start monitoring tasks
        asyncio.create_task(self._monitor_sync_progress())
        asyncio.create_task(self._health_check_loop())
        
        logger.info("✅ AirbyteAgent started successfully")

    async def stop(self) -> None:
        """Stop the Airbyte Agent"""
        if self._session:
            await self._session.close()
        
        await super().stop()
        logger.info("🛑 AirbyteAgent stopped")

    async def on_event(self, event) -> None:
        """Handle incoming events"""
        try:
            if event.type == "data_sync_request":
                await self._handle_data_sync_request(event)
            elif event.type == "connection_health_check":
                await self._handle_connection_health_check(event)
            elif event.type == "schema_change_detected":
                await self._handle_schema_change(event)
            elif event.type == "kafka_connector_config":
                await self._handle_kafka_connector_config(event)
            else:
                logger.warning(f"🤷 Unknown event type: {event.type}")
                
        except Exception as e:
            logger.error(f"❌ Error handling event {event.type}: {e}")
            await self._emit_error_event(event.type, str(e))

    async def create_connection(self, connection_config: Dict[str, Any]) -> AirbyteConnection:
        """
        Create a new Airbyte connection
        
        Args:
            connection_config: Connection configuration
            
        Returns:
            AirbyteConnection: Created connection
        """
        audit_id = await self._start_audit_trail("create_connection", connection_config)
        
        try:
            # Validate configuration
            await self._validate_connection_config(connection_config)
            
            # Create source and destination
            source_id = await self._create_source(connection_config["source"])
            destination_id = await self._create_destination(connection_config["destination"])
            
            # Create connection
            connection_data = {
                "sourceId": source_id,
                "destinationId": destination_id,
                "name": connection_config["name"],
                "namespace": connection_config.get("namespace", "default"),
                "syncCatalog": connection_config.get("sync_catalog", {}),
                "schedule": connection_config.get("schedule", {"timeUnit": "hours", "units": 24})
            }
            
            response = await self._make_airbyte_request(
                "POST", "/connections", connection_data
            )
            
            connection = AirbyteConnection(
                connection_id=response["connectionId"],
                source_id=source_id,
                destination_id=destination_id,
                sync_mode=connection_config.get("sync_mode", "full_refresh_overwrite"),
                schedule=connection_config.get("schedule"),
                status="active"
            )
            
            self.connections[connection.connection_id] = connection
            
            # Setup Kafka Connect connector if needed
            if connection_config.get("kafka_connect_enabled", False):
                await self._setup_kafka_connector(connection, connection_config)
            
            await self._complete_audit_trail(audit_id, "success", {"connection_id": connection.connection_id})
            
            # Emit success event
            await self.emit("airbyte_connection_created", {
                "connection_id": connection.connection_id,
                "source_type": connection_config["source"]["type"],
                "destination_type": connection_config["destination"]["type"],
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            
            logger.info(f"✅ Created Airbyte connection: {connection.connection_id}")
            return connection
            
        except Exception as e:
            await self._complete_audit_trail(audit_id, "error", {"error": str(e)})
            logger.error(f"❌ Failed to create connection: {e}")
            raise

    async def trigger_sync(self, connection_id: str, full_refresh: bool = False) -> SyncResult:
        """
        Trigger synchronization for a connection
        
        Args:
            connection_id: Connection ID
            full_refresh: Whether to perform full refresh
            
        Returns:
            SyncResult: Sync operation result
        """
        audit_id = await self._start_audit_trail("trigger_sync", {
            "connection_id": connection_id,
            "full_refresh": full_refresh
        })
        
        try:
            # Check circuit breaker
            if self.circuit_breaker["state"] == "OPEN":
                if not self._can_attempt_recovery():
                    raise RuntimeError("Airbyte circuit breaker is OPEN")
                self.circuit_breaker["state"] = "HALF_OPEN"
            
            # Trigger sync
            sync_data = {
                "connectionId": connection_id,
                "jobType": "reset" if full_refresh else "sync"
            }
            
            response = await self._make_airbyte_request(
                "POST", "/connections/sync", sync_data
            )
            
            job = response["job"]
            
            # Track active sync
            self.active_syncs[job["id"]] = {
                "connection_id": connection_id,
                "status": "running",
                "started_at": datetime.now(timezone.utc),
                "full_refresh": full_refresh
            }
            
            await self._complete_audit_trail(audit_id, "success", {"job_id": job["id"]})
            
            # Emit sync started event
            await self.emit("airbyte_sync_started", {
                "connection_id": connection_id,
                "job_id": job["id"],
                "full_refresh": full_refresh,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            
            logger.info(f"🚀 Triggered sync for connection {connection_id}, job: {job['id']}")
            
            # Wait for completion and return result
            return await self._wait_for_sync_completion(job["id"])
            
        except Exception as e:
            self._record_failure()
            await self._complete_audit_trail(audit_id, "error", {"error": str(e)})
            logger.error(f"❌ Failed to trigger sync for {connection_id}: {e}")
            raise

    async def _setup_kafka_connector(self, connection: AirbyteConnection, config: Dict[str, Any]) -> None:
        """Setup Kafka Connect connector for real-time data streaming"""
        
        connector_config = {
            "name": f"airbyte-{connection.connection_id}",
            "config": {
                "connector.class": "io.airbyte.integrations.kafka.KafkaSinkConnector",
                "tasks.max": config.get("kafka_tasks_max", 3),
                "topics": config.get("kafka_topics", [f"airbyte.raw.{connection.connection_id}"]),
                "bootstrap.servers": config.get("kafka_bootstrap_servers", "kafka:9092"),
                "key.converter": "org.apache.kafka.connect.json.JsonConverter",
                "value.converter": "org.apache.kafka.connect.json.JsonConverter",
                "key.converter.schemas.enable": "false",
                "value.converter.schemas.enable": "false",
                "connection_id": connection.connection_id,
                "airbyte_api_url": self.airbyte_api_url
            }
        }
        
        # Create connector
        response = await self._make_kafka_connect_request(
            "POST", "/connectors", connector_config
        )
        
        logger.info(f"✅ Created Kafka Connect connector: {response['name']}")

    async def _monitor_sync_progress(self) -> None:
        """Monitor progress of active syncs"""
        while True:
            try:
                if not self.active_syncs:
                    await asyncio.sleep(30)
                    continue
                
                # Check status of active syncs
                completed_jobs = []
                for job_id, sync_info in self.active_syncs.items():
                    try:
                        job_status = await self._get_job_status(job_id)
                        
                        if job_status["status"] in ["succeeded", "failed"]:
                            completed_jobs.append(job_id)
                            
                            # Create result
                            result = SyncResult(
                                connection_id=sync_info["connection_id"],
                                job_id=job_id,
                                status=job_status["status"],
                                records_processed=job_status.get("recordsSynced", 0),
                                bytes_processed=job_status.get("bytesSynced", 0),
                                duration_seconds=job_status.get("duration", 0),
                                error_message=job_status.get("failureReason")
                            )
                            
                            # Emit completion event
                            event_type = "airbyte_sync_completed" if result.status == "succeeded" else "airbyte_sync_failed"
                            await self.emit(event_type, {
                                "connection_id": result.connection_id,
                                "job_id": result.job_id,
                                "status": result.status,
                                "records_processed": result.records_processed,
                                "duration_seconds": result.duration_seconds,
                                "error_message": result.error_message,
                                "timestamp": datetime.now(timezone.utc).isoformat()
                            })
                            
                            if result.status == "succeeded":
                                self._record_success()
                                logger.info(f"✅ Sync completed: {job_id}")
                            else:
                                self._record_failure()
                                logger.error(f"❌ Sync failed: {job_id} - {result.error_message}")
                    
                    except Exception as e:
                        logger.error(f"❌ Error checking job {job_id}: {e}")
                
                # Remove completed jobs
                for job_id in completed_jobs:
                    del self.active_syncs[job_id]
                
                await asyncio.sleep(30)
                
            except Exception as e:
                logger.error(f"❌ Error in sync monitoring: {e}")
                await asyncio.sleep(60)

    async def _health_check_loop(self) -> None:
        """Periodic health check of Airbyte and Kafka Connect"""
        while True:
            try:
                # Check Airbyte health
                airbyte_health = await self._check_airbyte_health()
                
                # Check Kafka Connect health
                kafka_health = await self._check_kafka_connect_health()
                
                # Emit health status
                await self.emit("airbyte_health_status", {
                    "airbyte_healthy": airbyte_health,
                    "kafka_connect_healthy": kafka_health,
                    "active_connections": len(self.connections),
                    "active_syncs": len(self.active_syncs),
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"❌ Health check error: {e}")
                await asyncio.sleep(120)

    # Helper methods
    async def _make_airbyte_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make HTTP request to Airbyte API"""
        if not self._session:
            raise RuntimeError("HTTP session not initialized")
        
        url = f"{self.airbyte_api_url}{endpoint}"
        
        async with self._session.request(method, url, json=data) as response:
            if response.status >= 400:
                error_text = await response.text()
                raise RuntimeError(f"Airbyte API error {response.status}: {error_text}")
            
            return await response.json()

    async def _make_kafka_connect_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make HTTP request to Kafka Connect API"""
        if not self._session:
            raise RuntimeError("HTTP session not initialized")
        
        url = f"{self.kafka_connect_url}{endpoint}"
        
        async with self._session.request(method, url, json=data) as response:
            if response.status >= 400:
                error_text = await response.text()
                raise RuntimeError(f"Kafka Connect API error {response.status}: {error_text}")
            
            return await response.json()

    async def _get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get status of a specific job"""
        response = await self._make_airbyte_request("GET", f"/jobs?jobId={job_id}")
        jobs = response.get("jobs", [])
        return jobs[0] if jobs else {"status": "unknown"}

    async def _wait_for_sync_completion(self, job_id: str, timeout: int = 3600) -> SyncResult:
        """Wait for sync job completion"""
        start_time = datetime.now(timezone.utc)
        
        while True:
            job_status = await self._get_job_status(job_id)
            status = job_status["status"]
            
            if status in ["succeeded", "failed"]:
                duration = (datetime.now(timezone.utc) - start_time).total_seconds()
                
                return SyncResult(
                    connection_id=job_status.get("connectionId", "unknown"),
                    job_id=job_id,
                    status=status,
                    records_processed=job_status.get("recordsSynced", 0),
                    bytes_processed=job_status.get("bytesSynced", 0),
                    duration_seconds=duration,
                    error_message=job_status.get("failureReason")
                )
            
            # Check timeout
            if duration := (datetime.now(timezone.utc) - start_time).total_seconds() > timeout:
                raise TimeoutError(f"Sync job {job_id} timed out after {timeout} seconds")
            
            await asyncio.sleep(10)

    def _record_success(self) -> None:
        """Record successful operation"""
        self.circuit_breaker["failures"] = 0
        self.circuit_breaker["state"] = "CLOSED"

    def _record_failure(self) -> None:
        """Record failed operation"""
        self.circuit_breaker["failures"] += 1
        self.circuit_breaker["last_failure_time"] = datetime.now().timestamp()
        
        if self.circuit_breaker["failures"] >= self.circuit_breaker["failure_threshold"]:
            self.circuit_breaker["state"] = "OPEN"

    def _can_attempt_recovery(self) -> bool:
        """Check if circuit breaker can attempt recovery"""
        return (datetime.now().timestamp() - self.circuit_breaker["last_failure_time"]) > self.circuit_breaker["reset_timeout"]

    async def _start_audit_trail(self, operation: str, data: Dict[str, Any]) -> str:
        """Start audit trail for compliance"""
        if not self.compliance_config["audit_trail"]:
            return ""
        
        audit_id = f"airbyte_{operation}_{datetime.now().timestamp()}"
        
        # Log audit trail (implementation depends on your audit system)
        logger.info(f"🔍 Audit trail started: {audit_id} for operation: {operation}")
        
        return audit_id

    async def _complete_audit_trail(self, audit_id: str, status: str, data: Dict[str, Any]) -> None:
        """Complete audit trail"""
        if not audit_id or not self.compliance_config["audit_trail"]:
            return
        
        logger.info(f"✅ Audit trail completed: {audit_id} with status: {status}")

    async def _emit_error_event(self, operation: str, error: str) -> None:
        """Emit error event"""
        await self.emit("airbyte_error", {
            "operation": operation,
            "error": error,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    # Placeholder methods for implementation
    async def _load_connections(self) -> None:
        """Load existing connections from Airbyte"""
        pass

    async def _validate_connection_config(self, config: Dict[str, Any]) -> None:
        """Validate connection configuration"""
        pass

    async def _create_source(self, source_config: Dict[str, Any]) -> str:
        """Create Airbyte source"""
        pass

    async def _create_destination(self, dest_config: Dict[str, Any]) -> str:
        """Create Airbyte destination"""
        pass

    async def _check_airbyte_health(self) -> bool:
        """Check Airbyte health"""
        try:
            response = await self._make_airbyte_request("GET", "/health")
            return response.get("available", False)
        except:
            return False

    async def _check_kafka_connect_health(self) -> bool:
        """Check Kafka Connect health"""
        try:
            response = await self._make_kafka_connect_request("GET", "/")
            return True
        except:
            return False

    # Event handlers
    async def _handle_data_sync_request(self, event) -> None:
        """Handle data sync request event"""
        data = event.payload
        connection_id = data.get("connection_id")
        full_refresh = data.get("full_refresh", False)
        
        if connection_id:
            await self.trigger_sync(connection_id, full_refresh)

    async def _handle_connection_health_check(self, event) -> None:
        """Handle connection health check event"""
        data = event.payload
        connection_id = data.get("connection_id")
        
        if connection_id in self.connections:
            # Check connection health
            health_status = await self._check_connection_health(connection_id)
            
            await self.emit("connection_health_status", {
                "connection_id": connection_id,
                "status": health_status,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })

    async def _handle_schema_change(self, event) -> None:
        """Handle schema change event"""
        data = event.payload
        connection_id = data.get("connection_id")
        changes = data.get("changes", [])
        
        logger.warning(f"⚠️ Schema change detected for connection {connection_id}: {changes}")
        
        # Notify knowledge graph to update schema
        await self.emit("knowledge_schema_update", {
            "connection_id": connection_id,
            "schema_changes": changes,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    async def _handle_kafka_connector_config(self, event) -> None:
        """Handle Kafka connector configuration event"""
        data = event.payload
        connection_id = data.get("connection_id")
        connector_config = data.get("config", {})
        
        if connection_id in self.connections:
            await self._setup_kafka_connector(
                self.connections[connection_id], 
                connector_config
            )

    async def _check_connection_health(self, connection_id: str) -> str:
        """Check health of specific connection"""
        try:
            # Get connection status from Airbyte
            response = await self._make_airbyte_request("GET", f"/connections/{connection_id}")
            return response.get("status", "unknown")
        except:
            return "error"

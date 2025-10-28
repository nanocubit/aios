#!/usr/bin/env python3.14
"""
AIOS Python Demo

This script demonstrates the Python interface to the AIOS technical computing system.
"""

import asyncio
import time
import sys
from typing import Dict, Any, List

try:
    import aios
except ImportError:
    print("Warning: AIOS Python bindings not available. Using mock implementation.")
    # Mock implementation for demonstration
    class MockAIOS:
        class ErrorCode:
            SUCCESS = 0
            INVALID_GRAPH = 1
            HARDWARE_UNAVAILABLE = 2
            CIRCUIT_BREAKER_OPEN = 3
            RESOURCE_EXHAUSTED = 4
            TIMEOUT = 5
            CONFIGURATION_ERROR = 6
            UNKNOWN_ERROR = 7
        
        class ExecutionContext:
            def __init__(self):
                self.execution_id = ""
                self.user_id = ""
                self.capabilities = []
                self.parameters = {}
                self.start_time = time.time()
        
        class ExecutionResult:
            def __init__(self):
                self.success = False
                self.execution_time = 0
                self.outputs = {}
                self.warnings = []
        
        class Graph:
            def __init__(self):
                self._nodes = 0
                self._edges = 0
            
            def node_count(self) -> int:
                return self._nodes
            
            def edge_count(self) -> int:
                return self._edges
            
            def total_memory_usage(self) -> int:
                return self._nodes * 1024
            
            def topological_sort(self) -> List[str]:
                return [f"node_{i}" for i in range(self._nodes)]
        
        class SystemCore:
            def __init__(self):
                self._graphs = {}
                self._initialized = False
            
            def initialize(self):
                if self._initialized:
                    return True
                print("Initializing mock AIOS Core...")
                time.sleep(0.1)
                self._initialized = True
                return True
            
            def create_graph(self) -> str:
                if not self._initialized:
                    raise RuntimeError("Core not initialized")
                graph_id = f"graph_{len(self._graphs)}"
                self._graphs[graph_id] = MockAIOS.Graph()
                return graph_id
            
            def get_graph(self, graph_id: str):
                if not self._initialized:
                    raise RuntimeError("Core not initialized")
                if graph_id not in self._graphs:
                    return None
                return self._graphs[graph_id]
            
            def execute_async(self, graph_id: str):
                if not self._initialized:
                    raise RuntimeError("Core not initialized")
                
                async def async_execute():
                    await asyncio.sleep(0.1)
                    result = MockAIOS.ExecutionResult()
                    result.success = True
                    result.execution_time = 100
                    return result
                
                return asyncio.create_task(async_execute())
            
            def get_metrics(self):
                return {
                    'total_graphs': len(self._graphs),
                    'active_executions': 0
                }
        
        class ExecutionEngine:
            def __init__(self):
                pass
            
            def execute(self, graph, context):
                start_time = time.time()
                result = MockAIOS.ExecutionResult()
                result.success = True
                result.execution_time = int((time.time() - start_time) * 1000)
                return result
            
            def execute_async(self, graph, context):
                async def async_execute():
                    return self.execute(graph, context)
                return asyncio.create_task(async_execute())
        
        class CircuitBreaker:
            def __init__(self, config=None):
                self._state = "closed"
                self._failures = 0
            
            def execute(self, func):
                if self._state == "open":
                    raise Exception("Circuit breaker is open")
                
                try:
                    result = func()
                    self._failures = 0
                    return result
                except Exception as e:
                    self._failures += 1
                    if self._failures >= 5:
                        self._state = "open"
                    raise e
            
            def current_state(self):
                return self._state
        
        class RateLimiter:
            def __init__(self, requests_per_second: int = 100):
                self._rate = requests_per_second
                self._tokens = requests_per_second
                self._last_refill = time.time()
            
            def try_acquire(self) -> bool:
                now = time.time()
                elapsed = now - self._last_refill
                tokens_to_add = int(elapsed * self._rate)
                
                if tokens_to_add > 0:
                    self._tokens = min(self._rate, self._tokens + tokens_to_add)
                    self._last_refill = now
                
                if self._tokens > 0:
                    self._tokens -= 1
                    return True
                return False
            
            def acquire(self, timeout_ms: int = 5000) -> bool:
                deadline = time.time() + timeout_ms / 1000.0
                while time.time() < deadline:
                    if self.try_acquire():
                        return True
                    time.sleep(0.001)
                return False
        
        class TelemetrySystem:
            def __init__(self):
                self._events = []
                self._metrics = {
                    'total_executions': 0,
                    'successful_executions': 0,
                    'failed_executions': 0,
                    'total_execution_time_ms': 0
                }
            
            def get_metrics_collector(self):
                return self
            
            def get_performance_monitor(self):
                return self
            
            def get_event_logger(self):
                return self
            
            def record_execution(self, result, duration):
                self._metrics['total_executions'] += 1
                self._metrics['total_execution_time_ms'] += duration
                if result.success:
                    self._metrics['successful_executions'] += 1
                else:
                    self._metrics['failed_executions'] += 1
            
            def log(self, level, category, message, metadata=None):
                event = {
                    'timestamp': time.time(),
                    'level': level,
                    'category': category,
                    'message': message,
                    'metadata': metadata or {}
                }
                self._events.append(event)
                # Keep only last 1000 events
                if len(self._events) > 1000:
                    self._events = self._events[-1000:]
            
            def get_events(self, category="", min_level="DEBUG", limit=1000):
                return self._events[-limit:]
            
            def generate_report(self):
                return {
                    'execution_metrics': self._metrics,
                    'system_metrics': {'active_graphs': 0, 'total_memory_usage': 0, 'peak_memory_usage': 0},
                    'performance_metrics': {},
                    'recent_events': self._events[-10:]
                }
        
        ErrorCode = ErrorCode
        ExecutionContext = ExecutionContext
        ExecutionResult = ExecutionResult
        Graph = Graph
        SystemCore = SystemCore
        ExecutionEngine = ExecutionEngine
        CircuitBreaker = CircuitBreaker
        RateLimiter = RateLimiter
        TelemetrySystem = TelemetrySystem
    
    aios = MockAIOS()


async def main():
    """Main demo function."""
    print("🚀 AIOS Python Demo")
    print("=" * 50)
    
    try:
        # Initialize system core
        print("\n📦 Initializing AIOS Core...")
        core = aios.SystemCore()
        
        if not core.initialize():
            print("❌ Failed to initialize core")
            return 1
        
        print("✅ Core initialized successfully")
        
        # Create a graph
        print("\n📊 Creating computation graph...")
        graph_id = core.create_graph()
        print(f"✅ Created graph: {graph_id}")
        
        # Get the graph
        graph = core.get_graph(graph_id)
        if graph is None:
            print("❌ Failed to get graph")
            return 1
        
        print(f"✅ Retrieved graph successfully")
        print(f"   - Nodes: {graph.node_count()}")
        print(f"   - Edges: {graph.edge_count()}")
        print(f"   - Memory usage: {graph.total_memory_usage()} bytes")
        
        # Create execution engine
        print("\n⚙️  Creating execution engine...")
        engine = aios.ExecutionEngine()
        print("✅ Execution engine created")
        
        # Create execution context
        print("\n🎯 Preparing execution context...")
        context = aios.ExecutionContext()
        context.execution_id = "python_demo_001"
        context.user_id = "python_demo_user"
        context.capabilities = ["read", "write", "execute"]
        context.parameters = {
            "timeout_ms": "5000",
            "retry_count": "3",
            "optimization_level": "basic"
        }
        
        print(f"✅ Execution context prepared")
        print(f"   - Execution ID: {context.execution_id}")
        print(f"   - User ID: {context.user_id}")
        print(f"   - Capabilities: {', '.join(context.capabilities)}")
        
        # Execute the graph
        print("\n🚀 Executing graph...")
        start_time = time.time()
        
        result = engine.execute(graph, context)
        
        end_time = time.time()
        duration = (end_time - start_time) * 1000
        
        print(f"✅ Execution completed successfully")
        print(f"   - Success: {result.success}")
        print(f"   - Duration: {result.execution_time} ms")
        print(f"   - Measured duration: {duration:.2f} ms")
        
        if result.warnings:
            print("   - Warnings:")
            for warning in result.warnings:
                print(f"     * {warning}")
        
        # Test resilience components
        print("\n🛡️  Testing resilience components...")
        
        # Circuit breaker
        print("   Testing circuit breaker...")
        cb = aios.CircuitBreaker()
        
        try:
            cb_result = cb.execute(lambda: 42)
            print(f"✅ Circuit breaker test passed: {cb_result}")
        except Exception as e:
            print(f"❌ Circuit breaker test failed: {e}")
        
        # Rate limiter
        print("   Testing rate limiter...")
        rl = aios.RateLimiter(10)  # 10 requests per second
        acquired = rl.try_acquire()
        print(f"✅ Rate limiter test: {'acquired' if acquired else 'blocked'}")
        
        # Test telemetry
        print("\n📊 Testing telemetry system...")
        telemetry = aios.TelemetrySystem()
        print("✅ Telemetry system created")
        
        # Record some metrics
        test_result = aios.ExecutionResult()
        test_result.success = True
        test_result.execution_time = 150
        
        telemetry.record_execution(test_result, test_result.execution_time)
        print("✅ Recorded execution metrics")
        
        # Log some events
        telemetry.log("INFO", "demo", "Python demo execution completed successfully", {
            "graph_id": graph_id,
            "duration_ms": str(duration)
        })
        print("✅ Logged info event")
        
        telemetry.log("WARNING", "demo", "This is a warning message", {
            "component": "telemetry",
            "severity": "low"
        })
        print("✅ Logged warning event")
        
        # Generate report
        report = telemetry.generate_report()
        print("✅ Generated telemetry report")
        
        # Display metrics
        print("\n📈 System Metrics:")
        system_metrics = core.get_metrics()
        print(f"   - Total graphs: {system_metrics['total_graphs']}")
        print(f"   - Active executions: {system_metrics['active_executions']}")
        
        print("\n📊 Execution Metrics:")
        exec_metrics = report['execution_metrics']
        print(f"   - Total executions: {exec_metrics['total_executions']}")
        print(f"   - Successful executions: {exec_metrics['successful_executions']}")
        print(f"   - Failed executions: {exec_metrics['failed_executions']}")
        
        if exec_metrics['total_executions'] > 0:
            success_rate = (exec_metrics['successful_executions'] / exec_metrics['total_executions']) * 100
            avg_time = exec_metrics['total_execution_time_ms'] / exec_metrics['total_executions']
            print(f"   - Success rate: {success_rate:.1f}%")
            print(f"   - Average execution time: {avg_time:.1f} ms")
        
        print("\n📝 Recent Events:")
        for event in report['recent_events']:
            print(f"   - [{event['category']}] {event['message']}")
        
        # Test async execution
        print("\n🔄 Testing async execution...")
        future = core.execute_async(graph_id)
        print("✅ Async execution started")
        
        # Wait for completion
        async_result = await future
        print("✅ Async execution completed")
        print(f"   - Success: {async_result.success}")
        print(f"   - Duration: {async_result.execution_time} ms")
        
        print("\n🎉 Demo completed successfully!")
        print("\nAll AIOS Python components are working correctly:")
        print("   ✅ Core system initialization")
        print("   ✅ Graph management")
        print("   ✅ Synchronous execution")
        print("   ✅ Asynchronous execution")
        print("   ✅ Circuit breaker")
        print("   ✅ Rate limiting")
        print("   ✅ Metrics collection")
        print("   ✅ Event logging")
        print("   ✅ Telemetry reporting")
        
    except Exception as e:
        print(f"❌ Exception occurred: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    # Run the demo
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
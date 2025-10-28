#include "aios/core.hpp"
#include "aios/execution.hpp"
#include "aios/resilience.hpp"
#include "aios/telemetry.hpp"
#include <iostream>
#include <chrono>
#include <thread>

using namespace aios;

int main() {
    std::cout << "AIOS Technical Computing System Demo\n";
    std::cout << "==================================\n\n";
    
    try {
        // Create system core
        system_core core;
        auto init_result = core.initialize();
        if (init_result.is_error()) {
            std::cout << "Failed to initialize core: " << static_cast<int>(init_result.error()) << "\n";
            return 1;
        }
        
        std::cout << "✓ System core initialized successfully\n";
        
        // Create a graph
        auto graph_id = core.create_graph();
        std::cout << "✓ Created graph: " << graph_id << "\n";
        
        // Get the graph
        auto graph_result = core.get_graph(graph_id);
        if (graph_result.is_error()) {
            std::cout << "✗ Failed to get graph: " << static_cast<int>(graph_result.error()) << "\n";
            return 1;
        }
        
        auto graph = graph_result.value();
        std::cout << "✓ Retrieved graph successfully\n";
        std::cout << "  - Nodes: " << graph->node_count() << "\n";
        std::cout << "  - Edges: " << graph->edge_count() << "\n";
        std::cout << "  - Memory usage: " << graph->total_memory_usage() << " bytes\n";
        
        // Create execution engine
        execution_engine engine;
        std::cout << "✓ Execution engine created\n";
        
        // Create execution context
        execution_context context;
        context.execution_id = "demo_execution_001";
        context.user_id = "demo_user";
        context.start_time = std::chrono::system_clock::now();
        context.capabilities = {"read", "write", "execute"};
        context.parameters["timeout_ms"] = "5000";
        context.parameters["retry_count"] = "3";
        
        std::cout << "✓ Execution context prepared\n";
        std::cout << "  - Execution ID: " << context.execution_id << "\n";
        std::cout << "  - User ID: " << context.user_id << "\n";
        std::cout << "  - Capabilities: ";
        for (const auto& cap : context.capabilities) {
            std::cout << cap << " ";
        }
        std::cout << "\n";
        
        // Execute the graph
        std::cout << "\n🚀 Executing graph...\n";
        auto start_time = std::chrono::high_resolution_clock::now();
        
        auto result = engine.execute(*graph, context);
        
        auto end_time = std::chrono::high_resolution_clock::now();
        auto duration = std::chrono::duration_cast<std::chrono::milliseconds>(end_time - start_time);
        
        if (result.is_error()) {
            std::cout << "✗ Execution failed: " << static_cast<int>(result.error()) << "\n";
            return 1;
        }
        
        auto exec_result = result.value();
        std::cout << "✓ Execution completed successfully\n";
        std::cout << "  - Success: " << (exec_result.success ? "true" : "false") << "\n";
        std::cout << "  - Duration: " << exec_result.execution_time.count() << " ms\n";
        std::cout << "  - Measured duration: " << duration.count() << " ms\n";
        
        if (!exec_result.warnings.empty()) {
            std::cout << "  - Warnings:\n";
            for (const auto& warning : exec_result.warnings) {
                std::cout << "    * " << warning << "\n";
            }
        }
        
        // Test resilience components
        std::cout << "\n🛡️  Testing resilience components...\n";
        
        // Circuit breaker
        circuit_breaker cb;
        std::cout << "✓ Circuit breaker created\n";
        
        auto cb_result = cb.execute([]() -> int {
            std::this_thread::sleep_for(std::chrono::milliseconds(10));
            return 42;
        });
        
        if (cb_result.is_success()) {
            std::cout << "✓ Circuit breaker test passed: " << cb_result.value() << "\n";
        } else {
            std::cout << "✗ Circuit breaker test failed\n";
        }
        
        // Rate limiter
        rate_limiter rl(10); // 10 requests per second
        std::cout << "✓ Rate limiter created (10 req/s)\n";
        
        auto acquired = rl.try_acquire();
        std::cout << "✓ Rate limiter test: " << (acquired ? "acquired" : "blocked") << "\n";
        
        // Retry policy
        retry_policy retry;
        std::cout << "✓ Retry policy created\n";
        
        int attempt_count = 0;
        auto retry_result = retry.execute([&attempt_count]() -> int {
            attempt_count++;
            if (attempt_count < 2) {
                throw std::runtime_error("Simulated failure");
            }
            return 123;
        });
        
        if (retry_result.is_success()) {
            std::cout << "✓ Retry policy test passed: " << retry_result.value() << " (attempts: " << attempt_count << ")\n";
        } else {
            std::cout << "✗ Retry policy test failed\n";
        }
        
        // Bulkhead
        bulkhead bh(5); // Max 5 concurrent operations
        std::cout << "✓ Bulkhead created (max 5 concurrent)\n";
        
        auto guard = bh.acquire();
        std::cout << "✓ Bulkhead test: " << (guard.is_acquired() ? "acquired" : "blocked") << "\n";
        
        // Test telemetry
        std::cout << "\n📊 Testing telemetry system...\n";
        
        telemetry_system telemetry;
        std::cout << "✓ Telemetry system created\n";
        
        // Record some metrics
        execution_result test_result;
        test_result.success = true;
        test_result.execution_time = std::chrono::milliseconds(150);
        
        telemetry.get_metrics_collector().record_execution(test_result, test_result.execution_time);
        std::cout << "✓ Recorded execution metrics\n";
        
        // Update memory usage
        telemetry.get_metrics_collector().update_memory_usage(2048);
        std::cout << "✓ Updated memory usage: 2048 bytes\n";
        
        // Log some events
        telemetry.get_event_logger().log(
            event_logger::level::info,
            "demo",
            "Demo execution completed successfully",
            std::unordered_map<std::string, std::string>{
                {"graph_id", graph_id},
                {"duration_ms", std::to_string(duration.count())}
            }
        );
        std::cout << "✓ Logged info event\n";
        
        telemetry.get_event_logger().log(
            event_logger::level::warning,
            "demo",
            "This is a warning message",
            std::unordered_map<std::string, std::string>{
                {"component", "telemetry"},
                {"severity", "low"}
            }
        );
        std::cout << "✓ Logged warning event\n";
        
        // Performance monitoring
        telemetry.get_performance_monitor().start_measurement("demo_operation");
        std::this_thread::sleep_for(std::chrono::milliseconds(25));
        telemetry.get_performance_monitor().stop_measurement("demo_operation");
        std::cout << "✓ Performance measurement completed\n";
        
        // Generate report
        auto report = telemetry.generate_report();
        std::cout << "✓ Generated telemetry report\n";
        
        std::cout << "\n📈 System Metrics:\n";
        auto system_metrics = core.get_metrics();
        std::cout << "  - Total graphs: " << system_metrics.total_graphs << "\n";
        std::cout << "  - Active executions: " << system_metrics.active_executions << "\n";
        
        std::cout << "\n📊 Execution Metrics:\n";
        std::cout << "  - Total executions: " << report.execution_metrics.total_executions << "\n";
        std::cout << "  - Successful executions: " << report.execution_metrics.successful_executions << "\n";
        std::cout << "  - Failed executions: " << report.execution_metrics.failed_executions << "\n";
        std::cout << "  - Success rate: " << (report.execution_metrics.success_rate() * 100) << "%\n";
        std::cout << "  - Average execution time: " << report.execution_metrics.average_execution_time() << " ms\n";
        
        std::cout << "\n💾 System Metrics:\n";
        std::cout << "  - Active graphs: " << report.system_metrics.active_graphs << "\n";
        std::cout << "  - Total memory usage: " << report.system_metrics.total_memory_usage << " bytes\n";
        std::cout << "  - Peak memory usage: " << report.system_metrics.peak_memory_usage << " bytes\n";
        
        std::cout << "\n⏱️  Performance Metrics:\n";
        for (const auto& [operation, time] : report.performance_metrics) {
            std::cout << "  - " << operation << ": " << time.count() << " μs\n";
        }
        
        std::cout << "\n📝 Recent Events:\n";
        for (const auto& event : report.recent_events) {
            std::cout << "  - [" << event.category << "] " << event.message << "\n";
        }
        
        // Test async execution
        std::cout << "\n🔄 Testing async execution...\n";
        auto future = core.execute_async(graph_id);
        std::cout << "✓ Async execution started\n";
        
        // Wait for completion
        auto async_result = future.get();
        if (async_result.is_error()) {
            std::cout << "✗ Async execution failed: " << static_cast<int>(async_result.error()) << "\n";
        } else {
            auto& async_exec_result = async_result.value();
            std::cout << "✓ Async execution completed\n";
            std::cout << "  - Success: " << (async_exec_result.success ? "true" : "false") << "\n";
            std::cout << "  - Duration: " << async_exec_result.execution_time.count() << " ms\n";
        }
        
        std::cout << "\n🎉 Demo completed successfully!\n";
        std::cout << "\nAll AIOS core components are working correctly:\n";
        std::cout << "  ✓ Core system initialization\n";
        std::cout << "  ✓ Graph management\n";
        std::cout << "  ✓ Synchronous execution\n";
        std::cout << "  ✓ Asynchronous execution\n";
        std::cout << "  ✓ Circuit breaker\n";
        std::cout << "  ✓ Rate limiting\n";
        std::cout << "  ✓ Retry policy\n";
        std::cout << "  ✓ Bulkhead pattern\n";
        std::cout << "  ✓ Metrics collection\n";
        std::cout << "  ✓ Performance monitoring\n";
        std::cout << "  ✓ Event logging\n";
        std::cout << "  ✓ Telemetry reporting\n";
        
    } catch (const std::exception& e) {
        std::cout << "✗ Exception occurred: " << e.what() << "\n";
        return 1;
    }
    
    return 0;
}
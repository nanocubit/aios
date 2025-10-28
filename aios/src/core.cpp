#include "aios/core.hpp"
#include "aios/execution.hpp"
#include "aios/resilience.hpp"
#include "aios/telemetry.hpp"
#include <iostream>
#include <fstream>
#include <sstream>

namespace aios {

// Implementation of basic node class for testing
class basic_node : public node {
public:
    basic_node(std::string id, size_t memory_usage = 1024) 
        : node(std::move(id)), memory_usage_(memory_usage) {}
    
    size_t memory_usage() const override {
        return memory_usage_;
    }

private:
    size_t memory_usage_;
};

// Implementation of basic edge class for testing
class basic_edge : public edge {
public:
    basic_edge(std::string id, std::string source, std::string target)
        : edge(std::move(id), std::move(source), std::move(target)) {}
};

// Factory functions for creating nodes and edges
std::unique_ptr<node> create_node(const std::string& id, size_t memory_usage = 1024) {
    return std::make_unique<basic_node>(id, memory_usage);
}

std::unique_ptr<edge> create_edge(const std::string& id, const std::string& source, const std::string& target) {
    return std::make_unique<basic_edge>(id, source, target);
}

// Enhanced system_core implementation
class enhanced_system_core : public system_core {
public:
    enhanced_system_core() : system_core() {
        telemetry_ = std::make_unique<telemetry_system>();
        execution_engine_ = std::make_unique<execution_engine>();
        streaming_engine_ = std::make_unique<streaming_engine>();
        
        // Initialize resilience components
        circuit_breaker_ = std::make_unique<circuit_breaker>();
        rate_limiter_ = std::make_unique<rate_limiter>(100); // 100 requests per second
        retry_policy_ = std::make_unique<retry_policy>();
        bulkhead_ = std::make_unique<bulkhead>(10); // Max 10 concurrent operations
    }
    
    result<void> initialize() {
        auto base_result = system_core::initialize();
        if (base_result.is_error()) {
            return base_result;
        }
        
        // Initialize telemetry
        telemetry_->get_event_logger().log(
            event_logger::level::info,
            "system",
            "Enhanced AIOS Core initialized"
        );
        
        return result<void>::success();
    }
    
    result<execution_result> execute_graph(const std::string& graph_id, const execution_context& context) {
        MEASURE_PERFORMANCE(*telemetry_, "graph_execution");
        
        auto graph_result = get_graph(graph_id);
        if (graph_result.is_error()) {
            return result<execution_result>::error(graph_result.error());
        }
        
        // Use circuit breaker for execution
        return circuit_breaker_->execute([this, graph_id, &graph_result, &context]() -> execution_result {
            // Use rate limiter
            if (!rate_limiter_->acquire(std::chrono::milliseconds(5000))) {
                throw std::runtime_error("Rate limit exceeded");
            }
            
            // Use bulkhead for concurrent control
            auto guard = bulkhead_->acquire();
            if (!guard.is_acquired()) {
                throw std::runtime_error("Bulkhead limit exceeded");
            }
            
            // Execute directly (simplified for now)
            auto exec_result = execution_engine_->execute(*graph_result.value(), context);
            
            if (exec_result.is_error()) {
                throw std::runtime_error("Execution failed");
            }
            
            auto& result = exec_result.value();
            
            // Record metrics
            telemetry_->get_metrics_collector().record_execution(
                result,
                result.execution_time
            );
            
            // Log execution
            telemetry_->get_event_logger().log(
                result.success ? event_logger::level::info : event_logger::level::warning,
                "execution",
                "Graph execution completed",
                {
                    {"success", result.success ? "true" : "false"},
                    {"duration_ms", std::to_string(result.execution_time.count())}
                }
            );
            
            return result;
        });
    }
    
    result<std::vector<execution_result>> execute_streaming(
        const std::string& graph_id, 
        const execution_context& context,
        const streaming_engine::streaming_config& config
    ) {
        MEASURE_PERFORMANCE(*telemetry_, "streaming_execution");
        
        auto graph_result = get_graph(graph_id);
        if (graph_result.is_error()) {
            return result<std::vector<execution_result>>::error(graph_result.error());
        }
        
        auto stream_result = streaming_engine_->execute_streaming(*graph_result.value(), context, config);
        if (stream_result.is_error()) {
            return stream_result;
        }
        
        auto results = stream_result.value();
        
        // Record metrics for each partition
        for (const auto& result : results) {
            telemetry_->get_metrics_collector().record_execution(result, result.execution_time);
        }
        
        return result<std::vector<execution_result>>::success(std::move(results));
    }
    
    telemetry_system& get_telemetry() { return *telemetry_; }
    const telemetry_system& get_telemetry() const { return *telemetry_; }

private:
    std::unique_ptr<telemetry_system> telemetry_;
    std::unique_ptr<execution_engine> execution_engine_;
    std::unique_ptr<streaming_engine> streaming_engine_;
    
    std::unique_ptr<circuit_breaker> circuit_breaker_;
    std::unique_ptr<rate_limiter> rate_limiter_;
    std::unique_ptr<retry_policy> retry_policy_;
    std::unique_ptr<bulkhead> bulkhead_;
};

// Factory function for enhanced core
result<std::unique_ptr<enhanced_system_core>> create_enhanced_core() {
    try {
        auto core = std::make_unique<enhanced_system_core>();
        auto init_result = core->initialize();
        if (init_result.is_error()) {
            return result<std::unique_ptr<enhanced_system_core>>::error(init_result.error());
        }
        
        return result<std::unique_ptr<enhanced_system_core>>::success(std::move(core));
    } catch (const std::exception& e) {
        return result<std::unique_ptr<enhanced_system_core>>::error(error_code::configuration_error);
    }
}

// Utility functions for error handling
std::string error_code_to_string(error_code code) {
    switch (code) {
        case error_code::success: return "success";
        case error_code::invalid_graph: return "invalid_graph";
        case error_code::hardware_unavailable: return "hardware_unavailable";
        case error_code::circuit_breaker_open: return "circuit_breaker_open";
        case error_code::resource_exhausted: return "resource_exhausted";
        case error_code::timeout: return "timeout";
        case error_code::configuration_error: return "configuration_error";
        case error_code::unknown_error: return "unknown_error";
        default: return "unknown";
    }
}

// Demo function to showcase the system
void run_demo() {
    std::cout << "AIOS Technical Computing System Demo\n";
    std::cout << "==================================\n\n";
    
    // Create enhanced core
    auto core_result = create_enhanced_core();
    if (core_result.is_error()) {
        std::cout << "Failed to create core: " << error_code_to_string(core_result.error()) << "\n";
        return;
    }
    
    auto& core = *core_result.value();
    
    // Create a graph
    std::cout << "Creating computation graph...\n";
    auto graph_id = core.create_graph();
    std::cout << "Created graph with ID: " << graph_id << "\n";
    
    // Get the graph and add some nodes
    auto graph_result = core.get_graph(graph_id);
    if (graph_result.is_error()) {
        std::cout << "Failed to get graph: " << error_code_to_string(graph_result.error()) << "\n";
        return;
    }
    
    auto& graph = *graph_result.value();
    
    // Add nodes
    auto node1 = create_node("input", 512);
    auto node2 = create_node("process", 2048);
    auto node3 = create_node("output", 1024);
    
    graph.add_node(std::move(node1));
    graph.add_node(std::move(node2));
    graph.add_node(std::move(node3));
    
    // Add edges
    graph.add_edge(create_edge("e1", "input", "process"));
    graph.add_edge(create_edge("e2", "process", "output"));
    
    std::cout << "Added 3 nodes and 2 edges to the graph\n";
    std::cout << "Graph memory usage: " << graph.total_memory_usage() << " bytes\n";
    
    // Execute the graph
    std::cout << "\nExecuting graph...\n";
    execution_context context;
    context.execution_id = "demo_execution";
    context.user_id = "demo_user";
    context.start_time = std::chrono::system_clock::now();
    
    auto exec_result = core.execute_graph(graph_id, context);
    if (exec_result.is_error()) {
        std::cout << "Execution failed: " << error_code_to_string(exec_result.error()) << "\n";
        return;
    }
    
    auto& result = exec_result.value();
    std::cout << "Execution " << (result.success ? "succeeded" : "failed") << "\n";
    std::cout << "Execution time: " << result.execution_time.count() << " ms\n";
    
    // Show metrics
    std::cout << "\nSystem Metrics:\n";
    auto metrics = core.get_metrics();
    std::cout << "Total graphs: " << metrics.total_graphs << "\n";
    std::cout << "Active executions: " << metrics.active_executions << "\n";
    
    // Show telemetry
    auto& telemetry = core.get_telemetry();
    auto exec_metrics = telemetry.get_metrics_collector().get_execution_metrics();
    std::cout << "Total executions: " << exec_metrics.total_executions << "\n";
    std::cout << "Success rate: " << (exec_metrics.success_rate() * 100) << "%\n";
    std::cout << "Average execution time: " << exec_metrics.average_execution_time() << " ms\n";
    
    // Show recent events
    auto recent_events = telemetry.get_event_logger().get_events("", event_logger::level::info, 5);
    std::cout << "\nRecent Events:\n";
    for (const auto& event : recent_events) {
        std::cout << "- [" << event.category << "] " << event.message << "\n";
    }
    
    std::cout << "\nDemo completed successfully!\n";
}

} // namespace aios
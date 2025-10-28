#include "aios/core.hpp"
#include "aios/execution.hpp"
#include "aios/resilience.hpp"
#include "aios/telemetry.hpp"
#include <cassert>
#include <iostream>
#include <chrono>
#include <thread>

using namespace aios;

// Test utilities
class TestRunner {
public:
    static void run_test(const std::string& test_name, std::function<void()> test_func) {
        std::cout << "Running test: " << test_name << "... ";
        
        try {
            test_func();
            std::cout << "✅ PASSED\n";
            passed_tests_++;
        } catch (const std::exception& e) {
            std::cout << "❌ FAILED: " << e.what() << "\n";
            failed_tests_++;
        } catch (...) {
            std::cout << "❌ FAILED: Unknown exception\n";
            failed_tests_++;
        }
        
        total_tests_++;
    }
    
    static void print_summary() {
        std::cout << "\n" << std::string(50, '=') << "\n";
        std::cout << "Test Summary:\n";
        std::cout << "  Total tests: " << total_tests_ << "\n";
        std::cout << "  Passed: " << passed_tests_ << "\n";
        std::cout << "  Failed: " << failed_tests_ << "\n";
        std::cout << "  Success rate: " << (total_tests_ > 0 ? (passed_tests_ * 100 / total_tests_) : 0) << "%\n";
        std::cout << std::string(50, '=') << "\n";
    }
    
    static bool all_passed() {
        return failed_tests_ == 0;
    }

private:
    static int total_tests_;
    static int passed_tests_;
    static int failed_tests_;
};

int TestRunner::total_tests_ = 0;
int TestRunner::passed_tests_ = 0;
int TestRunner::failed_tests_ = 0;

// Mock node implementation for testing
class test_node : public node {
public:
    test_node(std::string id, size_t memory_usage = 1024) 
        : node(std::move(id)), memory_usage_(memory_usage) {}
    
    size_t memory_usage() const override {
        return memory_usage_;
    }

private:
    size_t memory_usage_;
};

// Mock edge implementation for testing
class test_edge : public edge {
public:
    test_edge(std::string id, std::string source, std::string target)
        : edge(std::move(id), std::move(source), std::move(target)) {}
};

// Test functions
void test_result_creation() {
    auto success_result = result<int>::success(42);
    assert(success_result.is_success());
    assert(!success_result.is_error());
    assert(success_result.value() == 42);
    
    auto error_result = result<int>::error(error_code::invalid_graph);
    assert(!error_result.is_success());
    assert(error_result.is_error());
    assert(error_result.error() == error_code::invalid_graph);
}

void test_graph_operations() {
    graph g;
    
    // Test empty graph
    assert(g.node_count() == 0);
    assert(g.edge_count() == 0);
    assert(g.total_memory_usage() == 0);
    
    // Add nodes
    auto node1 = std::make_unique<test_node>("node1", 512);
    auto node2 = std::make_unique<test_node>("node2", 1024);
    auto node3 = std::make_unique<test_node>("node3", 2048);
    
    g.add_node(std::move(node1));
    g.add_node(std::move(node2));
    g.add_node(std::move(node3));
    
    assert(g.node_count() == 3);
    assert(g.total_memory_usage() == 512 + 1024 + 2048);
    
    // Add edges
    auto edge1 = std::make_unique<test_edge>("edge1", "node1", "node2");
    auto edge2 = std::make_unique<test_edge>("edge2", "node2", "node3");
    
    g.add_edge(std::move(edge1));
    g.add_edge(std::move(edge2));
    
    assert(g.edge_count() == 2);
    
    // Test topological sort
    auto sorted = g.topological_sort();
    assert(sorted.size() == 3);
    
    // Check that node1 comes before node2, and node2 comes before node3
    auto node1_pos = std::find(sorted.begin(), sorted.end(), "node1");
    auto node2_pos = std::find(sorted.begin(), sorted.end(), "node2");
    auto node3_pos = std::find(sorted.begin(), sorted.end(), "node3");
    
    assert(node1_pos != sorted.end());
    assert(node2_pos != sorted.end());
    assert(node3_pos != sorted.end());
    assert(node1_pos < node2_pos);
    assert(node2_pos < node3_pos);
}

void test_system_core() {
    system_core core;
    
    // Test initialization
    auto init_result = core.initialize();
    assert(init_result.is_success());
    
    // Test graph creation
    auto graph_id = core.create_graph();
    assert(!graph_id.empty());
    
    // Test graph retrieval
    auto graph_result = core.get_graph(graph_id);
    assert(graph_result.is_success());
    
    auto graph = graph_result.value();
    assert(graph != nullptr);
    
    // Test metrics
    auto metrics = core.get_metrics();
    assert(metrics.total_graphs == 1);
    assert(metrics.active_executions == 0);
    
    // Note: destroy_graph not implemented in base system_core
    // metrics = core.get_metrics();
    // assert(metrics.total_graphs == 0);
}

void test_execution_engine() {
    system_core core;
    core.initialize();
    
    auto graph_id = core.create_graph();
    auto graph_result = core.get_graph(graph_id);
    auto graph = graph_result.value();
    
    // Add some nodes to the graph
    graph->add_node(std::make_unique<test_node>("input", 512));
    graph->add_node(std::make_unique<test_node>("process", 1024));
    graph->add_node(std::make_unique<test_node>("output", 256));
    
    execution_engine engine;
    execution_context context;
    context.execution_id = "test_execution";
    context.user_id = "test_user";
    context.start_time = std::chrono::system_clock::now();
    
    // Test synchronous execution
    auto result = engine.execute(*graph, context);
    assert(result.is_success());
    
    auto exec_result = result.value();
    assert(exec_result.success);
    assert(exec_result.execution_time.count() >= 0);
    
    // Test asynchronous execution
    auto future = engine.execute_async(*graph, context);
    auto async_result = future.get();
    assert(async_result.is_success());
    
    auto async_exec_result = async_result.value();
    assert(async_exec_result.success);
    assert(async_exec_result.execution_time.count() >= 0);
}

void test_circuit_breaker() {
    circuit_breaker cb;
    
    // Test initial state
    assert(cb.current_state() == circuit_breaker::state::closed);
    
    // Test successful execution
    auto result = cb.execute([]() -> int {
        return 42;
    });
    assert(result.is_success());
    assert(result.value() == 42);
    assert(cb.current_state() == circuit_breaker::state::closed);
    
    // Test failure handling
    int failure_count = 0;
    for (int i = 0; i < 10; ++i) {
        auto fail_result = cb.execute([&failure_count]() -> int {
            failure_count++;
            throw std::runtime_error("Simulated failure");
        });
        
        if (i < 4) { // Should still be closed for first 4 failures
            assert(!fail_result.is_success());
            assert(cb.current_state() == circuit_breaker::state::closed);
        } else { // Should open after 5 failures
            assert(!fail_result.is_success());
            assert(cb.current_state() == circuit_breaker::state::open);
        }
    }
}

void test_rate_limiter() {
    rate_limiter rl(10); // 10 requests per second
    
    // Test acquisition
    assert(rl.try_acquire()); // First should succeed
    assert(rl.try_acquire()); // Second should succeed
    assert(rl.try_acquire()); // Third should succeed
    
    // Test rate limiting (should be limited after exhausting tokens)
    bool acquired = false;
    for (int i = 0; i < 20; ++i) {
        if (rl.try_acquire()) {
            acquired = true;
            break;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(10));
    }
    
    // Should eventually acquire more tokens after refill
    assert(acquired);
}

void test_retry_policy() {
    retry_policy retry;
    
    // Test successful execution
    int attempt_count = 0;
    auto result = retry.execute([&attempt_count]() -> int {
        attempt_count++;
        return 123;
    });
    
    assert(result.is_success());
    assert(result.value() == 123);
    assert(attempt_count == 1);
    
    // Test retry on failure
    attempt_count = 0;
    auto retry_result = retry.execute([&attempt_count]() -> int {
        attempt_count++;
        if (attempt_count < 3) {
            throw std::runtime_error("Simulated failure");
        }
        return 456;
    });
    
    assert(retry_result.is_success());
    assert(retry_result.value() == 456);
    assert(attempt_count == 3);
}

void test_bulkhead() {
    bulkhead bh(2); // Max 2 concurrent operations
    
    // Test acquisition
    auto guard1 = bh.acquire();
    assert(guard1.is_acquired());
    
    auto guard2 = bh.acquire();
    assert(guard2.is_acquired());
    
    auto guard3 = bh.acquire();
    assert(!guard3.is_acquired()); // Should fail - limit reached
    
    // Test release on destruction
    guard2.~guard();
    std::this_thread::sleep_for(std::chrono::milliseconds(10));
    
    auto guard4 = bh.acquire();
    assert(guard4.is_acquired()); // Should succeed after release
}

void test_telemetry_system() {
    telemetry_system telemetry;
    
    // Test metrics collection
    execution_result result;
    result.success = true;
    result.execution_time = std::chrono::milliseconds(150);
    
    telemetry.get_metrics_collector().record_execution(result, result.execution_time);
    
    auto exec_metrics = telemetry.get_metrics_collector().get_execution_metrics();
    assert(exec_metrics.total_executions == 1);
    assert(exec_metrics.successful_executions == 1);
    assert(exec_metrics.failed_executions == 0);
    assert(exec_metrics.average_execution_time() == 150.0);
    assert(exec_metrics.success_rate() == 1.0);
    
    // Test memory usage tracking
    telemetry.get_metrics_collector().update_memory_usage(2048);
    
    auto sys_metrics = telemetry.get_metrics_collector().get_system_metrics();
    assert(sys_metrics.total_memory_usage == 2048);
    assert(sys_metrics.peak_memory_usage == 2048);
    
    // Test event logging
    telemetry.get_event_logger().log(
        event_logger::level::info,
        "test",
        "Test message",
        {{"key", "value"}}
    );
    
    auto events = telemetry.get_event_logger().get_events();
    assert(!events.empty());
    assert(events[0].category == "test");
    assert(events[0].message == "Test message");
    
    // Test performance monitoring
    telemetry.get_performance_monitor().start_measurement("test_operation");
    std::this_thread::sleep_for(std::chrono::milliseconds(25));
    telemetry.get_performance_monitor().stop_measurement("test_operation");
    
    auto avg_time = telemetry.get_performance_monitor().get_average_time("test_operation");
    assert(avg_time.count() >= 20000); // Should be at least 25ms in microseconds
}

void test_telemetry_report() {
    telemetry_system telemetry;
    
    // Add some test data
    execution_result result;
    result.success = true;
    result.execution_time = std::chrono::milliseconds(100);
    telemetry.get_metrics_collector().record_execution(result, result.execution_time);
    
    telemetry.get_event_logger().log(event_logger::level::info, "test", "Test event");
    
    telemetry.get_performance_monitor().start_measurement("test_op");
    std::this_thread::sleep_for(std::chrono::milliseconds(10));
    telemetry.get_performance_monitor().stop_measurement("test_op");
    
    // Generate report
    auto report = telemetry.generate_report();
    
    assert(report.execution_metrics.total_executions == 1);
    assert(report.execution_metrics.successful_executions == 1);
    assert(report.system_metrics.total_memory_usage == 0);
    assert(!report.performance_metrics.empty());
    assert(!report.recent_events.empty());
}

int main() {
    std::cout << "🧪 AIOS Core Test Suite\n";
    std::cout << std::string(50, '=') << "\n";
    
    // Run all tests
    TestRunner::run_test("Result Creation", test_result_creation);
    TestRunner::run_test("Graph Operations", test_graph_operations);
    TestRunner::run_test("System Core", test_system_core);
    TestRunner::run_test("Execution Engine", test_execution_engine);
    TestRunner::run_test("Circuit Breaker", test_circuit_breaker);
    TestRunner::run_test("Rate Limiter", test_rate_limiter);
    TestRunner::run_test("Retry Policy", test_retry_policy);
    TestRunner::run_test("Bulkhead", test_bulkhead);
    TestRunner::run_test("Telemetry System", test_telemetry_system);
    TestRunner::run_test("Telemetry Report", test_telemetry_report);
    
    // Print summary
    TestRunner::print_summary();
    
    return TestRunner::all_passed() ? 0 : 1;
}
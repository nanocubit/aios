#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <pybind11/chrono.h>
#include <pybind11/functional.h>

#include "aios/core.hpp"
#include "aios/execution.hpp"
#include "aios/resilience.hpp"
#include "aios/telemetry.hpp"

namespace py = pybind11;

PYBIND11_MODULE(aios, m) {
    m.doc() = "AIOS technical computing system";
    
    // Error code enum
    py::enum_<aios::error_code>(m, "ErrorCode")
        .value("SUCCESS", aios::error_code::success)
        .value("INVALID_GRAPH", aios::error_code::invalid_graph)
        .value("HARDWARE_UNAVAILABLE", aios::error_code::hardware_unavailable)
        .value("CIRCUIT_BREAKER_OPEN", aios::error_code::circuit_breaker_open)
        .value("RESOURCE_EXHAUSTED", aios::error_code::resource_exhausted)
        .value("TIMEOUT", aios::error_code::timeout)
        .value("CONFIGURATION_ERROR", aios::error_code::configuration_error)
        .value("UNKNOWN_ERROR", aios::error_code::unknown_error);
    
    // Core classes
    py::class_<aios::execution_context>(m, "ExecutionContext")
        .def(py::init<>())
        .def_readwrite("execution_id", &aios::execution_context::execution_id)
        .def_readwrite("user_id", &aios::execution_context::user_id)
        .def_readwrite("capabilities", &aios::execution_context::capabilities)
        .def_readwrite("parameters", &aios::execution_context::parameters)
        .def_readwrite("start_time", &aios::execution_context::start_time);
    
    py::class_<aios::execution_result>(m, "ExecutionResult")
        .def(py::init<>())
        .def_readwrite("success", &aios::execution_result::success)
        .def_readwrite("execution_time", &aios::execution_result::execution_time)
        .def_readwrite("outputs", &aios::execution_result::outputs)
        .def_readwrite("warnings", &aios::execution_result::warnings);
    
    py::class_<aios::graph>(m, "Graph")
        .def(py::init<>())
        .def("node_count", &aios::graph::node_count)
        .def("edge_count", &aios::graph::edge_count)
        .def("total_memory_usage", &aios::graph::total_memory_usage)
        .def("topological_sort", &aios::graph::topological_sort);
    
    py::class_<aios::system_core>(m, "SystemCore")
        .def(py::init<>())
        .def("initialize", &aios::system_core::initialize)
        .def("create_graph", &aios::system_core::create_graph)
        .def("get_graph", &aios::system_core::get_graph)
        .def("execute_async", &aios::system_core::execute_async)
        .def("get_metrics", &aios::system_core::get_metrics);
    
    // System metrics
    py::class_<aios::system_core::system_metrics>(m, "SystemMetrics")
        .def(py::init<>())
        .def_readwrite("total_graphs", &aios::system_core::system_metrics::total_graphs)
        .def_readwrite("active_executions", &aios::system_core::system_metrics::active_executions);
    
    // Execution engine
    py::class_<aios::execution_engine>(m, "ExecutionEngine")
        .def(py::init<>())
        .def("execute", &aios::execution_engine::execute)
        .def("execute_async", &aios::execution_engine::execute_async);
    
    // Streaming engine
    py::class_<aios::streaming_engine>(m, "StreamingEngine")
        .def(py::init<>());
    
    py::class_<aios::streaming_engine::streaming_config>(m, "StreamingConfig")
        .def(py::init<>())
        .def_readwrite("partition_size", &aios::streaming_engine::streaming_config::partition_size)
        .def_readwrite("buffer_size", &aios::streaming_engine::streaming_config::buffer_size)
        .def_readwrite("max_concurrent_partitions", &aios::streaming_engine::streaming_config::max_concurrent_partitions)
        .def_readwrite("timeout", &aios::streaming_engine::streaming_config::timeout);
    
    // Circuit breaker
    py::class_<aios::circuit_breaker>(m, "CircuitBreaker")
        .def(py::init<>())
        .def(py::init<const aios::circuit_breaker::config&>())
        .def("execute", [](const aios::circuit_breaker& self, py::function func) {
            return self.execute([&func]() -> py::object {
                return func();
            });
        })
        .def("current_state", &aios::circuit_breaker::current_state);
    
    py::class_<aios::circuit_breaker::config>(m, "CircuitBreakerConfig")
        .def(py::init<>())
        .def_readwrite("failure_threshold", &aios::circuit_breaker::config::failure_threshold)
        .def_readwrite("timeout", &aios::circuit_breaker::config::timeout)
        .def_readwrite("success_threshold", &aios::circuit_breaker::config::success_threshold);
    
    py::enum_<aios::circuit_breaker::state>(m, "CircuitBreakerState")
        .value("CLOSED", aios::circuit_breaker::state::closed)
        .value("OPEN", aios::circuit_breaker::state::open)
        .value("HALF_OPEN", aios::circuit_breaker::state::half_open);
    
    // Rate limiter
    py::class_<aios::rate_limiter>(m, "RateLimiter")
        .def(py::init<uint32_t>())
        .def("try_acquire", &aios::rate_limiter::try_acquire)
        .def("acquire", &aios::rate_limiter::acquire, py::arg("timeout") = std::chrono::milliseconds::max());
    
    // Retry policy
    py::class_<aios::retry_policy>(m, "RetryPolicy")
        .def(py::init<>())
        .def(py::init<const aios::retry_policy::config&>())
        .def("execute", [](const aios::retry_policy& self, py::function func) {
            return self.execute([&func]() -> py::object {
                return func();
            });
        });
    
    py::class_<aios::retry_policy::config>(m, "RetryPolicyConfig")
        .def(py::init<>())
        .def_readwrite("max_attempts", &aios::retry_policy::config::max_attempts)
        .def_readwrite("base_delay", &aios::retry_policy::config::base_delay)
        .def_readwrite("max_delay", &aios::retry_policy::config::max_delay)
        .def_readwrite("backoff_multiplier", &aios::retry_policy::config::backoff_multiplier);
    
    // Bulkhead
    py::class_<aios::bulkhead>(m, "Bulkhead")
        .def(py::init<uint32_t>(), py::arg("max_concurrent") = 10)
        .def("acquire", &aios::bulkhead::acquire);
    
    py::class_<aios::bulkhead::guard>(m, "BulkheadGuard")
        .def("is_acquired", &aios::bulkhead::guard::is_acquired);
    
    // Metrics collector
    py::class_<aios::metrics_collector>(m, "MetricsCollector")
        .def(py::init<>())
        .def("record_execution", &aios::metrics_collector::record_execution)
        .def("get_execution_metrics", &aios::metrics_collector::get_execution_metrics)
        .def("update_memory_usage", &aios::metrics_collector::update_memory_usage)
        .def("get_system_metrics", &aios::metrics_collector::get_system_metrics);
    
    py::class_<aios::metrics_collector::execution_metrics>(m, "ExecutionMetrics")
        .def(py::init<>())
        .def_readonly("total_executions", &aios::metrics_collector::execution_metrics::total_executions)
        .def_readonly("successful_executions", &aios::metrics_collector::execution_metrics::successful_executions)
        .def_readonly("failed_executions", &aios::metrics_collector::execution_metrics::failed_executions)
        .def_readonly("total_execution_time_ms", &aios::metrics_collector::execution_metrics::total_execution_time_ms)
        .def("average_execution_time", &aios::metrics_collector::execution_metrics::average_execution_time)
        .def("success_rate", &aios::metrics_collector::execution_metrics::success_rate);
    
    py::class_<aios::metrics_collector::system_metrics>(m, "SystemMetrics")
        .def(py::init<>())
        .def_readonly("active_graphs", &aios::metrics_collector::system_metrics::active_graphs)
        .def_readonly("total_memory_usage", &aios::metrics_collector::system_metrics::total_memory_usage)
        .def_readonly("peak_memory_usage", &aios::metrics_collector::system_metrics::peak_memory_usage);
    
    // Performance monitor
    py::class_<aios::performance_monitor>(m, "PerformanceMonitor")
        .def(py::init<>())
        .def("start_measurement", &aios::performance_monitor::start_measurement)
        .def("stop_measurement", &aios::performance_monitor::stop_measurement)
        .def("get_average_time", &aios::performance_monitor::get_average_time)
        .def("get_percentile", &aios::performance_monitor::get_percentile);
    
    // Event logger
    py::class_<aios::event_logger>(m, "EventLogger")
        .def(py::init<>())
        .def("log", &aios::event_logger::log,
             py::arg("level"), py::arg("category"), py::arg("message"),
             py::arg("metadata") = std::unordered_map<std::string, std::string>{})
        .def("get_events", &aios::event_logger::get_events,
             py::arg("category") = "", py::arg("min_level") = aios::event_logger::level::debug,
             py::arg("limit") = 1000);
    
    py::enum_<aios::event_logger::level>(m, "EventLevel")
        .value("DEBUG", aios::event_logger::level::debug)
        .value("INFO", aios::event_logger::level::info)
        .value("WARNING", aios::event_logger::level::warning)
        .value("ERROR", aios::event_logger::level::error)
        .value("CRITICAL", aios::event_logger::level::critical);
    
    py::class_<aios::event_logger::event>(m, "Event")
        .def(py::init<>())
        .def_readonly("timestamp", &aios::event_logger::event::timestamp)
        .def_readonly("event_level", &aios::event_logger::event::event_level)
        .def_readonly("category", &aios::event_logger::event::category)
        .def_readonly("message", &aios::event_logger::event::message)
        .def_readonly("metadata", &aios::event_logger::event::metadata);
    
    // Telemetry system
    py::class_<aios::telemetry_system>(m, "TelemetrySystem")
        .def(py::init<>())
        .def("get_metrics_collector", &aios::telemetry_system::get_metrics_collector, py::return_value_policy::reference)
        .def("get_performance_monitor", &aios::telemetry_system::get_performance_monitor, py::return_value_policy::reference)
        .def("get_event_logger", &aios::telemetry_system::get_event_logger, py::return_value_policy::reference)
        .def("set_metrics_callback", &aios::telemetry_system::set_metrics_callback)
        .def("generate_report", &aios::telemetry_system::generate_report);
    
    py::class_<aios::telemetry_system::telemetry_report>(m, "TelemetryReport")
        .def(py::init<>())
        .def_readonly("execution_metrics", &aios::telemetry_system::telemetry_report::execution_metrics)
        .def_readonly("system_metrics", &aios::telemetry_system::telemetry_report::system_metrics)
        .def_readonly("performance_metrics", &aios::telemetry_system::telemetry_report::performance_metrics)
        .def_readonly("recent_events", &aios::telemetry_system::telemetry_report::recent_events);
    
    // Performance guard
    py::class_<aios::performance_guard>(m, "PerformanceGuard")
        .def(py::init<aios::telemetry_system&, const std::string&>());
    
    // Utility functions
    m.def("error_code_to_string", [](aios::error_code code) -> std::string {
        switch (code) {
            case aios::error_code::success: return "success";
            case aios::error_code::invalid_graph: return "invalid_graph";
            case aios::error_code::hardware_unavailable: return "hardware_unavailable";
            case aios::error_code::circuit_breaker_open: return "circuit_breaker_open";
            case aios::error_code::resource_exhausted: return "resource_exhausted";
            case aios::error_code::timeout: return "timeout";
            case aios::error_code::configuration_error: return "configuration_error";
            case aios::error_code::unknown_error: return "unknown_error";
            default: return "unknown";
        }
    });
    
    // Factory functions
    m.def("create_system_core", []() {
        return std::make_unique<aios::system_core>();
    });
    
    m.def("create_execution_engine", []() {
        return std::make_unique<aios::execution_engine>();
    });
    
    m.def("create_streaming_engine", []() {
        return std::make_unique<aios::streaming_engine>();
    });
    
    m.def("create_circuit_breaker", [](const aios::circuit_breaker::config& config) {
        return std::make_unique<aios::circuit_breaker>(config);
    }, py::arg("config") = aios::circuit_breaker::config{});
    
    m.def("create_rate_limiter", [](uint32_t requests_per_second) {
        return std::make_unique<aios::rate_limiter>(requests_per_second);
    }, py::arg("requests_per_second") = 100);
    
    m.def("create_retry_policy", [](const aios::retry_policy::config& config) {
        return std::make_unique<aios::retry_policy>(config);
    }, py::arg("config") = aios::retry_policy::config{});
    
    m.def("create_bulkhead", [](uint32_t max_concurrent) {
        return std::make_unique<aios::bulkhead>(max_concurrent);
    }, py::arg("max_concurrent") = 10);
    
    m.def("create_telemetry_system", []() {
        return std::make_unique<aios::telemetry_system>();
    });
    
    // Demo function
    m.def("run_demo", &aios::run_demo);
}
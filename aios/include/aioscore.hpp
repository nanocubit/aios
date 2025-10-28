#pragma once

#include <memory>
#include <string>
#include <vector>
#include <functional>
#include <future>
#include <chrono>
#include <unordered_map>
#include <variant>
#include <optional>

#include <nlohmann/json.hpp>
#include <spdlog/spdlog.h>

namespace aios {

// Forward declarations
class Graph;
class Node;
class ExecutionContext;
class HardwareProvider;
class ResourceManager;
class SecurityManager;

// Core types
using NodeId = std::string;
using GraphId = std::string;
using ResourceId = std::string;

// Hardware types
enum class HardwareType {
    CPU,
    GPU,
    TPU,
    QPU
};

// Execution modes
enum class ExecutionMode {
    SYNCHRONOUS,
    ASYNCHRONOUS,
    STREAMING,
    DISTRIBUTED
};

// Optimization levels
enum class OptimizationLevel {
    NONE,
    BASIC,
    AGGRESSIVE,
    MAXIMUM
};

// Memory types
enum class MemoryType {
    HOST,
    DEVICE,
    UNIFIED,
    MANAGED
};

// Result type
template<typename T>
class Result {
public:
    static Result success(T value) {
        return Result{std::move(value), std::nullopt};
    }
    
    static Result error(std::string error) {
        return Result{std::nullopt, std::move(error)};
    }
    
    bool is_success() const { return value_.has_value(); }
    bool is_error() const { return error_.has_value(); }
    
    const T& value() const { return value_.value(); }
    T& value() { return value_.value(); }
    
    const std::string& error() const { return error_.value(); }
    
    // Monadic operations
    template<typename F>
    auto map(F&& f) const -> Result<decltype(f(value()))> {
        if (is_success()) {
            return Result<decltype(f(value()))::success(f(value()));
        } else {
            return Result<decltype(f(value()))::error(error());
        }
    }
    
    template<typename F>
    auto flat_map(F&& f) const -> decltype(f(value())) {
        if (is_success()) {
            return f(value());
        } else {
            return decltype(f(value()))::error(error());
        }
    }

private:
    std::optional<T> value_;
    std::optional<std::string> error_;
    
    Result(std::optional<T> value, std::optional<std::string> error)
        : value_(std::move(value)), error_(std::move(error)) {}
};

// Configuration structure
struct Config {
    std::string environment = "production";
    std::string log_level = "info";
    size_t num_workers = 4;
    size_t memory_limit_mb = 8192;
    HardwareType default_hardware = HardwareType::CPU;
    ExecutionMode default_mode = ExecutionMode::ASYNCHRONOUS;
    OptimizationLevel optimization = OptimizationLevel::BASIC;
    
    // GPU configuration
    struct {
        bool enabled = false;
        std::vector<int> devices = {};
        double memory_fraction = 0.8;
        bool allow_growth = true;
    } gpu;
    
    // Security configuration
    struct {
        bool enabled = true;
        std::string policy_file = "";
        std::string encryption_key = "";
    } security;
    
    // Monitoring configuration
    struct {
        bool enabled = true;
        std::string prometheus_endpoint = "";
        std::string jaeger_endpoint = "";
        std::string log_format = "json";
    } monitoring;
};

// Core AIOS kernel class
class Core {
public:
    explicit Core(const Config& config = Config{});
    ~Core();
    
    // Lifecycle management
    Result<void> initialize();
    Result<void> shutdown();
    bool is_initialized() const { return initialized_; }
    
    // Graph execution
    Result<GraphId> create_graph();
    Result<void> destroy_graph(const GraphId& graph_id);
    Result<std::shared_ptr<Graph>> get_graph(const GraphId& graph_id);
    
    // Hardware management
    Result<void> register_hardware_provider(std::unique_ptr<HardwareProvider> provider);
    Result<std::vector<HardwareType>> available_hardware() const;
    Result<HardwareType> optimal_hardware(const std::string& operation) const;
    
    // Resource management
    Result<ResourceId> allocate_resource(const HardwareType type, size_t size);
    Result<void> deallocate_resource(const ResourceId& resource_id);
    
    // Security
    Result<void> set_security_policy(const std::string& policy);
    Result<bool> check_permission(const std::string& resource, const std::string& action);
    
    // Monitoring and metrics
    Result<nlohmann::json> get_metrics() const;
    Result<void> set_metrics_callback(std::function<void(const nlohmann::json&)> callback);
    
    // Configuration
    const Config& get_config() const { return config_; }
    Result<void> update_config(const Config& config);

private:
    Config config_;
    bool initialized_ = false;
    
    // Core components
    std::unique_ptr<ResourceManager> resource_manager_;
    std::unique_ptr<SecurityManager> security_manager_;
    std::unordered_map<GraphId, std::shared_ptr<Graph>> graphs_;
    std::unordered_map<HardwareType, std::unique_ptr<HardwareProvider>> hardware_providers_;
    
    // Logging
    std::shared_ptr<spdlog::logger> logger_;
    
    // Metrics
    std::function<void(const nlohmann::json&)> metrics_callback_;
    
    // Internal methods
    Result<void> initialize_logging();
    Result<void> initialize_hardware_providers();
    Result<void> initialize_security();
    Result<void> initialize_monitoring();
};

// Execution context for graph operations
class ExecutionContext {
public:
    ExecutionContext(
        const HardwareType hardware = HardwareType::CPU,
        const ExecutionMode mode = ExecutionMode::ASYNCHRONOUS,
        const OptimizationLevel optimization = OptimizationLevel::BASIC
    );
    
    // Hardware configuration
    ExecutionContext& with_hardware(const HardwareType hardware);
    ExecutionContext& with_device(const int device_id);
    ExecutionContext& with_memory_type(const MemoryType memory_type);
    
    // Execution configuration
    ExecutionContext& with_mode(const ExecutionMode mode);
    ExecutionContext& with_optimization(const OptimizationLevel level);
    ExecutionContext& with_timeout(const std::chrono::milliseconds timeout);
    
    // Security configuration
    ExecutionContext& with_capability(const std::string& resource, const std::string& action);
    ExecutionContext& with_user_context(const nlohmann::json& context);
    
    // Getters
    HardwareType hardware() const { return hardware_; }
    ExecutionMode mode() const { return mode_; }
    OptimizationLevel optimization() const { return optimization_; }
    std::optional<int> device_id() const { return device_id_; }
    MemoryType memory_type() const { return memory_type_; }
    std::chrono::milliseconds timeout() const { return timeout_; }
    
    const std::vector<std::pair<std::string, std::string>>& capabilities() const { return capabilities_; }
    const nlohmann::json& user_context() const { return user_context_; }

private:
    HardwareType hardware_;
    ExecutionMode mode_;
    OptimizationLevel optimization_;
    std::optional<int> device_id_;
    MemoryType memory_type_;
    std::chrono::milliseconds timeout_;
    
    std::vector<std::pair<std::string, std::string>> capabilities_;
    nlohmann::json user_context_;
};

// Factory functions
Result<std::unique_ptr<Core>> create_core(const Config& config = Config{});

// Utility functions
std::string hardware_type_to_string(HardwareType type);
HardwareType string_to_hardware_type(const std::string& str);
std::string execution_mode_to_string(ExecutionMode mode);
ExecutionMode string_to_execution_mode(const std::string& str);

} // namespace aios
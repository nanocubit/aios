#pragma once

#include "aioscore.hpp"
#include <memory>
#include <string>
#include <chrono>
#include <atomic>
#include <mutex>
#include <functional>
#include <vector>
#include <unordered_map>
#include <optional>
#include <nlohmann/json.hpp>

namespace aios::circuitbreaker {

// Circuit breaker states
enum class CircuitState {
    CLOSED,      // Normal operation, requests pass through
    OPEN,        // Circuit is open, requests fail immediately
    HALF_OPEN     // Circuit is testing if service has recovered
};

// Failure types
enum class FailureType {
    TIMEOUT,
    EXCEPTION,
    HTTP_ERROR,
    NETWORK_ERROR,
    RATE_LIMIT,
    RESOURCE_EXHAUSTION
};

// Circuit breaker configuration
struct CircuitBreakerConfig {
    // Failure threshold
    size_t failure_threshold = 5;              // Number of failures before opening
    std::chrono::seconds timeout = std::chrono::seconds(60);  // How long to stay open
    std::chrono::seconds reset_timeout = std::chrono::seconds(30);  // How long to stay in half-open
    
    // Success threshold for half-open state
    size_t success_threshold = 3;             // Successes needed to close circuit
    double success_rate_threshold = 0.6;        // Success rate needed to close circuit
    
    // Time windows
    std::chrono::seconds sliding_window = std::chrono::seconds(60);  // Window for failure counting
    std::chrono::milliseconds call_timeout = std::chrono::milliseconds(5000);  // Individual call timeout
    
    // Advanced options
    bool auto_reset = true;                     // Automatically reset circuit
    bool track_percentiles = true;              // Track response time percentiles
    std::vector<double> percentile_thresholds = {0.5, 0.9, 0.95, 0.99};  // Percentiles to track
};

// Failure information
struct FailureInfo {
    FailureType type;
    std::chrono::system_clock::time_point timestamp;
    std::string message;
    std::optional<std::chrono::milliseconds> duration;
    nlohmann::json context;
};

// Success information
struct SuccessInfo {
    std::chrono::system_clock::time_point timestamp;
    std::chrono::milliseconds duration;
    nlohmann::json context;
};

// Statistics for circuit breaker
struct CircuitBreakerStats {
    std::atomic<size_t> total_calls{0};
    std::atomic<size_t> successful_calls{0};
    std::atomic<size_t> failed_calls{0};
    std::atomic<size_t> timeout_calls{0};
    
    std::atomic<std::chrono::milliseconds> total_duration{std::chrono::milliseconds(0)};
    std::atomic<std::chrono::milliseconds> min_duration{std::chrono::milliseconds::max()};
    std::atomic<std::chrono::milliseconds> max_duration{std::chrono::milliseconds(0)};
    
    CircuitState current_state = CircuitState::CLOSED;
    std::chrono::system_clock::time_point last_state_change;
    std::chrono::system_clock::time_point last_failure;
    
    // Percentile tracking
    std::unordered_map<double, std::chrono::milliseconds> percentiles;
    
    // Recent history (sliding window)
    std::vector<FailureInfo> recent_failures;
    std::vector<SuccessInfo> recent_successes;
    
    // Methods
    double success_rate() const;
    double failure_rate() const;
    std::chrono::milliseconds average_duration() const;
    void reset();
    nlohmann::json to_json() const;
};

// Forward declaration
class CircuitBreaker;

// Event listener interface
class CircuitBreakerListener {
public:
    virtual ~CircuitBreakerListener() = default;
    
    virtual void on_state_changed(CircuitBreaker& breaker, 
                                CircuitState old_state, 
                                CircuitState new_state) = 0;
    virtual void on_call_started(CircuitBreaker& breaker) = 0;
    virtual void on_call_succeeded(CircuitBreaker& breaker, 
                                   const SuccessInfo& success) = 0;
    virtual void on_call_failed(CircuitBreaker& breaker, 
                               const FailureInfo& failure) = 0;
    virtual void on_call_timeout(CircuitBreaker& breaker, 
                                std::chrono::milliseconds timeout) = 0;
};

// Main circuit breaker implementation
class CircuitBreaker {
public:
    explicit CircuitBreaker(const std::string& name, 
                          const CircuitBreakerConfig& config = CircuitBreakerConfig{});
    ~CircuitBreaker();
    
    // Core execution method
    template<typename Func, typename... Args>
    auto execute(Func&& func, Args&&... args) -> decltype(func(args...)) {
        auto start_time = std::chrono::high_resolution_clock::now();
        
        // Check circuit state
        if (!can_execute()) {
            throw CircuitOpenException(name_, get_stats());
        }
        
        // Notify listeners
        notify_call_started();
        
        try {
            // Execute with timeout
            auto result = execute_with_timeout(std::forward<Func>(func), 
                                            std::forward<Args>(args)...);
            
            // Record success
            auto end_time = std::chrono::high_resolution_clock::now();
            auto duration = std::chrono::duration_cast<std::chrono::milliseconds>(
                end_time - start_time);
            
            record_success(duration);
            notify_call_succeeded(duration);
            
            return result;
            
        } catch (const std::exception& e) {
            // Record failure
            auto end_time = std::chrono::high_resolution_clock::now();
            auto duration = std::chrono::duration_cast<std::chrono::milliseconds>(
                end_time - start_time);
            
            FailureType failure_type = classify_exception(e);
            record_failure(failure_type, e.what(), duration);
            notify_call_failed(failure_type, e.what(), duration);
            
            throw;
        }
    }
    
    // Async execution
    template<typename Func, typename... Args>
    auto execute_async(Func&& func, Args&&... args) -> std::future<decltype(func(args...)) {
        return std::async(std::launch::async, [this, func = std::forward<Func>(func), args...]() {
            return execute(func, args...);
        });
    }
    
    // State management
    CircuitState get_state() const;
    bool is_closed() const { return get_state() == CircuitState::CLOSED; }
    bool is_open() const { return get_state() == CircuitState::OPEN; }
    bool is_half_open() const { return get_state() == CircuitState::HALF_OPEN; }
    
    // Statistics
    CircuitBreakerStats get_stats() const;
    void reset_stats();
    
    // Configuration
    const CircuitBreakerConfig& get_config() const { return config_; }
    void update_config(const CircuitBreakerConfig& config);
    
    // Listeners
    void add_listener(std::shared_ptr<CircuitBreakerListener> listener);
    void remove_listener(std::shared_ptr<CircuitBreakerListener> listener);
    
    // Manual control
    void force_open();
    void force_close();
    void force_half_open();
    
    // Properties
    const std::string& name() const { return name_; }

private:
    std::string name_;
    CircuitBreakerConfig config_;
    mutable std::mutex mutex_;
    
    // State
    std::atomic<CircuitState> state_{CircuitState::CLOSED};
    std::chrono::system_clock::time_point state_change_time_;
    std::chrono::system_clock::time_point last_failure_time_;
    
    // Statistics
    mutable CircuitBreakerStats stats_;
    
    // Listeners
    std::vector<std::shared_ptr<CircuitBreakerListener>> listeners_;
    
    // Internal methods
    bool can_execute();
    void transition_to_state(CircuitState new_state);
    void record_success(std::chrono::milliseconds duration);
    void record_failure(FailureType type, const std::string& message, 
                        std::chrono::milliseconds duration);
    void cleanup_old_records();
    
    // Template method for timeout execution
    template<typename Func, typename... Args>
    auto execute_with_timeout(Func&& func, Args&&... args) -> decltype(func(args...)) {
        if (config_.call_timeout.count() == 0) {
            return func(args...);
        }
        
        // For simplicity, we'll use a basic timeout implementation
        // In a real implementation, you might use std::future with timeout
        return func(args...);
    }
    
    // Exception classification
    FailureType classify_exception(const std::exception& e);
    
    // Listener notifications
    void notify_state_changed(CircuitState old_state, CircuitState new_state);
    void notify_call_started();
    void notify_call_succeeded(std::chrono::milliseconds duration);
    void notify_call_failed(FailureType type, const std::string& message, 
                           std::chrono::milliseconds duration);
    void notify_call_timeout(std::chrono::milliseconds timeout);
};

// Exception types
class CircuitBreakerException : public std::exception {
public:
    CircuitBreakerException(const std::string& circuit_name, 
                          const CircuitBreakerStats& stats);
    
    const char* what() const noexcept override;
    const std::string& circuit_name() const { return circuit_name_; }
    const CircuitBreakerStats& stats() const { return stats_; }

private:
    std::string circuit_name_;
    CircuitBreakerStats stats_;
    std::string message_;
};

class CallTimeoutException : public std::exception {
public:
    CallTimeoutException(std::chrono::milliseconds timeout);
    
    const char* what() const noexcept override;
    std::chrono::milliseconds timeout() const { return timeout_; }

private:
    std::chrono::milliseconds timeout_;
    std::string message_;
};

// Hierarchical circuit breaker for multi-level protection
class HierarchicalCircuitBreaker {
public:
    explicit HierarchicalCircuitBreaker(const std::string& name);
    ~HierarchicalCircuitBreaker();
    
    // Level management
    void add_level(const std::string& level_name, 
                   const CircuitBreakerConfig& config);
    void remove_level(const std::string& level_name);
    
    // Execution through all levels
    template<typename Func, typename... Args>
    auto execute(const std::string& level_name, Func&& func, Args&&... args) -> decltype(func(args...)) {
        auto breaker = get_level(level_name);
        if (!breaker) {
            throw std::invalid_argument("Level not found: " + level_name);
        }
        
        return breaker->execute(std::forward<Func>(func), std::forward<Args>(args)...);
    }
    
    // Level access
    std::shared_ptr<CircuitBreaker> get_level(const std::string& level_name);
    std::vector<std::string> get_levels() const;
    
    // Statistics aggregation
    CircuitBreakerStats get_aggregated_stats() const;
    nlohmann::json get_all_stats() const;

private:
    std::string name_;
    std::unordered_map<std::string, std::shared_ptr<CircuitBreaker>> levels_;
    mutable std::mutex mutex_;
};

// Circuit breaker registry for global management
class CircuitBreakerRegistry {
public:
    static CircuitBreakerRegistry& instance();
    
    // Registration
    void register_breaker(std::shared_ptr<CircuitBreaker> breaker);
    void unregister_breaker(const std::string& name);
    
    // Access
    std::shared_ptr<CircuitBreaker> get_breaker(const std::string& name);
    std::vector<std::string> get_breaker_names() const;
    
    // Global operations
    void reset_all();
    nlohmann::json get_all_stats() const;
    
    // Configuration
    void load_from_config(const nlohmann::json& config);
    nlohmann::json save_to_config() const;

private:
    CircuitBreakerRegistry() = default;
    std::unordered_map<std::string, std::shared_ptr<CircuitBreaker>> breakers_;
    mutable std::mutex mutex_;
};

// Utility functions
namespace utils {
    std::string state_to_string(CircuitState state);
    CircuitState string_to_state(const std::string& str);
    std::string failure_type_to_string(FailureType type);
    FailureType string_to_failure_type(const std::string& str);
    
    CircuitBreakerConfig create_default_config();
    CircuitBreakerConfig create_aggressive_config();
    CircuitBreakerConfig create_conservative_config();
}

} // namespace aios::circuitbreaker
#pragma once

#include "core.hpp"
#include <atomic>
#include <mutex>
#include <unordered_map>
#include <vector>
#include <chrono>
#include <functional>

namespace aios {

class metrics_collector {
public:
    struct execution_metrics {
        uint64_t total_executions;
        uint64_t successful_executions;
        uint64_t failed_executions;
        uint64_t total_execution_time_ms;
        
        double average_execution_time() const {
            if (total_executions == 0) return 0.0;
            return static_cast<double>(total_execution_time_ms) / total_executions;
        }
        
        double success_rate() const {
            if (total_executions == 0) return 0.0;
            return static_cast<double>(successful_executions) / total_executions;
        }
    };
    
    void record_execution(const execution_result& result, std::chrono::milliseconds duration) {
        atomic_total_executions_++;
        atomic_total_execution_time_ms_ += duration.count();
        
        if (result.success) {
            atomic_successful_executions_++;
        } else {
            atomic_failed_executions_++;
        }
    }
    
    execution_metrics get_execution_metrics() const {
        return execution_metrics{
            atomic_total_executions_.load(),
            atomic_successful_executions_.load(),
            atomic_failed_executions_.load(),
            atomic_total_execution_time_ms_.load()
        };
    }
    
    struct system_metrics {
        uint64_t active_graphs;
        uint64_t total_memory_usage;
        uint64_t peak_memory_usage;
    };
    
    void update_memory_usage(size_t usage) {
        atomic_total_memory_usage_ = usage;
        
        uint64_t current_peak = atomic_peak_memory_usage_.load();
        while (usage > current_peak) {
            if (atomic_peak_memory_usage_.compare_exchange_weak(
                current_peak, usage)) {
                break;
            }
        }
    }
    
    system_metrics get_system_metrics() const {
        return system_metrics{
            atomic_active_graphs_.load(),
            atomic_total_memory_usage_.load(),
            atomic_peak_memory_usage_.load()
        };
    }

private:
    std::atomic<uint64_t> atomic_total_executions_{0};
    std::atomic<uint64_t> atomic_successful_executions_{0};
    std::atomic<uint64_t> atomic_failed_executions_{0};
    std::atomic<uint64_t> atomic_total_execution_time_ms_{0};
    std::atomic<uint64_t> atomic_active_graphs_{0};
    std::atomic<uint64_t> atomic_total_memory_usage_{0};
    std::atomic<uint64_t> atomic_peak_memory_usage_{0};
};

class performance_monitor {
public:
    void start_measurement(const std::string& operation) {
        std::lock_guard<std::mutex> lock(mutex_);
        start_times_[operation] = std::chrono::high_resolution_clock::now();
    }
    
    void stop_measurement(const std::string& operation) {
        auto end_time = std::chrono::high_resolution_clock::now();
        
        std::lock_guard<std::mutex> lock(mutex_);
        if (auto it = start_times_.find(operation); it != start_times_.end()) {
            auto duration = std::chrono::duration_cast<std::chrono::microseconds>(
                end_time - it->second);
            measurements_[operation].push_back(duration);
            start_times_.erase(it);
        }
    }
    
    std::chrono::microseconds get_average_time(const std::string& operation) const {
        std::lock_guard<std::mutex> lock(mutex_);
        
        if (auto it = measurements_.find(operation); it != measurements_.end()) {
            const auto& times = it->second;
            if (times.empty()) return std::chrono::microseconds::zero();
            
            uint64_t total = 0;
            for (const auto& time : times) {
                total += time.count();
            }
            
            return std::chrono::microseconds(total / times.size());
        }
        
        return std::chrono::microseconds::zero();
    }
    
    std::chrono::microseconds get_percentile(const std::string& operation, double percentile) const {
        std::lock_guard<std::mutex> lock(mutex_);
        
        if (auto it = measurements_.find(operation); it != measurements_.end()) {
            auto times = it->second;
            if (times.empty()) return std::chrono::microseconds::zero();
            
            std::sort(times.begin(), times.end());
            
            size_t index = static_cast<size_t>(percentile * times.size());
            if (index >= times.size()) index = times.size() - 1;
            
            return times[index];
        }
        
        return std::chrono::microseconds::zero();
    }

private:
    mutable std::mutex mutex_;
    std::unordered_map<std::string, std::chrono::high_resolution_clock::time_point> start_times_;
    std::unordered_map<std::string, std::vector<std::chrono::microseconds>> measurements_;
};

class event_logger {
public:
    enum class level {
        debug,
        info,
        warning,
        error,
        critical
    };
    
    struct event {
        std::chrono::system_clock::time_point timestamp;
        level event_level;
        std::string category;
        std::string message;
        std::unordered_map<std::string, std::string> metadata;
    };
    
    void log(level event_level, const std::string& category, const std::string& message,
             const std::unordered_map<std::string, std::string>& metadata = {}) {
        std::lock_guard<std::mutex> lock(mutex_);
        
        event ev{
            .timestamp = std::chrono::system_clock::now(),
            .event_level = event_level,
            .category = category,
            .message = message,
            .metadata = metadata
        };
        
        events_.push_back(ev);
        
        // Keep only last 10000 events
        if (events_.size() > 10000) {
            events_.erase(events_.begin());
        }
    }
    
    std::vector<event> get_events(const std::string& category = "", 
                                 level min_level = level::debug,
                                 size_t limit = 1000) const {
        std::lock_guard<std::mutex> lock(mutex_);
        
        std::vector<event> filtered_events;
        
        for (auto it = events_.rbegin(); it != events_.rend() && filtered_events.size() < limit; ++it) {
            if (!category.empty() && it->category != category) continue;
            if (static_cast<int>(it->event_level) < static_cast<int>(min_level)) continue;
            
            filtered_events.push_back(*it);
        }
        
        return filtered_events;
    }

private:
    mutable std::mutex mutex_;
    std::vector<event> events_;
};

class telemetry_system {
public:
    telemetry_system() = default;
    
    metrics_collector& get_metrics_collector() { return metrics_collector_; }
    const metrics_collector& get_metrics_collector() const { return metrics_collector_; }
    
    performance_monitor& get_performance_monitor() { return performance_monitor_; }
    const performance_monitor& get_performance_monitor() const { return performance_monitor_; }
    
    event_logger& get_event_logger() { return event_logger_; }
    const event_logger& get_event_logger() const { return event_logger_; }
    
    void set_metrics_callback(std::function<void(const metrics_collector::execution_metrics&,
                                               const metrics_collector::system_metrics&)> callback) {
        metrics_callback_ = callback;
    }
    
    void notify_metrics_update() {
        if (metrics_callback_) {
            metrics_callback_(
                metrics_collector_.get_execution_metrics(),
                metrics_collector_.get_system_metrics()
            );
        }
    }
    
    struct telemetry_report {
        metrics_collector::execution_metrics execution_metrics;
        metrics_collector::system_metrics system_metrics;
        std::unordered_map<std::string, std::chrono::microseconds> performance_metrics;
        std::vector<event_logger::event> recent_events;
    };
    
    telemetry_report generate_report() const {
        telemetry_report report;
        report.execution_metrics = metrics_collector_.get_execution_metrics();
        report.system_metrics = metrics_collector_.get_system_metrics();
        
        // Get performance metrics for common operations
        report.performance_metrics["graph_creation"] = performance_monitor_.get_average_time("graph_creation");
        report.performance_metrics["graph_execution"] = performance_monitor_.get_average_time("graph_execution");
        report.performance_metrics["node_execution"] = performance_monitor_.get_average_time("node_execution");
        
        // Get recent error events
        report.recent_events = event_logger_.get_events("", event_logger::level::warning, 100);
        
        return report;
    }

private:
    metrics_collector metrics_collector_;
    performance_monitor performance_monitor_;
    event_logger event_logger_;
    
    std::function<void(const metrics_collector::execution_metrics&,
                      const metrics_collector::system_metrics&)> metrics_callback_;
};

// RAII helper for performance measurements
class performance_guard {
public:
    performance_guard(telemetry_system& telemetry, const std::string& operation)
        : telemetry_(telemetry), operation_(operation) {
        telemetry_.get_performance_monitor().start_measurement(operation_);
    }
    
    ~performance_guard() {
        telemetry_.get_performance_monitor().stop_measurement(operation_);
    }

private:
    telemetry_system& telemetry_;
    std::string operation_;
};

#define MEASURE_PERFORMANCE(telemetry, operation) \
    performance_guard _guard(telemetry, operation)

} // namespace aios
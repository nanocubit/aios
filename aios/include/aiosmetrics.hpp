#pragma once

#include "aioscore.hpp"
#include <memory>
#include <string>
#include <vector>
#include <unordered_map>
#include <atomic>
#include <mutex>
#include <chrono>
#include <functional>
#include <optional>
#include <nlohmann/json.hpp>

namespace aios::metrics {

// Metric types
enum class MetricType {
    COUNTER,        // Monotonically increasing value
    GAUGE,          // Value that can go up and down
    HISTOGRAM,      // Distribution of values
    SUMMARY,        // Similar to histogram but with configurable quantiles
    TIMER           // Special histogram for timing
};

// Value types for metrics
enum class ValueType {
    INT,
    FLOAT,
    DOUBLE,
    UINT64
};

// Time units for timers
enum class TimeUnit {
    NANOSECONDS,
    MICROSECONDS,
    MILLISECONDS,
    SECONDS
};

// Histogram bucket configuration
struct HistogramBucket {
    double upper_bound;
    std::atomic<uint64_t> count{0};
    
    HistogramBucket(double bound) : upper_bound(bound) {}
};

// Quantile configuration for summaries
struct Quantile {
    double quantile;
    double error;
    std::atomic<double> value{0.0};
    
    Quantile(double q, double e = 0.01) : quantile(q), error(e) {}
};

// Base metric interface
class Metric {
public:
    Metric(const std::string& name, const std::string& description, 
           MetricType type, ValueType value_type);
    virtual ~Metric() = default;
    
    // Basic properties
    const std::string& name() const { return name_; }
    const std::string& description() const { return description_; }
    MetricType type() const { return type_; }
    ValueType value_type() const { return value_type_; }
    
    // Labels
    void add_label(const std::string& key, const std::string& value);
    void remove_label(const std::string& key);
    const std::unordered_map<std::string, std::string>& labels() const { return labels_; }
    
    // Serialization
    virtual nlohmann::json to_json() const = 0;
    virtual void reset() = 0;
    
    // Timestamp
    std::chrono::system_clock::time_point created_at() const { return created_at_; }
    std::chrono::system_clock::time_point updated_at() const { return updated_at_; }

protected:
    std::string name_;
    std::string description_;
    MetricType type_;
    ValueType value_type_;
    std::unordered_map<std::string, std::string> labels_;
    std::chrono::system_clock::time_point created_at_;
    std::chrono::system_clock::time_point updated_at_;
    mutable std::mutex mutex_;
    
    void update_timestamp();
};

// Counter metric
class Counter : public Metric {
public:
    Counter(const std::string& name, const std::string& description, 
             ValueType value_type = ValueType::UINT64);
    
    // Operations
    void increment();
    void increment(uint64_t value);
    void increment(double value);
    void set(uint64_t value);
    void set(double value);
    
    // Accessors
    uint64_t get_uint64() const;
    double get_double() const;
    
    // Serialization
    nlohmann::json to_json() const override;
    void reset() override;

private:
    std::atomic<uint64_t> uint64_value_{0};
    std::atomic<double> double_value_{0.0};
};

// Gauge metric
class Gauge : public Metric {
public:
    Gauge(const std::string& name, const std::string& description, 
           ValueType value_type = ValueType::DOUBLE);
    
    // Operations
    void set(double value);
    void set(uint64_t value);
    void increment();
    void decrement();
    void add(double value);
    void subtract(double value);
    
    // Accessors
    double get_double() const;
    uint64_t get_uint64() const;
    
    // Serialization
    nlohmann::json to_json() const override;
    void reset() override;

private:
    std::atomic<double> double_value_{0.0};
    std::atomic<uint64_t> uint64_value_{0};
};

// Histogram metric
class Histogram : public Metric {
public:
    Histogram(const std::string& name, const std::string& description,
              const std::vector<double>& buckets);
    
    // Operations
    void observe(double value);
    void observe(uint64_t value);
    
    // Statistics
    uint64_t count() const;
    double sum() const;
    const std::vector<HistogramBucket>& buckets() const { return buckets_; }
    
    // Serialization
    nlohmann::json to_json() const override;
    void reset() override;

private:
    std::vector<HistogramBucket> buckets_;
    std::atomic<uint64_t> count_{0};
    std::atomic<double> sum_{0.0};
    
    size_t find_bucket(double value) const;
};

// Summary metric
class Summary : public Metric {
public:
    Summary(const std::string& name, const std::string& description,
            const std::vector<Quantile>& quantiles,
            std::chrono::seconds max_age = std::chrono::seconds(10),
            size_t age_buckets = 5);
    
    // Operations
    void observe(double value);
    void observe(uint64_t value);
    
    // Statistics
    uint64_t count() const;
    double sum() const;
    const std::vector<Quantile>& quantiles() const { return quantiles_; }
    
    // Serialization
    nlohmann::json to_json() const override;
    void reset() override;

private:
    struct Sample {
        double value;
        std::chrono::system_clock::time_point timestamp;
    };
    
    std::vector<Quantile> quantiles_;
    std::chrono::seconds max_age_;
    size_t age_buckets_;
    std::vector<std::vector<Sample>> samples_;
    std::atomic<uint64_t> count_{0};
    std::atomic<double> sum_{0.0};
    size_t current_bucket_{0};
    mutable std::mutex samples_mutex_;
    
    void rotate_bucket();
    void calculate_quantiles();
    std::vector<Sample> get_recent_samples() const;
};

// Timer metric
class Timer : public Metric {
public:
    Timer(const std::string& name, const std::string& description,
           TimeUnit unit = TimeUnit::MILLISECONDS);
    
    // Timer operations
    class TimerGuard {
    public:
        TimerGuard(Timer& timer) : timer_(timer), start_time_(std::chrono::high_resolution_clock::now()) {}
        ~TimerGuard() {
            auto end_time = std::chrono::high_resolution_clock::now();
            timer_.record(start_time_, end_time);
        }
        
    private:
        Timer& timer_;
        std::chrono::high_resolution_clock::time_point start_time_;
    };
    
    TimerGuard start_timer();
    void record(std::chrono::nanoseconds duration);
    void record(std::chrono::microseconds duration);
    void record(std::chrono::milliseconds duration);
    void record(std::chrono::seconds duration);
    
    // Statistics
    uint64_t count() const;
    double sum() const;
    double mean() const;
    double min() const;
    double max() const;
    const std::vector<Quantile>& quantiles() const { return quantiles_; }
    
    // Serialization
    nlohmann::json to_json() const override;
    void reset() override;

private:
    TimeUnit unit_;
    std::vector<Quantile> quantiles_;
    std::shared_ptr<Histogram> histogram_;
    
    double convert_duration(std::chrono::nanoseconds duration) const;
};

// Metrics registry
class MetricsRegistry {
public:
    static MetricsRegistry& instance();
    
    // Metric registration
    void register_metric(std::shared_ptr<Metric> metric);
    void unregister_metric(const std::string& name);
    
    // Metric access
    std::shared_ptr<Metric> get_metric(const std::string& name);
    std::vector<std::shared_ptr<Metric>> get_all_metrics();
    std::vector<std::string> get_metric_names() const;
    
    // Convenience methods for creating metrics
    std::shared_ptr<Counter> create_counter(const std::string& name, 
                                          const std::string& description = "");
    std::shared_ptr<Gauge> create_gauge(const std::string& name, 
                                       const std::string& description = "");
    std::shared_ptr<Histogram> create_histogram(const std::string& name,
                                             const std::string& description = "",
                                             const std::vector<double>& buckets = {});
    std::shared_ptr<Summary> create_summary(const std::string& name,
                                          const std::string& description = "",
                                          const std::vector<Quantile>& quantiles = {});
    std::shared_ptr<Timer> create_timer(const std::string& name,
                                       const std::string& description = "",
                                       TimeUnit unit = TimeUnit::MILLISECONDS);
    
    // Export
    nlohmann::json export_json() const;
    std::string export_prometheus() const;
    std::string export_influxdb() const;
    
    // Management
    void reset_all();
    void cleanup_old_metrics(std::chrono::seconds max_age);

private:
    MetricsRegistry() = default;
    std::unordered_map<std::string, std::shared_ptr<Metric>> metrics_;
    mutable std::mutex mutex_;
};

// Metrics collector for system metrics
class SystemMetricsCollector {
public:
    SystemMetricsCollector();
    ~SystemMetricsCollector();
    
    // Collection control
    void start_collection(std::chrono::seconds interval = std::chrono::seconds(10));
    void stop_collection();
    bool is_collecting() const { return collecting_; }
    
    // Metrics access
    std::shared_ptr<Gauge> cpu_usage() const { return cpu_usage_; }
    std::shared_ptr<Gauge> memory_usage() const { return memory_usage_; }
    std::shared_ptr<Gauge> disk_usage() const { return disk_usage_; }
    std::shared_ptr<Gauge> network_usage() const { return network_usage_; }
    std::shared_ptr<Counter> context_switches() const { return context_switches_; }
    std::shared_ptr<Timer> collection_timer() const { return collection_timer_; }

private:
    bool collecting_ = false;
    std::thread collection_thread_;
    std::chrono::seconds collection_interval_;
    
    // System metrics
    std::shared_ptr<Gauge> cpu_usage_;
    std::shared_ptr<Gauge> memory_usage_;
    std::shared_ptr<Gauge> disk_usage_;
    std::shared_ptr<Gauge> network_usage_;
    std::shared_ptr<Counter> context_switches_;
    std::shared_ptr<Timer> collection_timer_;
    
    // Collection methods
    void collection_loop();
    void collect_cpu_metrics();
    void collect_memory_metrics();
    void collect_disk_metrics();
    void collect_network_metrics();
    
    // Platform-specific implementations
    double get_cpu_usage_linux();
    double get_memory_usage_linux();
    double get_disk_usage_linux();
    double get_network_usage_linux();
};

// Metrics exporter for different formats
class MetricsExporter {
public:
    virtual ~MetricsExporter() = default;
    
    virtual std::string export_metrics(const std::vector<std::shared_ptr<Metric>>& metrics) = 0;
    virtual std::string get_content_type() const = 0;
};

class PrometheusExporter : public MetricsExporter {
public:
    std::string export_metrics(const std::vector<std::shared_ptr<Metric>>& metrics) override;
    std::string get_content_type() const override { return "text/plain; version=0.0.4"; }

private:
    std::string export_counter(const Counter& counter);
    std::string export_gauge(const Gauge& gauge);
    std::string export_histogram(const Histogram& histogram);
    std::string export_summary(const Summary& summary);
    std::string export_timer(const Timer& timer);
    std::string format_labels(const std::unordered_map<std::string, std::string>& labels);
};

class JSONExporter : public MetricsExporter {
public:
    std::string export_metrics(const std::vector<std::shared_ptr<Metric>>& metrics) override;
    std::string get_content_type() const override { return "application/json"; }
};

// Utility functions
namespace utils {
    std::vector<double> default_histogram_buckets();
    std::vector<Quantile> default_quantiles();
    std::string sanitize_metric_name(const std::string& name);
    std::string sanitize_label_name(const std::string& name);
    std::string escape_label_value(const std::string& value);
    
    // Time conversion
    double nanoseconds_to_unit(std::chrono::nanoseconds duration, TimeUnit unit);
    std::chrono::nanoseconds unit_to_nanoseconds(double value, TimeUnit unit);
}

} // namespace aios::metrics
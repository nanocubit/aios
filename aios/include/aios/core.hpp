#pragma once

#include <memory>
#include <vector>
#include <unordered_map>
#include <string>
#include <variant>
#include <chrono>
#include <sstream>
#include <queue>
#include <atomic>
#include <mutex>
#include <condition_variable>
#include <future>
#include <thread>
#include <optional>

namespace aios {

enum class error_code {
    success = 0,
    invalid_graph,
    hardware_unavailable,
    circuit_breaker_open,
    resource_exhausted,
    timeout,
    configuration_error,
    unknown_error
};

template<typename T>
class result {
public:
    static result success(T value) {
        return result{std::move(value), std::nullopt};
    }
    
    static result error(error_code error) {
        return result{std::nullopt, error};
    }
    
    bool is_success() const { return value_.has_value(); }
    bool is_error() const { return error_.has_value(); }
    
    const T& value() const { return value_.value(); }
    T& value() { return value_.value(); }
    
    error_code error() const { return error_.value(); }

private:
    std::optional<T> value_;
    std::optional<error_code> error_;
    
    result(std::optional<T> value, std::optional<error_code> error)
        : value_(std::move(value)), error_(std::move(error)) {}
};

// Специализация для void
template<>
class result<void> {
public:
    static result success() {
        return result{std::nullopt};
    }
    
    static result error(error_code error) {
        return result{error};
    }
    
    bool is_success() const { return !error_.has_value(); }
    bool is_error() const { return error_.has_value(); }
    
    error_code error() const { return error_.value(); }

private:
    std::optional<error_code> error_;
    
    result(std::optional<error_code> error) : error_(std::move(error)) {}
};

class node {
public:
    node(std::string id) : id_(std::move(id)) {}
    virtual ~node() = default;
    const std::string& id() const { return id_; }
    virtual size_t memory_usage() const = 0;

protected:
    std::string id_;
};

class edge {
public:
    edge(std::string id, std::string source, std::string target)
        : id_(std::move(id)), source_(std::move(source)), target_(std::move(target)) {}
    const std::string& id() const { return id_; }
    const std::string& source() const { return source_; }
    const std::string& target() const { return target_; }

private:
    std::string id_;
    std::string source_;
    std::string target_;
};

class graph {
public:
    graph() = default;
    std::string add_node(std::unique_ptr<node> node) {
        std::string id = node->id();
        nodes_.emplace(id, std::move(node));
        return id;
    }
    std::string add_edge(std::unique_ptr<edge> edge) {
        std::string id = edge->id();
        edges_.emplace(id, std::move(edge));
        return id;
    }
    size_t node_count() const { return nodes_.size(); }
    size_t edge_count() const { return edges_.size(); }
    size_t total_memory_usage() const {
        size_t total = 0;
        for (const auto& [id, node] : nodes_) {
            total += node->memory_usage();
        }
        return total;
    }
    std::vector<std::string> topological_sort() const {
        std::vector<std::string> result;
        std::unordered_map<std::string, int> in_degree;
        std::queue<std::string> queue;
        
        for (const auto& [id, node] : nodes_) {
            in_degree.emplace(id, 0);
        }
        
        for (const auto& [id, edge] : edges_) {
            in_degree[edge->target()]++;
        }
        
        for (const auto& [id, degree] : in_degree) {
            if (degree == 0) {
                queue.push(id);
            }
        }
        
        while (!queue.empty()) {
            std::string node_id = std::move(queue.front());
            queue.pop();
            result.push_back(node_id);
            
            for (const auto& [edge_id, edge] : edges_) {
                if (edge->source() == node_id) {
                    std::string target = edge->target();
                    if (--in_degree[target] == 0) {
                        queue.push(std::move(target));
                    }
                }
            }
        }
        
        return result;
    }

private:
    std::unordered_map<std::string, std::unique_ptr<node>> nodes_;
    std::unordered_map<std::string, std::unique_ptr<edge>> edges_;
};

class execution_context {
public:
    std::string execution_id;
    std::string user_id;
    std::vector<std::string> capabilities;
    std::unordered_map<std::string, std::string> parameters;
    std::chrono::system_clock::time_point start_time;
};

class execution_result {
public:
    bool success;
    std::chrono::milliseconds execution_time;
    std::unordered_map<std::string, std::string> outputs;
    std::vector<std::string> warnings;
};

class system_core {
public:
    system_core() = default;
    result<void> initialize() {
        initialized_ = true;
        return result<void>::success();
    }
    std::string create_graph() {
        auto graph_id = generate_graph_id();
        graphs_.emplace(graph_id, std::make_unique<graph>());
        return graph_id;
    }
    result<std::shared_ptr<graph>> get_graph(const std::string& graph_id) const {
        if (auto it = graphs_.find(graph_id); it != graphs_.end()) {
            return result<std::shared_ptr<graph>>::success(it->second);
        }
        return result<std::shared_ptr<graph>>::error(error_code::invalid_graph);
    }
    std::future<result<execution_result>> execute_async(const std::string& graph_id) {
        return std::async(std::launch::async, [this, graph_id]() -> result<execution_result> {
            auto graph_result = get_graph(graph_id);
            if (graph_result.is_error()) {
                return result<execution_result>::error(graph_result.error());
            }

            execution_result exec_result;
            exec_result.success = true;
            exec_result.execution_time = std::chrono::milliseconds(100);
            return result<execution_result>::success(std::move(exec_result));
        });
    }
    
    struct system_metrics {
        size_t total_graphs;
        size_t active_executions;
    };
    
    system_metrics get_metrics() const {
        return {
            .total_graphs = graphs_.size(),
            .active_executions = 0
        };
    }

private:
    std::unordered_map<std::string, std::shared_ptr<graph>> graphs_;
    std::atomic<bool> initialized_{false};
    
    std::string generate_graph_id() const {
        static std::atomic<size_t> counter{0};
        std::ostringstream oss;
        oss << "graph_" << counter++;
        return oss.str();
    }
};

} // namespace aios
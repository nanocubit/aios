#pragma once

#include "core.hpp"
#include <queue>
#include <condition_variable>
#include <thread>
#include <vector>
#include <algorithm>
#include <numeric>

namespace aios {

class execution_engine {
public:
    execution_engine() = default;
    
    result<execution_result> execute(
        const graph& graph, 
        const execution_context& context
    ) {
        auto start_time = std::chrono::high_resolution_clock::now();
        
        execution_result exec_result;
        try {
            auto sorted_nodes = graph.topological_sort();
            
            for (const auto& node_id : sorted_nodes) {
                if (!execute_node(node_id, context)) {
                    exec_result.success = false;
                    std::ostringstream oss;
                    oss << "Node " << node_id << " failed";
                    exec_result.warnings.push_back(oss.str());
                    break;
                }
            }
            
            if (exec_result.warnings.empty()) {
                exec_result.success = true;
            }
        } catch (const std::exception& e) {
            exec_result.success = false;
            exec_result.warnings.push_back(e.what());
        }
        
        auto end_time = std::chrono::high_resolution_clock::now();
        exec_result.execution_time = std::chrono::duration_cast<std::chrono::milliseconds>(
            end_time - start_time);
        
        return result<execution_result>::success(std::move(exec_result));
    }
    
    std::future<result<execution_result>> execute_async(
        const graph& graph,
        const execution_context& context
    ) {
        return std::async(std::launch::async, [this, &graph, context]() {
            return execute(graph, context);
        });
    }

private:
    bool execute_node(const std::string& node_id, const execution_context& context) {
        // Simulate node execution
        std::this_thread::sleep_for(std::chrono::milliseconds(10));
        return true;
    }
};

class streaming_engine {
public:
    streaming_engine() = default;
    
    struct streaming_config {
        size_t partition_size = 1024 * 1024 * 1024;  // 1GB
        size_t buffer_size = 64 * 1024 * 1024;        // 64MB
        int max_concurrent_partitions = std::thread::hardware_concurrency();
        std::chrono::milliseconds timeout{30000};
    };
    
    result<std::vector<execution_result>> execute_streaming(
        const graph& graph,
        const execution_context& context,
        const streaming_config& config
    ) {
        std::vector<execution_result> results;
        auto partitions = create_partitions(graph, config);
        std::vector<std::future<execution_result>> futures;
        
        for (size_t i = 0; i < partitions.size(); ++i) {
            futures.push_back(
                std::async(std::launch::async, [this, i, &context]() {
                    return execute_partition(i, context);
                })
            );
        }
        
        for (auto& future : futures) {
            results.push_back(future.get());
        }
        
        return result<std::vector<execution_result>>::success(std::move(results));
    }

private:
    std::vector<int> create_partitions(const graph& graph, const streaming_config& config) {
        std::vector<int> partitions(config.max_concurrent_partitions);
        std::iota(partitions.begin(), partitions.end(), 0);
        return partitions;
    }
    
    execution_result execute_partition(int partition_id, const execution_context& context) {
        execution_result result;
        result.success = true;
        result.execution_time = std::chrono::milliseconds(50);
        
        std::ostringstream oss;
        oss << partition_id;
        result.outputs.emplace("partition_id", oss.str());
        
        return result;
    }
};

class parallel_executor {
public:
    parallel_executor(int num_workers = std::thread::hardware_concurrency()) 
        : num_workers_(num_workers), stop_(false) {
        workers_.reserve(num_workers_);
        for (int i = 0; i < num_workers_; ++i) {
            workers_.emplace_back([this] { worker_loop(); });
        }
    }
    
    ~parallel_executor() {
        {
            std::lock_guard<std::mutex> lock(queue_mutex_);
            stop_ = true;
        }
        condition_.notify_all();
        
        for (auto& worker : workers_) {
            if (worker.joinable()) {
                worker.join();
            }
        }
    }
    
    template<typename F>
    auto submit(F&& f) -> std::future<decltype(f())> {
        using return_type = decltype(f());
        
        auto task = std::make_shared<std::packaged_task<return_type()>>(
            std::forward<F>(f)
        );
        
        std::future<return_type> result = task->get_future();
        
        {
            std::lock_guard<std::mutex> lock(queue_mutex_);
            
            if (stop_) {
                throw std::runtime_error("Cannot submit task to stopped executor");
            }
            
            tasks_.emplace([task]() { (*task)(); });
        }
        
        condition_.notify_one();
        return result;
    }

private:
    void worker_loop() {
        while (true) {
            std::function<void()> task;
            
            {
                std::unique_lock<std::mutex> lock(queue_mutex_);
                condition_.wait(lock, [this] { return stop_ || !tasks_.empty(); });
                
                if (stop_ && tasks_.empty()) {
                    return;
                }
                
                task = std::move(tasks_.front());
                tasks_.pop();
            }
            
            task();
        }
    }
    
    std::vector<std::thread> workers_;
    std::queue<std::function<void()>> tasks_;
    std::mutex queue_mutex_;
    std::condition_variable condition_;
    bool stop_;
    int num_workers_;
};

} // namespace aios
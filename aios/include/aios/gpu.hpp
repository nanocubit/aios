#pragma once

#include "core.hpp"
#include <memory>
#include <vector>
#include <string>
#include <unordered_map>
#include <mutex>
#include <atomic>

namespace aios {

enum class GPUVendor {
    UNKNOWN,
    NVIDIA,
    AMD,
    INTEL
};

enum class GPUArchitecture {
    UNKNOWN,
    CUDA,
    ROCM,
    ONEAPI
};

struct GPUInfo {
    int device_id;
    GPUVendor vendor;
    GPUArchitecture architecture;
    std::string name;
    size_t total_memory_mb;
    size_t available_memory_mb;
    int compute_units;
    double clock_frequency_ghz;
    bool supports_fp16;
    bool supports_fp64;
    std::string driver_version;
    std::string cuda_version; // For NVIDIA GPUs
};

class GPUDevice {
public:
    explicit GPUDevice(int device_id);
    ~GPUDevice();
    
    bool initialize();
    void shutdown();
    
    const GPUInfo& get_info() const { return info_; }
    bool is_initialized() const { return initialized_; }
    
    result<void> allocate_memory(size_t size_mb, void** ptr);
    result<void> free_memory(void* ptr);
    
    result<void> copy_to_device(const void* host_ptr, void* device_ptr, size_t size);
    result<void> copy_to_host(const void* device_ptr, void* host_ptr, size_t size);
    
    result<void> synchronize();
    
    struct memory_usage {
        size_t allocated_mb;
        size_t used_mb;
        size_t peak_usage_mb;
    };
    
    memory_usage get_memory_usage() const;

private:
    int device_id_;
    GPUInfo info_;
    bool initialized_;
    std::mutex mutex_;
    
    // Memory tracking
    std::atomic<size_t> allocated_memory_{0};
    std::atomic<size_t> peak_memory_usage_{0};
    
    bool detect_gpu_info();
    bool initialize_nvidia_gpu();
    bool initialize_amd_gpu();
    bool initialize_intel_gpu();
};

class GPUManager {
public:
    static GPUManager& instance();
    
    result<void> initialize();
    void shutdown();
    
    std::vector<GPUInfo> get_available_gpus() const;
    result<std::shared_ptr<GPUDevice>> get_device(int device_id);
    result<std::shared_ptr<GPUDevice>> get_default_device();
    
    struct gpu_pool_stats {
        int total_devices;
        int active_devices;
        size_t total_memory_mb;
        size_t used_memory_mb;
        double utilization_percent;
    };
    
    gpu_pool_stats get_pool_stats() const;
    
    result<void> set_default_device(int device_id);

private:
    GPUManager() = default;
    ~GPUManager() = default;
    GPUManager(const GPUManager&) = delete;
    GPUManager& operator=(const GPUManager&) = delete;
    
    mutable std::mutex mutex_;
    bool initialized_{false};
    int default_device_id_{0};
    
    std::vector<GPUInfo> available_gpus_;
    std::unordered_map<int, std::shared_ptr<GPUDevice>> active_devices_;
    
    bool detect_gpus();
    void cleanup_devices();
};

class GPUComputeKernel {
public:
    GPUComputeKernel(const std::string& name, const std::string& source_code);
    ~GPUComputeKernel();
    
    result<void> compile(const std::vector<std::string>& compile_options = {});
    
    template<typename... Args>
    result<void> launch(const std::vector<size_t>& grid_dims,
                      const std::vector<size_t>& block_dims,
                      Args&&... args) {
        std::vector<void*> kernel_args;
        (kernel_args.push_back(&args), ...);
        
        return launch_internal(grid_dims, block_dims, kernel_args);
    }
    
    const std::string& get_name() const { return name_; }
    bool is_compiled() const { return compiled_; }

private:
    std::string name_;
    std::string source_code_;
    bool compiled_{false};
    void* compiled_kernel_{nullptr};
    
    result<void> launch_internal(const std::vector<size_t>& grid_dims,
                              const std::vector<size_t>& block_dims,
                              const std::vector<void*>& args);
};

class GPUStream {
public:
    GPUStream();
    ~GPUStream();
    
    result<void> create();
    result<void> destroy();
    
    result<void> synchronize();
    bool is_ready() const;
    
    void* get_native_stream() const { return native_stream_; }

private:
    void* native_stream_{nullptr};
    bool created_{false};
};

class GPUEvent {
public:
    GPUEvent();
    ~GPUEvent();
    
    result<void> create();
    result<void> destroy();
    result<void> record(GPUStream* stream = nullptr);
    result<void> synchronize();
    
    float get_elapsed_time_ms(const GPUEvent& start) const;
    bool is_ready() const;

private:
    void* native_event_{nullptr};
    bool created_{false};
};

// Utility functions
namespace gpu_utils {
    
result<GPUVendor> detect_vendor(int device_id);
result<std::string> get_gpu_name(int device_id);
result<size_t> get_gpu_memory_size(int device_id);

bool is_cuda_available();
bool is_rocm_available();
bool is_oneapi_available();

std::string get_cuda_version();
std::string get_driver_version();

} // namespace gpu_utils

} // namespace aios
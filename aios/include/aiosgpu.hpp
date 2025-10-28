#pragma once

#include "aioscore.hpp"
#include <cuda_runtime.h>
#include <cublas_v2.h>
#include <curand.h>
#include <cusolverDn.h>
#include <cusparse.h>
#include <memory>
#include <vector>
#include <unordered_map>
#include <mutex>

namespace aios::gpu {

// GPU device information
struct GPUDeviceInfo {
    int device_id;
    std::string name;
    size_t total_memory_mb;
    size_t free_memory_mb;
    int compute_capability_major;
    int compute_capability_minor;
    int multiprocessor_count;
    int max_threads_per_multiprocessor;
    int max_threads_per_block;
    size_t shared_memory_per_block;
    size_t l2_cache_size;
    size_t memory_bandwidth_gb_s;
    bool supports_managed_memory;
    bool supports_unified_addressing;
    bool supports_concurrent_managed_access;
};

// GPU memory types
enum class GPUMemoryType {
    DEVICE,           // Standard device memory
    HOST,             // Pinned host memory
    UNIFIED,          // Unified memory (CUDA 6.0+)
    MANAGED,          // Managed memory (CUDA 4.0+)
    ARRAY             // CUDA array (texture/surface)
};

// GPU stream and event management
class GPUStream {
public:
    GPUStream();
    explicit GPUStream(int device_id);
    ~GPUStream();
    
    // Stream operations
    Result<void> create();
    Result<void> destroy();
    Result<void> synchronize();
    Result<void> wait_for_event(class GPUEvent& event);
    
    // Stream properties
    bool is_created() const { return stream_ != nullptr; }
    cudaStream_t get() const { return stream_; }
    int device_id() const { return device_id_; }

private:
    cudaStream_t stream_ = nullptr;
    int device_id_ = -1;
    std::mutex mutex_;
};

class GPUEvent {
public:
    GPUEvent();
    explicit GPUEvent(int device_id);
    ~GPUEvent();
    
    // Event operations
    Result<void> create();
    Result<void> destroy();
    Result<void> record(GPUStream& stream);
    Result<void> synchronize();
    Result<float> elapsed_time(const GPUEvent& start);
    
    // Event properties
    bool is_created() const { return event_ != nullptr; }
    cudaEvent_t get() const { return event_; }
    int device_id() const { return device_id_; }

private:
    cudaEvent_t event_ = nullptr;
    int device_id_ = -1;
    std::mutex mutex_;
};

// GPU memory management
class GPUMemory {
public:
    GPUMemory();
    GPUMemory(size_t size, GPUMemoryType type = GPUMemoryType::DEVICE);
    ~GPUMemory();
    
    // Memory operations
    Result<void> allocate(size_t size, GPUMemoryType type = GPUMemoryType::DEVICE);
    Result<void> deallocate();
    Result<void> copy_from(const void* src, size_t size, size_t offset = 0);
    Result<void> copy_to(void* dst, size_t size, size_t offset = 0);
    Result<void> copy_device_to_device(const GPUMemory& src, size_t size, 
                                   size_t src_offset = 0, size_t dst_offset = 0);
    
    // Memory properties
    void* data() const { return ptr_; }
    size_t size() const { return size_; }
    GPUMemoryType type() const { return type_; }
    bool is_allocated() const { return ptr_ != nullptr; }
    
    // Memory operations with streams
    Result<void> copy_from_async(const void* src, size_t size, GPUStream& stream, size_t offset = 0);
    Result<void> copy_to_async(void* dst, size_t size, GPUStream& stream, size_t offset = 0);
    Result<void> memset_async(int value, size_t size, GPUStream& stream, size_t offset = 0);

private:
    void* ptr_ = nullptr;
    size_t size_ = 0;
    GPUMemoryType type_ = GPUMemoryType::DEVICE;
    int device_id_ = -1;
    std::mutex mutex_;
    
    Result<void> allocate_device_memory(size_t size);
    Result<void> allocate_host_memory(size_t size);
    Result<void> allocate_unified_memory(size_t size);
    Result<void> allocate_managed_memory(size_t size);
};

// GPU memory pool for efficient allocation
class GPUMemoryPool {
public:
    GPUMemoryPool(size_t pool_size, GPUMemoryType type = GPUMemoryType::DEVICE);
    ~GPUMemoryPool();
    
    // Pool operations
    Result<void> initialize();
    Result<void> cleanup();
    
    // Memory allocation from pool
    Result<std::shared_ptr<GPUMemory>> allocate(size_t size);
    Result<void> deallocate(std::shared_ptr<GPUMemory> memory);
    
    // Pool statistics
    size_t total_size() const { return total_size_; }
    size_t allocated_size() const { return allocated_size_; }
    size_t free_size() const { return total_size_ - allocated_size_; }
    double utilization() const { return static_cast<double>(allocated_size_) / total_size_; }

private:
    struct MemoryBlock {
        size_t offset;
        size_t size;
        bool free;
        std::shared_ptr<GPUMemory> memory;
    };
    
    size_t total_size_;
    size_t allocated_size_;
    GPUMemoryType type_;
    std::shared_ptr<GPUMemory> pool_memory_;
    std::vector<MemoryBlock> blocks_;
    std::mutex mutex_;
    
    Result<size_t> find_free_block(size_t size);
    Result<void> merge_free_blocks();
};

// GPU kernel launcher
class GPUKernel {
public:
    GPUKernel();
    GPUKernel(const std::string& function_name, const std::string& module_name = "");
    ~GPUKernel();
    
    // Kernel operations
    Result<void> load_from_file(const std::string& file_path);
    Result<void> load_from_memory(const std::vector<char>& module_data);
    Result<void> launch(const std::vector<void*>& args, 
                      const std::vector<size_t>& block_dims,
                      const std::vector<size_t>& grid_dims,
                      GPUStream& stream = GPUStream{});
    
    // Kernel properties
    bool is_loaded() const { return function_ != nullptr; }
    const std::string& function_name() const { return function_name_; }
    size_t shared_memory_size() const { return shared_memory_size_; }

private:
    CUfunction function_ = nullptr;
    CUmodule module_ = nullptr;
    std::string function_name_;
    std::string module_name_;
    size_t shared_memory_size_;
    std::mutex mutex_;
    
    Result<void> load_module(const std::vector<char>& module_data);
    Result<void> get_function();
};

// GPU manager - main interface for GPU operations
class GPUManager {
public:
    GPUManager();
    ~GPUManager();
    
    // Lifecycle
    Result<void> initialize();
    Result<void> shutdown();
    bool is_initialized() const { return initialized_; }
    
    // Device management
    Result<std::vector<GPUDeviceInfo>> enumerate_devices();
    Result<GPUDeviceInfo> get_device_info(int device_id);
    Result<void> set_device(int device_id);
    Result<int> get_current_device();
    
    // Memory management
    Result<std::shared_ptr<GPUMemory>> allocate_memory(size_t size, 
                                                   GPUMemoryType type = GPUMemoryType::DEVICE);
    Result<std::shared_ptr<GPUMemoryPool>> create_memory_pool(size_t pool_size,
                                                          GPUMemoryType type = GPUMemoryType::DEVICE);
    
    // Stream and event management
    Result<std::shared_ptr<GPUStream>> create_stream();
    Result<std::shared_ptr<GPUEvent>> create_event();
    
    // Kernel management
    Result<std::shared_ptr<GPUKernel>> load_kernel(const std::string& file_path,
                                                const std::string& function_name);
    
    // BLAS operations
    Result<void> gemm(const float* A, const float* B, float* C,
                     int m, int n, int k,
                     float alpha = 1.0f, float beta = 0.0f,
                     GPUStream& stream = GPUStream{});
    
    // Random number generation
    Result<void> generate_random(float* data, size_t size, 
                              float min_val = 0.0f, float max_val = 1.0f,
                              GPUStream& stream = GPUStream{});
    
    // Synchronization
    Result<void> synchronize_device();
    Result<void> synchronize_stream(GPUStream& stream);
    
    // Performance monitoring
    Result<nlohmann::json> get_performance_metrics();
    Result<void> enable_profiling();
    Result<void> disable_profiling();
    Result<nlohmann::json> get_profiling_results();

private:
    bool initialized_ = false;
    int current_device_ = -1;
    std::vector<GPUDeviceInfo> devices_;
    std::unordered_map<int, std::unique_ptr<GPUMemoryPool>> memory_pools_;
    std::mutex mutex_;
    
    // CUDA libraries handles
    cublasHandle_t cublas_handle_ = nullptr;
    curandGenerator_t curand_generator_ = nullptr;
    cusolverDnHandle_t cusolver_handle_ = nullptr;
    cusparseHandle_t cusparse_handle_ = nullptr;
    
    // Internal methods
    Result<void> initialize_cuda_libraries();
    Result<void> cleanup_cuda_libraries();
    Result<void> update_device_info();
    Result<void> check_cuda_error(cudaError_t error, const std::string& operation);
};

// Utility functions
Result<std::string> get_cuda_version();
Result<std::string> get_device_name(int device_id);
Result<size_t> get_device_memory(int device_id);
Result<bool> is_device_available(int device_id);
Result<std::vector<int>> get_available_devices();

// GPU computation primitives
namespace kernels {
    // Matrix operations
    Result<void> matrix_multiply(const float* A, const float* B, float* C,
                              int m, int n, int k,
                              GPUStream& stream = GPUStream{});
    
    Result<void> matrix_transpose(const float* input, float* output,
                                int rows, int cols,
                                GPUStream& stream = GPUStream{});
    
    // Vector operations
    Result<void> vector_add(const float* a, const float* b, float* result,
                         size_t size,
                         GPUStream& stream = GPUStream{});
    
    Result<void> vector_multiply(const float* a, const float* b, float* result,
                              size_t size,
                              GPUStream& stream = GPUStream{});
    
    // Reduction operations
    Result<void> reduce_sum(const float* input, float* result,
                          size_t size,
                          GPUStream& stream = GPUStream{});
    
    Result<void> reduce_max(const float* input, float* result,
                          size_t size,
                          GPUStream& stream = GPUStream{});
    
    // Neural network primitives
    Result<void> relu_activation(const float* input, float* output,
                               size_t size,
                               GPUStream& stream = GPUStream{});
    
    Result<void> sigmoid_activation(const float* input, float* output,
                                 size_t size,
                                 GPUStream& stream = GPUStream{});
    
    Result<void> softmax(const float* input, float* output,
                       size_t batch_size, size_t num_classes,
                       GPUStream& stream = GPUStream{});
}

} // namespace aios::gpu
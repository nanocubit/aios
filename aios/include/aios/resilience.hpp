#pragma once

#include "core.hpp"
#include <atomic>
#include <mutex>
#include <chrono>
#include <thread>

namespace aios {

class circuit_breaker {
public:
    enum class state {
        closed,
        open,
        half_open
    };
    
    struct config {
        uint32_t failure_threshold = 5;
        std::chrono::milliseconds timeout{30000};
        uint32_t success_threshold = 3;
    };
    
    explicit circuit_breaker(config config = config{}) : config_(std::move(config)) {}
    
    template<typename Func>
    auto execute(Func&& func) -> result<decltype(func())> {
        std::lock_guard<std::mutex> lock(mutex_);
        
        if (state_ == state::open) {
            if (should_attempt_reset()) {
                state_ = state::half_open;
            } else {
                return result<decltype(func())>::error(error_code::circuit_breaker_open);
            }
        }
        
        try {
            auto result = std::forward<Func>(func)();
            on_success();
            return result<decltype(func())>::success(std::move(result));
        } catch (...) {
            on_failure();
            return result<decltype(func())>::error(error_code::unknown_error);
        }
    }
    
    state current_state() const {
        std::lock_guard<std::mutex> lock(mutex_);
        return state_;
    }

private:
    config config_;
    mutable std::mutex mutex_;
    state state_ = state::closed;
    uint32_t failure_count_ = 0;
    uint32_t success_count_ = 0;
    std::chrono::system_clock::time_point last_failure_time_;
    
    void on_success() {
        failure_count_ = 0;
        if (state_ == state::half_open) {
            success_count_++;
            if (success_count_ >= config_.success_threshold) {
                state_ = state::closed;
                success_count_ = 0;
            }
        }
    }
    
    void on_failure() {
        failure_count_++;
        last_failure_time_ = std::chrono::system_clock::now();
        
        if (failure_count_ >= config_.failure_threshold) {
            state_ = state::open;
        }
    }
    
    bool should_attempt_reset() const {
        auto now = std::chrono::system_clock::now();
        return (now - last_failure_time_) >= config_.timeout;
    }
};

class rate_limiter {
public:
    explicit rate_limiter(uint32_t requests_per_second) 
        : rate_(requests_per_second), tokens_(rate_), last_refill_(std::chrono::steady_clock::now()) {}
    
    bool try_acquire() {
        auto now = std::chrono::steady_clock::now();
        std::lock_guard<std::mutex> lock(mutex_);
        
        refill_tokens(now);
        
        if (tokens_ > 0) {
            tokens_--;
            return true;
        }
        
        return false;
    }
    
    bool acquire(std::chrono::milliseconds timeout = std::chrono::milliseconds::max()) {
        auto deadline = std::chrono::steady_clock::now() + timeout;
        
        while (std::chrono::steady_clock::now() < deadline) {
            if (try_acquire()) {
                return true;
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        
        return false;
    }

private:
    uint32_t rate_;
    uint32_t tokens_;
    std::chrono::steady_clock::time_point last_refill_;
    mutable std::mutex mutex_;
    
    void refill_tokens(std::chrono::steady_clock::time_point now) {
        auto elapsed = now - last_refill_;
        auto tokens_to_add = static_cast<uint32_t>(
            std::chrono::duration_cast<std::chrono::seconds>(elapsed).count() * rate_);
        
        if (tokens_to_add > 0) {
            tokens_ = std::min(rate_, tokens_ + tokens_to_add);
            last_refill_ = now;
        }
    }
};

class retry_policy {
public:
    struct config {
        uint32_t max_attempts = 3;
        std::chrono::milliseconds base_delay{100};
        std::chrono::milliseconds max_delay{5000};
        double backoff_multiplier = 2.0;
    };
    
    explicit retry_policy(config config = config{}) : config_(std::move(config)) {}
    
    template<typename Func>
    auto execute(Func&& func) -> result<decltype(func())> {
        using return_type = decltype(func());
        
        for (uint32_t attempt = 1; attempt <= config_.max_attempts; ++attempt) {
            try {
                auto result = std::forward<Func>(func)();
                return result<return_type>::success(std::move(result));
            } catch (...) {
                if (attempt == config_.max_attempts) {
                    return result<return_type>::error(error_code::unknown_error);
                }
                
                auto delay = calculate_delay(attempt);
                std::this_thread::sleep_for(delay);
            }
        }
        
        return result<return_type>::error(error_code::unknown_error);
    }

private:
    config config_;
    
    std::chrono::milliseconds calculate_delay(uint32_t attempt) const {
        auto delay = config_.base_delay;
        
        for (uint32_t i = 1; i < attempt; ++i) {
            delay = std::chrono::milliseconds(
                static_cast<int64_t>(delay.count() * config_.backoff_multiplier)
            );
        }
        
        return std::min(delay, config_.max_delay);
    }
};

class bulkhead {
public:
    explicit bulkhead(uint32_t max_concurrent = 10) 
        : max_concurrent_(max_concurrent), current_count_(0) {}
    
    class guard {
    public:
        guard(bulkhead& bulkhead) : bulkhead_(bulkhead), acquired_(false) {
            acquired_ = bulkhead_.try_acquire();
        }
        
        ~guard() {
            if (acquired_) {
                bulkhead_.release();
            }
        }
        
        bool is_acquired() const { return acquired_; }
        
        guard(const guard&) = delete;
        guard& operator=(const guard&) = delete;
        
        guard(guard&& other) noexcept : bulkhead_(other.bulkhead_), acquired_(other.acquired_) {
            other.acquired_ = false;
        }
        
        guard& operator=(guard&& other) noexcept {
            if (this != &other) {
                if (acquired_) {
                    bulkhead_.release();
                }
                acquired_ = other.acquired_;
                other.acquired_ = false;
            }
            return *this;
        }

    private:
        bulkhead& bulkhead_;
        bool acquired_;
    };
    
    guard acquire() {
        return guard(*this);
    }

private:
    uint32_t max_concurrent_;
    std::atomic<uint32_t> current_count_;
    std::mutex mutex_;
    std::condition_variable condition_;
    
    bool try_acquire() {
        std::lock_guard<std::mutex> lock(mutex_);
        
        if (current_count_ < max_concurrent_) {
            current_count_++;
            return true;
        }
        
        return false;
    }
    
    void release() {
        std::lock_guard<std::mutex> lock(mutex_);
        current_count_--;
        condition_.notify_one();
    }
};

} // namespace aios
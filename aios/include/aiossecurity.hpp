#pragma once

#include "aioscore.hpp"
#include <memory>
#include <string>
#include <vector>
#include <unordered_map>
#include <unordered_set>
#include <mutex>
#include <chrono>
#include <optional>
#include <openssl/evp.h>
#include <openssl/rand.h>
#include <nlohmann/json.hpp>

namespace aios::security {

// Permission types
enum class Permission {
    READ,
    WRITE,
    EXECUTE,
    NETWORK,
    ADMIN
};

// Resource types
enum class ResourceType {
    FILE,
    DIRECTORY,
    NETWORK_ENDPOINT,
    GPU_DEVICE,
    MEMORY_REGION,
    PROCESS,
    SYSTEM_CALL
};

// Security levels
enum class SecurityLevel {
    NONE,
    LOW,
    MEDIUM,
    HIGH,
    CRITICAL
};

// Authentication methods
enum class AuthMethod {
    NONE,
    PASSWORD,
    TOKEN,
    CERTIFICATE,
    BIOMETRIC,
    MFA
};

// Capability structure
class Capability {
public:
    Capability(const std::string& resource, Permission permission, 
              SecurityLevel level = SecurityLevel::MEDIUM);
    Capability(const std::string& resource, const std::string& action, 
              SecurityLevel level = SecurityLevel::MEDIUM);
    
    // Accessors
    const std::string& resource() const { return resource_; }
    Permission permission() const { return permission_; }
    SecurityLevel level() const { return level_; }
    const std::string& action() const { return action_; }
    
    // Validation
    bool matches(const std::string& resource, Permission permission) const;
    bool matches(const std::string& resource, const std::string& action) const;
    bool is_valid() const;
    
    // Serialization
    nlohmann::json to_json() const;
    static Capability from_json(const nlohmann::json& json);

private:
    std::string resource_;
    Permission permission_;
    SecurityLevel level_;
    std::string action_;
    
    static std::string permission_to_string(Permission perm);
    static Permission string_to_permission(const std::string& str);
};

// Identity representation
class Identity {
public:
    Identity(const std::string& id, AuthMethod method = AuthMethod::TOKEN);
    
    // Basic properties
    const std::string& id() const { return id_; }
    AuthMethod auth_method() const { return auth_method_; }
    const std::chrono::system_clock::time_point& created_at() const { return created_at_; }
    const std::chrono::system_clock::time_point& expires_at() const { return expires_at_; }
    
    // Attributes
    void set_attribute(const std::string& key, const std::string& value);
    std::optional<std::string> get_attribute(const std::string& key) const;
    const std::unordered_map<std::string, std::string>& attributes() const { return attributes_; }
    
    // Validation
    bool is_expired() const;
    bool is_valid() const;
    
    // Serialization
    nlohmann::json to_json() const;
    static Identity from_json(const nlohmann::json& json);

private:
    std::string id_;
    AuthMethod auth_method_;
    std::chrono::system_clock::time_point created_at_;
    std::chrono::system_clock::time_point expires_at_;
    std::unordered_map<std::string, std::string> attributes_;
    std::mutex mutex_;
};

// Security context for operations
class SecurityContext {
public:
    SecurityContext(std::shared_ptr<Identity> identity);
    
    // Identity management
    std::shared_ptr<Identity> identity() const { return identity_; }
    void set_identity(std::shared_ptr<Identity> identity);
    
    // Capability management
    void add_capability(const Capability& capability);
    void remove_capability(const std::string& resource, Permission permission);
    bool has_capability(const std::string& resource, Permission permission) const;
    bool has_capability(const std::string& resource, const std::string& action) const;
    const std::vector<Capability>& capabilities() const { return capabilities_; }
    
    // Session management
    const std::string& session_id() const { return session_id_; }
    void set_session_id(const std::string& session_id);
    const std::chrono::system_clock::time_point& last_activity() const { return last_activity_; }
    void update_activity();
    
    // Validation
    bool is_valid() const;
    bool is_expired() const;

private:
    std::shared_ptr<Identity> identity_;
    std::vector<Capability> capabilities_;
    std::string session_id_;
    std::chrono::system_clock::time_point last_activity_;
    std::chrono::seconds timeout_;
    std::mutex mutex_;
};

// Encryption manager
class EncryptionManager {
public:
    EncryptionManager();
    explicit EncryptionManager(const std::string& key);
    ~EncryptionManager();
    
    // Key management
    Result<void> set_key(const std::string& key);
    Result<std::string> generate_key(size_t key_size = 256);
    Result<std::string> get_key_fingerprint() const;
    
    // Encryption operations
    Result<std::vector<uint8_t>> encrypt(const std::vector<uint8_t>& data);
    Result<std::vector<uint8_t>> encrypt_string(const std::string& data);
    Result<std::vector<uint8_t>> encrypt_json(const nlohmann::json& data);
    
    // Decryption operations
    Result<std::vector<uint8_t>> decrypt(const std::vector<uint8_t>& encrypted_data);
    Result<std::string> decrypt_string(const std::vector<uint8_t>& encrypted_data);
    Result<nlohmann::json> decrypt_json(const std::vector<uint8_t>& encrypted_data);
    
    // Hashing
    Result<std::string> hash(const std::vector<uint8_t>& data);
    Result<std::string> hash_string(const std::string& data);
    Result<bool> verify_hash(const std::vector<uint8_t>& data, const std::string& expected_hash);

private:
    EVP_CIPHER_CTX* encrypt_ctx_;
    EVP_CIPHER_CTX* decrypt_ctx_;
    std::vector<uint8_t> key_;
    std::vector<uint8_t> iv_;
    std::mutex mutex_;
    
    Result<void> initialize_contexts();
    Result<void> cleanup_contexts();
    Result<std::vector<uint8_t>> generate_iv();
};

// Access control manager
class AccessControlManager {
public:
    AccessControlManager();
    ~AccessControlManager();
    
    // Policy management
    Result<void> load_policy(const std::string& policy_file);
    Result<void> add_policy_rule(const std::string& rule);
    Result<void> remove_policy_rule(const std::string& rule_id);
    
    // Access checking
    Result<bool> check_access(const SecurityContext& context, 
                            const std::string& resource, 
                            Permission permission);
    Result<bool> check_access(const SecurityContext& context, 
                            const std::string& resource, 
                            const std::string& action);
    
    // Capability management
    Result<void> grant_capability(const SecurityContext& context, 
                               const Capability& capability);
    Result<void> revoke_capability(const SecurityContext& context, 
                                const std::string& resource, 
                                Permission permission);
    
    // Audit logging
    Result<void> log_access_attempt(const SecurityContext& context, 
                                  const std::string& resource, 
                                  Permission permission, 
                                  bool granted);
    Result<std::vector<nlohmann::json>> get_audit_log(const std::string& filter = "");

private:
    struct PolicyRule {
        std::string id;
        std::string resource_pattern;
        std::string action_pattern;
        std::string condition;
        bool allow;
        int priority;
    };
    
    std::vector<PolicyRule> policy_rules_;
    std::vector<nlohmann::json> audit_log_;
    std::mutex mutex_;
    
    Result<std::vector<PolicyRule>> find_matching_rules(const std::string& resource, 
                                                     const std::string& action);
    Result<bool> evaluate_condition(const std::string& condition, 
                                  const SecurityContext& context);
};

// Authentication manager
class AuthenticationManager {
public:
    AuthenticationManager();
    ~AuthenticationManager();
    
    // User management
    Result<void> add_user(const std::string& username, 
                          const std::string& password_hash,
                          const std::vector<Capability>& capabilities);
    Result<void> remove_user(const std::string& username);
    Result<void> update_user_capabilities(const std::string& username, 
                                       const std::vector<Capability>& capabilities);
    
    // Authentication
    Result<std::shared_ptr<SecurityContext>> authenticate(const std::string& username, 
                                                        const std::string& password);
    Result<std::shared_ptr<SecurityContext>> authenticate_token(const std::string& token);
    Result<std::string> generate_token(const SecurityContext& context, 
                                      std::chrono::seconds validity = std::chrono::hours(24));
    Result<void> revoke_token(const std::string& token);
    
    // Token validation
    Result<bool> validate_token(const std::string& token);
    Result<std::shared_ptr<Identity>> extract_identity_from_token(const std::string& token);

private:
    struct User {
        std::string username;
        std::string password_hash;
        std::vector<Capability> capabilities;
        std::chrono::system_clock::time_point created_at;
        bool active;
    };
    
    std::unordered_map<std::string, User> users_;
    std::unordered_map<std::string, std::shared_ptr<SecurityContext>> active_sessions_;
    std::mutex mutex_;
    
    Result<std::string> hash_password(const std::string& password);
    Result<bool> verify_password(const std::string& password, const std::string& hash);
    Result<std::string> generate_session_id();
};

// Main security manager
class SecurityManager {
public:
    SecurityManager();
    explicit SecurityManager(const std::string& config_file);
    ~SecurityManager();
    
    // Lifecycle
    Result<void> initialize();
    Result<void> shutdown();
    bool is_initialized() const { return initialized_; }
    
    // Authentication
    Result<std::shared_ptr<SecurityContext>> authenticate(const std::string& username, 
                                                      const std::string& password);
    Result<std::shared_ptr<SecurityContext>> authenticate_token(const std::string& token);
    Result<std::string> generate_token(const SecurityContext& context);
    
    // Authorization
    Result<bool> authorize(const SecurityContext& context, 
                          const std::string& resource, 
                          Permission permission);
    Result<bool> authorize(const SecurityContext& context, 
                          const std::string& resource, 
                          const std::string& action);
    
    // Encryption
    Result<std::vector<uint8_t>> encrypt(const std::vector<uint8_t>& data);
    Result<std::vector<uint8_t>> decrypt(const std::vector<uint8_t>& encrypted_data);
    
    // Audit and logging
    Result<void> log_security_event(const std::string& event_type, 
                                   const nlohmann::json& event_data);
    Result<std::vector<nlohmann::json>> get_security_log(const std::string& filter = "");
    
    // Configuration
    Result<void> update_config(const nlohmann::json& config);
    Result<nlohmann::json> get_config() const;

private:
    bool initialized_ = false;
    std::unique_ptr<EncryptionManager> encryption_manager_;
    std::unique_ptr<AccessControlManager> access_control_manager_;
    std::unique_ptr<AuthenticationManager> auth_manager_;
    std::mutex mutex_;
    
    Result<void> load_configuration(const std::string& config_file);
    Result<void> initialize_components();
    Result<void> setup_default_policies();
};

// Utility functions
Result<std::string> generate_secure_random(size_t length);
Result<std::string> generate_uuid();
Result<std::string> hash_data(const std::vector<uint8_t>& data);
Result<bool> constant_time_compare(const std::string& a, const std::string& b);

// Security policy helpers
namespace policy {
    Result<std::string> create_allow_rule(const std::string& resource_pattern,
                                        const std::string& action_pattern,
                                        int priority = 100);
    Result<std::string> create_deny_rule(const std::string& resource_pattern,
                                       const std::string& action_pattern,
                                       int priority = 100);
    Result<std::string> create_conditional_rule(const std::string& resource_pattern,
                                             const std::string& action_pattern,
                                             const std::string& condition,
                                             bool allow,
                                             int priority = 100);
}

} // namespace aios::security
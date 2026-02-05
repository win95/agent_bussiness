# Vault Configuration for Hotel AI
# This configures HashiCorp Vault for enterprise secret management

ui = true

# Listener configuration
listener "tcp" {
  address = "0.0.0.0:8200"
  tls_disable = 1
  # Enable TLS in production:
  # tls_cert_file = "/vault/tls/vault.crt"
  # tls_key_file = "/vault/tls/vault.key"
}

# Storage backend (use Raft for production)
storage "consul" {
  address = "consul:8500"
  path = "vault/"
  token = "consul-token"
}

# Alternative: Raft storage for production
# storage "raft" {
#   path    = "/vault/data"
#   node_id = "pms-agent-vault"
# }

# API address configuration
api_addr = "http://0.0.0.0:8200"
cluster_addr = "http://0.0.0.0:8201"

# Maximum request duration
max_request_duration = "30s"

# Cluster configuration
cluster_name = "pms-agent-cluster"

# Default lease duration
default_lease_ttl = "24h"
default_max_request_duration = "90s"

# Enable telemetry
telemetry {
  disable_hostname = false
  enable_host_metrics = true
  prometheus_retention_time = "24h"
  enable_prometheus_metrics = true
}

# Plugin directory
plugin_directory = "/vault/plugins"

# Log level
log_level = "INFO"

# Disable mlock (enable in production with proper permissions)
disable_mlock = true
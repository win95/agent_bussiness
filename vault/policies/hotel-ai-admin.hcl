# Hotel AI Admin Policy
# Full administrative access for system administrators

# Full access to all Hotel AI secrets
path "pms-agent/*" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}

# Access to all policies
path "sys/policies/*" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}

# Access to authentication methods
path "sys/auth/*" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}

# Access to audit logs
path "sys/audit/*" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}

# Access to mounts
path "sys/mounts/*" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}

# Access to capabilities
path "sys/capabilities" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}

# Access to health status
path "sys/health" {
  capabilities = ["read", "sudo"]
}

# Access to leader information
path "sys/leader" {
  capabilities = ["read", "sudo"]
}

# Access to metrics
path "sys/metrics" {
  capabilities = ["read", "sudo"]
}

# Access to renewal
path "sys/renew" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}

# Access to revoke
path "sys/revoke" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}

# Access to step-down
path "sys/step-down" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}

# Access to wrap
path "sys/wrapping/*" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}

# Access to operator controls
path "sys/replication/*" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}

# Access to key management
path "sys/keys/*" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}
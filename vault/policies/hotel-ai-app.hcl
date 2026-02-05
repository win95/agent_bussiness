# Hotel AI Application Policy
# Provides access to application-specific secrets with audit logging

# Allow reading application secrets
path "pms-agent/data/*" {
  capabilities = ["read", "list"]
}

# Allow access to database credentials
path "pms-agent/database/*" {
  capabilities = ["read"]
}

# Allow access to API keys
path "pms-agent/api/*" {
  capabilities = ["read"]
}

# Allow access to encryption keys
path "pms-agent/encryption/*" {
  capabilities = ["read", "update"]
}

# Allow updating certain configuration secrets
path "pms-agent/config/*" {
  capabilities = ["read", "update", "create"]
  # Require TTL for dynamic secrets
  allowed_parameters = {
    "ttl" = ["1h", "2h", "4h", "8h", "12h", "24h"]
  }
}

# Allow access to agent configuration
path "pms-agent/agents/*" {
  capabilities = ["read", "update"]
}

# Allow reading policies (for validation)
path "sys/policies/acl" {
  capabilities = ["read"]
}

# Allow looking up self
path "auth/token/lookup-self" {
  capabilities = ["read"]
}

# Allow renewing own token
path "auth/token/renew-self" {
  capabilities = ["update"]
}

# Allow revoking own token
path "auth/token/revoke-self" {
  capabilities = ["update"]
}

# Allow checking token capabilities
path "sys/capabilities-self" {
  capabilities = ["update"]
}

# Allow database credentials to be renewed (if using dynamic secrets)
path "database/creds/*" {
  capabilities = ["read"]
}

# Deny access to sensitive admin paths
path "sys/*" {
  capabilities = ["deny"]
}

# Deny access to root configuration
path "sys/mounts" {
  capabilities = ["deny"]
}

# Deny access to other applications' secrets
path "other-*/**" {
  capabilities = ["deny"]
}
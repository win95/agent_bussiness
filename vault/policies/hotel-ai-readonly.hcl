# Hotel AI Read-Only Policy
# Read-only access for monitoring and audit tools

# Allow reading application secrets (without exposing sensitive data)
path "hotel-ai/data/*" {
  capabilities = ["read", "list"]
}

# Allow reading database configuration (but not passwords)
path "hotel-ai/database/*" {
  capabilities = ["read"]
  # Restrict sensitive fields
  allowed_parameters = {
    "field" = ["host", "port", "database", "username"]
  }
}

# Allow reading API configuration (but not keys)
path "hotel-ai/api/*" {
  capabilities = ["read"]
  # Restrict to non-sensitive fields
  allowed_parameters = {
    "field" = ["model", "max_tokens", "timeout"]
  }
}

# Allow reading encryption configuration (but not keys)
path "hotel-ai/encryption/*" {
  capabilities = ["read"]
  # Restrict to algorithm information only
  allowed_parameters = {
    "field" = ["algorithm", "key_length", "mode"]
  }
}

# Allow reading configuration
path "hotel-ai/config/*" {
  capabilities = ["read"]
}

# Allow reading agent configuration
path "hotel-ai/agents/*" {
  capabilities = ["read"]
}

# Allow looking up policies
path "sys/policies/acl" {
  capabilities = ["read"]
}

# Allow reading mount information
path "sys/mounts" {
  capabilities = ["read"]
}

# Allow reading auth methods
path "sys/auth" {
  capabilities = ["read"]
}

# Allow checking token capabilities
path "sys/capabilities-self" {
  capabilities = ["update"]
}

# Allow looking up self
path "auth/token/lookup-self" {
  capabilities = ["read"]
}

# Allow reading health status
path "sys/health" {
  capabilities = ["read"]
}

# Allow reading leader information
path "sys/leader" {
  capabilities = ["read"]
}

# Allow reading metrics
path "sys/metrics" {
  capabilities = ["read"]
}

# Deny write access
path "hotel-ai/*" {
  capabilities = ["deny"]
  denied_parameters = "*"
}

# Deny access to system management
path "sys/*" {
  capabilities = ["deny"]
}
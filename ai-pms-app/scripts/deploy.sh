# ai-pms-app/scripts/deploy.sh
#!/bin/bash
"""
Production Deployment Script for AI PMS Admin System
Comprehensive deployment with health checks, monitoring, and rollback capabilities
"""

set -e  # Exit on any error

# Configuration
PROJECT_NAME="ai-pms-app"
DEPLOY_ENV=${DEPLOY_ENV:-"production"}
BACKUP_DIR="/var/backups/${PROJECT_NAME}"
LOG_FILE="/var/log/${PROJECT_NAME}/deploy.log"
HEALTH_CHECK_TIMEOUT=300
ROLLBACK_ENABLED=true

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1" | tee -a "$LOG_FILE"
}

log_success() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] ✓${NC} $1" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] ⚠${NC} $1" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ✗${NC} $1" | tee -a "$LOG_FILE"
}

# Error handling
error_exit() {
    log_error "$1"
    if [ "$ROLLBACK_ENABLED" = true ]; then
        log_warning "Initiating rollback..."
        rollback
    fi
    exit 1
}

# Check prerequisites
check_prerequisites() {
    log "Checking deployment prerequisites..."
    
    # Check if running as root (or with sudo)
    if [ "$EUID" -ne 0 ]; then
        error_exit "This script must be run as root or with sudo"
    fi
    
    # Check if required tools are installed
    for tool in docker docker-compose git curl; do
        if ! command -v "$tool" &> /dev/null; then
            error_exit "Required tool '$tool' is not installed"
        fi
    done
    
    # Check if environment file exists
    if [ ! -f ".env.${DEPLOY_ENV}" ]; then
        error_exit "Environment file '.env.${DEPLOY_ENV}' not found"
    fi
    
    # Check Docker daemon is running
    if ! docker info &> /dev/null; then
        error_exit "Docker daemon is not running"
    fi
    
    log_success "Prerequisites check passed"
}

# Create backup of current deployment
create_backup() {
    log "Creating backup of current deployment..."
    
    mkdir -p "$BACKUP_DIR"
    BACKUP_NAME="backup-$(date +%Y%m%d-%H%M%S)"
    BACKUP_PATH="${BACKUP_DIR}/${BACKUP_NAME}"
    mkdir -p "$BACKUP_PATH"
    
    # Backup Docker containers
    docker-compose ps --services | while read service; do
        if docker ps -q -f name="$service" | grep -q .; then
            log "Backing up service: $service"
            docker commit "$service" "${PROJECT_NAME}_${service}:${BACKUP_NAME}" || log_warning "Failed to backup service: $service"
        fi
    done
    
    # Backup configuration files
    cp -r . "$BACKUP_PATH/code/" 2>/dev/null || true
    cp ".env.${DEPLOY_ENV}" "$BACKUP_PATH/.env" 2>/dev/null || true
    
    # Backup database
    if docker-compose ps neo4j | grep -q "Up"; then
        log "Backing up Neo4j database..."
        docker-compose exec -T neo4j neo4j-admin dump --database=neo4j --to=/tmp/neo4j-backup.dump
        docker cp $(docker-compose ps -q neo4j):/tmp/neo4j-backup.dump "$BACKUP_PATH/"
    fi
    
    # Backup Redis
    if docker-compose ps redis | grep -q "Up"; then
        log "Backing up Redis data..."
        docker-compose exec -T redis redis-cli BGSAVE
        docker cp $(docker-compose ps -q redis):/data/dump.rdb "$BACKUP_PATH/"
    fi
    
    echo "$BACKUP_NAME" > "${BACKUP_DIR}/last_backup.txt"
    log_success "Backup created: $BACKUP_PATH"
}

# Stop current services
stop_services() {
    log "Stopping current services..."
    
    # Graceful shutdown
    if docker-compose ps | grep -q "Up"; then
        docker-compose down --timeout 60 || log_warning "Some services did not stop gracefully"
    fi
    
    log_success "Services stopped"
}

# Pull latest code
update_code() {
    log "Updating application code..."
    
    # Stash any local changes
    git stash push -m "Stashing changes before deployment"
    
    # Pull latest code
    git fetch origin
    git checkout main
    git pull origin main
    
    log_success "Code updated to latest version"
}

# Build and deploy services
deploy_services() {
    log "Building and deploying services..."
    
    # Copy environment file
    cp ".env.${DEPLOY_ENV}" .env
    
    # Build new images
    log "Building Docker images..."
    docker-compose build --no-cache
    
    # Start services
    log "Starting services..."
    docker-compose up -d
    
    log_success "Services deployed"
}

# Health check
health_check() {
    log "Performing health checks..."
    
    local start_time=$(date +%s)
    local timeout=$(($(date +%s) + HEALTH_CHECK_TIMEOUT))
    
    while [ $(date +%s) -lt $timeout ]; do
        # Check if main service is responding
        if curl -f -s http://localhost:8000/health > /dev/null 2>&1; then
            # Check admin API health
            if curl -f -s http://localhost:8000/admin/health > /dev/null 2>&1; then
                log_success "Health checks passed"
                return 0
            fi
        fi
        
        log "Waiting for services to be healthy... ($((timeout - $(date +%s))) seconds remaining)"
        sleep 10
    done
    
    error_exit "Health checks failed after $HEALTH_CHECK_TIMEOUT seconds"
}

# Cleanup old containers and images
cleanup() {
    log "Cleaning up old containers and images..."
    
    # Remove stopped containers
    docker container prune -f
    
    # Remove unused images
    docker image prune -f
    
    # Remove old backups (keep last 10)
    find "$BACKUP_DIR" -maxdepth 1 -type d -name "backup-*" | sort -r | tail -n +11 | xargs rm -rf 2>/dev/null || true
    
    log_success "Cleanup completed"
}

# Rollback function
rollback() {
    log "Initiating rollback..."
    
    if [ -f "${BACKUP_DIR}/last_backup.txt" ]; then
        LAST_BACKUP=$(cat "${BACKUP_DIR}/last_backup.txt")
        BACKUP_PATH="${BACKUP_DIR}/${LAST_BACKUP}"
        
        log "Rolling back to backup: $LAST_BACKUP"
        
        # Stop current services
        docker-compose down || true
        
        # Restore database if backup exists
        if [ -f "$BACKUP_PATH/neo4j-backup.dump" ]; then
            log "Restoring Neo4j database..."
            docker-compose up -d neo4j
            sleep 30
            docker cp "$BACKUP_PATH/neo4j-backup.dump" $(docker-compose ps -q neo4j):/tmp/neo4j-backup.dump
            docker-compose exec neo4j neo4j-admin load --from=/tmp/neo4j-backup.dump --database=neo4j --overwrite-destination=true
        fi
        
        # Restore Redis if backup exists
        if [ -f "$BACKUP_PATH/dump.rdb" ]; then
            log "Restoring Redis data..."
            docker cp "$BACKUP_PATH/dump.rdb" $(docker-compose ps -q redis):/data/dump.rdb
        fi
        
        # Restore environment file
        cp "$BACKUP_PATH/.env" .env
        
        # Start services
        docker-compose up -d
        
        log_success "Rollback completed"
    else
        log_error "No backup found for rollback"
        exit 1
    fi
}

# Send notification
send_notification() {
    local status=$1
    local message=$2
    
    log "Sending deployment notification: $status"
    
    # Slack webhook (if configured)
    if [ -n "$SLACK_WEBHOOK_URL" ]; then
        curl -X POST -H 'Content-type: application/json' \
            --data "{\"text\":\"🚀 ${PROJECT_NAME} Deployment ${status}: ${message}\"}" \
            "$SLACK_WEBHOOK_URL" 2>/dev/null || true
    fi
    
    # Email notification (if configured)
    if [ -n "$DEPLOYMENT_EMAIL" ]; then
        echo "$message" | mail -s "${PROJECT_NAME} Deployment ${status}" "$DEPLOYMENT_EMAIL" 2>/dev/null || true
    fi
}

# Main deployment function
main() {
    log "Starting deployment of ${PROJECT_NAME} to ${DEPLOY_ENV} environment"
    
    # Create log directory
    mkdir -p "$(dirname "$LOG_FILE")"
    
    # Track deployment start time
    local start_time=$(date +%s)
    
    # Execute deployment steps
    check_prerequisites
    create_backup
    stop_services
    update_code
    deploy_services
    health_check
    cleanup
    
    # Calculate deployment duration
    local end_time=$(date +%s)
    local duration=$((end_time - start_time))
    
    log_success "Deployment completed successfully in ${duration} seconds"
    send_notification "SUCCESS" "Deployment to ${DEPLOY_ENV} completed successfully in ${duration} seconds"
    
    # Cleanup git stash
    git stash pop || true
}

# Handle script arguments
case "${1:-deploy}" in
    "deploy")
        main
        ;;
    "rollback")
        ROLLBACK_ENABLED=false
        rollback
        ;;
    "health-check")
        health_check
        ;;
    "backup")
        create_backup
        ;;
    "cleanup")
        cleanup
        ;;
    *)
        echo "Usage: $0 {deploy|rollback|health-check|backup|cleanup}"
        echo "  deploy      - Deploy the application (default)"
        echo "  rollback    - Rollback to previous backup"
        echo "  health-check - Perform health checks"
        echo "  backup      - Create backup only"
        echo "  cleanup     - Cleanup old containers and images"
        exit 1
        ;;
esac
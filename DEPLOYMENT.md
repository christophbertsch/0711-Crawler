# Workspace Orchestrator - Deployment Guide

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables
```bash
export WORKSPACES_ROOT=/srv/workspaces
export BUS_DIR=/srv/bus
export TAVILY_API_KEY=tvly-your-api-key-here
export GIT_REMOTE_URL=https://github.com/your-org/workspace-repo.git
```

### 3. Run Demo
```bash
python demo.py
```

### 4. Start API Server
```bash
python start_server.py
```

The server will be available at:
- **Web Interface**: http://localhost:8080
- **API Documentation**: http://localhost:8080/docs
- **Health Check**: http://localhost:8080/health

## 🏗️ Architecture Overview

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Web UI        │    │  FastAPI         │    │  Microagents    │
│   (Static)      │◄──►│  Orchestrator    │◄──►│  Pipeline       │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
                       ┌──────────────────┐    ┌─────────────────┐
                       │   Event Bus      │    │  Sandbox        │
                       │   (File/Redis)   │    │  Runner         │
                       └──────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
                       ┌──────────────────┐    ┌─────────────────┐
                       │   Git Repo       │    │  Workspace      │
                       │   (Audit Trail)  │    │  Files          │
                       └──────────────────┘    └─────────────────┘
```

## 🔧 Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `WORKSPACES_ROOT` | `/srv/workspaces` | Root directory for workspaces |
| `BUS_DIR` | `/srv/bus` | Event bus storage directory |
| `TAVILY_API_KEY` | `demo-key` | Tavily API key for web intelligence |
| `GIT_REMOTE_URL` | - | Git repository URL for audit trail |
| `PORT` | `8080` | Server port |

### Security Settings

- **Sandbox Execution**: All code runs in isolated environments
- **Network Allowlists**: Only `api.tavily.com` allowed by default
- **PII Redaction**: Configurable data protection policies
- **Approval Workflow**: No code executes without explicit approval

## 📦 Production Deployment

### Docker Compose
```yaml
version: '3.8'
services:
  orchestrator:
    build: .
    ports:
      - "8080:8080"
    environment:
      - WORKSPACES_ROOT=/app/workspaces
      - TAVILY_API_KEY=${TAVILY_API_KEY}
      - REDIS_URL=redis://redis:6379
    volumes:
      - workspaces:/app/workspaces
    depends_on:
      - redis

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

  worker:
    build: .
    command: dramatiq workers.agents
    environment:
      - WORKSPACES_ROOT=/app/workspaces
      - TAVILY_API_KEY=${TAVILY_API_KEY}
      - REDIS_URL=redis://redis:6379
    volumes:
      - workspaces:/app/workspaces
    depends_on:
      - redis

volumes:
  workspaces:
  redis_data:
```

### Kubernetes
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: workspace-orchestrator
spec:
  replicas: 2
  selector:
    matchLabels:
      app: workspace-orchestrator
  template:
    metadata:
      labels:
        app: workspace-orchestrator
    spec:
      containers:
      - name: orchestrator
        image: workspace-orchestrator:latest
        ports:
        - containerPort: 8080
        env:
        - name: WORKSPACES_ROOT
          value: "/app/workspaces"
        - name: TAVILY_API_KEY
          valueFrom:
            secretKeyRef:
              name: api-keys
              key: tavily-key
        volumeMounts:
        - name: workspaces
          mountPath: /app/workspaces
        securityContext:
          runAsNonRoot: true
          readOnlyRootFilesystem: true
      volumes:
      - name: workspaces
        persistentVolumeClaim:
          claimName: workspaces-pvc
```

### Network Security
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: workspace-runner-policy
spec:
  podSelector:
    matchLabels:
      app: workspace-runner
  policyTypes:
  - Egress
  egress:
  - to: []
    ports:
    - protocol: TCP
      port: 443
    # Only allow api.tavily.com
  - to:
    - namespaceSelector: {}
      podSelector:
        matchLabels:
          app: dns
    ports:
    - protocol: UDP
      port: 53
```

## 🔍 Monitoring

### Health Checks
- **API Health**: `GET /health`
- **Workspace Status**: `GET /workspaces/{ws}`
- **Job Reports**: `GET /workspaces/{ws}/reports`

### Metrics to Track
- Job success/failure rates
- Processing time per job
- API usage (Tavily calls)
- Workspace storage usage
- Error categories and frequencies

### Logging
All operations are logged with structured JSON:
```json
{
  "timestamp": "2025-08-20T20:36:39Z",
  "level": "INFO",
  "component": "runner",
  "workspace": "demo-workspace",
  "job_id": "job_001",
  "message": "Execution successful",
  "duration_ms": 1234
}
```

## 🛡️ Security Considerations

### Code Execution
- **Templated Generation**: No arbitrary code execution
- **Sandboxed Runtime**: Docker containers with resource limits
- **Network Isolation**: Egress filtering to approved domains
- **Read-only Filesystem**: Prevents malicious file modifications

### Data Protection
- **PII Detection**: Configurable patterns for sensitive data
- **Encryption**: All data encrypted at rest and in transit
- **Audit Trail**: Immutable Git history of all operations
- **Access Control**: Role-based permissions (future enhancement)

### API Security
- **Rate Limiting**: Prevent abuse of endpoints
- **Input Validation**: All inputs sanitized and validated
- **CORS Policy**: Restricted to approved origins
- **Authentication**: Token-based auth (future enhancement)

## 🔧 Troubleshooting

### Common Issues

1. **"Workspace not found"**
   - Check `WORKSPACES_ROOT` environment variable
   - Ensure directory permissions are correct

2. **"Tavily API errors"**
   - Verify `TAVILY_API_KEY` is set correctly
   - Check API quota and rate limits

3. **"Pipeline execution failed"**
   - Check job reports in `context/reports/`
   - Review error logs in `context/decisions/`

4. **"Git integration failed"**
   - Verify `GIT_REMOTE_URL` is accessible
   - Check Git credentials and permissions

### Debug Mode
```bash
export LOG_LEVEL=DEBUG
python start_server.py
```

### Manual Pipeline Execution
```python
from workers.agents import execute_pipeline

plan = {
    "plan_id": "debug_001",
    "inputs": [{"path": "data/uploads/test.csv", "format": "csv"}],
    "outputs": [{"path": "data/outputs/result.csv", "format": "csv"}]
}

result = execute_pipeline("test-workspace", "debug_job", plan)
```

## 📈 Scaling

### Horizontal Scaling
- Run multiple orchestrator instances behind a load balancer
- Use Redis for shared event bus and session storage
- Scale worker processes based on queue depth

### Vertical Scaling
- Increase memory limits for large dataset processing
- Use faster storage (SSD) for workspace files
- Optimize database queries for workspace metadata

### Performance Optimization
- Cache frequently accessed workspace metadata
- Batch API calls to external services
- Use connection pooling for database access
- Implement result caching for repeated operations

## 🔄 Backup & Recovery

### Workspace Backup
```bash
# Backup all workspaces
tar -czf workspaces-backup-$(date +%Y%m%d).tar.gz $WORKSPACES_ROOT

# Restore from backup
tar -xzf workspaces-backup-20250820.tar.gz -C /
```

### Git Repository Backup
- All operations are automatically committed to Git
- Use Git hooks for automated backups to remote repositories
- Implement branch protection rules for audit trail integrity

### Database Backup (if using persistent storage)
```bash
# Backup Redis data
redis-cli --rdb backup.rdb

# Backup PostgreSQL (if used for metadata)
pg_dump workspace_db > backup.sql
```

## 🚀 Future Enhancements

### Planned Features
- **Authentication & Authorization**: User management and RBAC
- **Advanced Planners**: LLM-powered plan generation
- **More Data Sources**: Database connectors, APIs, file systems
- **Real-time Collaboration**: Multi-user workspace editing
- **Advanced Analytics**: Usage metrics and performance insights

### Integration Opportunities
- **CI/CD Pipelines**: GitHub Actions, GitLab CI integration
- **Notification Systems**: Slack, email, webhook notifications
- **Monitoring Tools**: Prometheus, Grafana, DataDog integration
- **Cloud Storage**: S3, GCS, Azure Blob storage support
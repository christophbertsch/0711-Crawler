# 🚀 Workspace Orchestrator - LED Competition Analysis System

A **no-code, approvals-only** system for secure data processing workflows with completed LED competition analysis. Users upload files, state intents in natural language, and the system automatically generates safe Python code, executes it in sandboxes, and commits results to Git-backed workspaces.

## ✅ LED Competition Analysis - COMPLETED

### Analysis Results Summary
- **Total Products Analyzed**: 93 from ISOLED BMEcat catalog
- **LED Products Identified**: 71 (76.3% of catalog)  
- **Price Range**: €2.90 - €159.00
- **Average Price**: €63.28
- **Primary Focus**: Flexible LED strips, modules, and professional lighting solutions

### Key Competitive Insights
1. **ISOLED Position**: Premium Austrian LED manufacturer specializing in flexible lighting
2. **Main Competitors**: Amazon Europe, Conrad Electronic, RS Components, OSRAM, Philips
3. **Market Strategy**: Target professional installers and system integrators
4. **Differentiation**: Technical expertise, customization, European manufacturing quality

### Generated Analysis Files
- `led_analysis_results/isoled_led_products.csv` - Complete LED product catalog
- `led_analysis_results/led_competition_report.json` - Detailed competitive analysis
- `led_analysis_results/executive_summary.md` - Executive summary
- Workspace: `led-competition-analysis` with full audit trail

## 🏗️ Architecture

```
Intent → Plan Preview → (approve) → Plan → Codegen → Runner (sandbox) → 
Debugger → Tester → Deployer → Committer → Archivist → Workspace mirror
```

### Core Components

- **Orchestrator API** (FastAPI): Receives intents, manages approvals, exposes status
- **Microagents** (Dramatiq workers): Planner → Codegen → Runner → Debugger → Tester → Deployer → Committer → Archivist
- **Sandbox Runner**: Executes generated Python in containers with network allowlists
- **Git Integration**: Immutable audit trail with auto-commit and PR creation
- **VS Code Integration**: Read-only workspace viewer with proper extensions

### Security Features

- 🔒 **Sandboxed execution** with network allowlists (only api.tavily.com)
- 🛡️ **Templated code generation** (no arbitrary code execution)
- 📝 **Immutable audit trail** (all plans, code, reports in Git)
- 🔐 **PII redaction** points and policy enforcement
- 👥 **Approval-only workflow** (no direct code execution)

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables

```bash
export WORKSPACES_ROOT=/srv/workspaces
export BUS_DIR=/srv/bus
export TAVILY_API_KEY=tvly-********************************
export GIT_REMOTE_URL=https://github.com/your-org/workspace-repo.git
```

### 3. Run Demo

```bash
python demo.py
```

This will:
- Create a demo workspace
- Generate sample company data
- Execute the complete microagent pipeline
- Show enriched results with website/pricing/support data

### 4. Start API Server

```bash
uvicorn orchestrator.app:app --host 0.0.0.0 --port 8080
```

### 5. Start Workers (Production)

```bash
# Install Redis for Dramatiq
# pip install redis
# dramatiq workers.agents
```

## 📡 API Usage

### Create Workspace
```bash
curl -X POST "http://localhost:8080/workspaces" \
  -F "name=my-project" \
  -F "owner=john.doe"
```

### Upload Data
```bash
curl -X POST "http://localhost:8080/workspaces/my-project/upload" \
  -F "file=@companies.xlsx"
```

### Submit Intent
```bash
curl -X POST "http://localhost:8080/workspaces/my-project/intents" \
  -H "Content-Type: application/json" \
  -d '{
    "workspace_name": "my-project",
    "intent": "For each company, get website and support email using Tavily",
    "inputs": [{"type":"file","path":"data/uploads/companies.xlsx"}],
    "constraints": {"pii": "redact-before-external"},
    "acceptance": {"new_columns": ["website","support_email"]}
  }'
```

### Approve Plan
```bash
curl -X POST "http://localhost:8080/workspaces/my-project/approve" \
  -H "Content-Type: application/json" \
  -d '{"plan_id": "plan_abc123", "approve": true}'
```

## 📁 Workspace Structure

```
workspace-<project>/
├── data/
│   ├── uploads/          # Input files
│   ├── outputs/          # Generated results
│   └── intermediate/     # Temp processing files
├── scripts/
│   ├── job_<id>.py      # Generated Python scripts
│   ├── helpers/         # Reusable utilities
│   └── requirements.lock
├── context/
│   ├── manifest.json    # Workspace metadata
│   ├── plans/           # Execution plans
│   ├── decisions/       # Human-readable patches
│   ├── reports/         # Execution reports
│   └── conversations/   # Chat history
├── docs/
│   ├── README.md
│   └── CHANGELOG.md
├── .vscode/             # VS Code configuration
└── workspace.json       # Workspace metadata
```

## 🔧 Tools Integration

### Supported Data Sources
- **Files**: CSV, Excel, TXT (with encoding fallbacks)
- **Web Intelligence**: Tavily Search + Crawl
- **Storage**: Local disk, S3/GCS (configurable)

### Supported Operations
- `infer_website_via_tavily_search(company_name)`
- `crawl_for_pricing_and_support(website)`
- Data enrichment, validation, and export

## 🐳 Production Deployment

### Docker Sandbox
```dockerfile
FROM python:3.11-slim
RUN pip install pandas openpyxl tavily-python requests
USER 1000:1000
WORKDIR /work
```

### Kubernetes
```yaml
apiVersion: v1
kind: Pod
spec:
  securityContext:
    runAsNonRoot: true
    readOnlyRootFilesystem: true
  containers:
  - name: runner
    image: workspace-runner:latest
    resources:
      limits:
        memory: "512Mi"
        cpu: "500m"
```

### Network Policy
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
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
```

## 🔍 Monitoring & Observability

### Reports Generated
- `{job_id}_plan.json` - Execution plan
- `{job_id}_code.json` - Generated script + SHA256
- `{job_id}_run.json` - Execution stdout/stderr
- `{job_id}_test.json` - Output validation results
- `{job_id}_deploy.json` - Environment lock info
- `{job_id}_commit.json` - Git commit details

### Metrics to Track
- Jobs per hour/day
- Success/failure rates
- Tavily API usage
- Runtime distributions
- Error categories

## 🛠️ Development

### Adding New Operations
1. Extend the code template in `workers/agents.py`
2. Add helper functions in `scripts/helpers/`
3. Update the planner to recognize new intent patterns
4. Add tests and validation logic

### Adding New Data Sources
1. Create new helper module (e.g., `scripts/helpers/database_ops.py`)
2. Update `io.py` for new formats
3. Add network allowlist entries
4. Update sandbox container with new dependencies

### Extending Security
1. Add PII detection patterns
2. Implement data classification
3. Add policy engine integration (OPA)
4. Enhance network controls

## 📚 Examples

See the `demo.py` script for a complete working example that:
- Creates a workspace
- Uploads sample company data
- Executes the enrichment pipeline
- Shows results and audit trail

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all security checks pass
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

---

**Security Note**: This system is designed with security-first principles. All code execution happens in sandboxed environments with network allowlists, and all operations are logged for audit purposes. Never bypass the approval workflow in production.
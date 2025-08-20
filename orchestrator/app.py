from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import shutil, uuid, json, os, pathlib, datetime, sys

# Add parent directory to path for imports
sys.path.append(str(pathlib.Path(__file__).parent.parent))

from tools.init_workspace import init_workspace
from bus import events

ROOT = os.environ.get("WORKSPACES_ROOT", "/srv/workspaces")

app = FastAPI(title="Workspace Orchestrator", version="1.0.0")

# Add CORS middleware for web access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files after API routes
static_path = pathlib.Path(__file__).parent.parent / "static"

class Intent(BaseModel):
    workspace_name: str
    intent: str
    inputs: List[dict]
    constraints: dict = {}
    acceptance: dict = {}

@app.get("/api")
def api_root():
    return {"message": "Workspace Orchestrator API", "version": "1.0.0"}

@app.get("/health")
def health():
    return {"status": "healthy", "timestamp": datetime.datetime.utcnow().isoformat() + "Z"}

@app.post("/workspaces")
def create_workspace(name: str = Form(...), owner: str = Form(...)):
    path = pathlib.Path(ROOT) / name
    if path.exists():
        raise HTTPException(409, "Workspace already exists")
    meta = init_workspace(str(path), owner)
    return {"ok": True, "workspace": meta, "path": str(path)}

@app.get("/workspaces")
def list_workspaces():
    root_path = pathlib.Path(ROOT)
    if not root_path.exists():
        return {"workspaces": []}
    
    workspaces = []
    for ws_dir in root_path.iterdir():
        if ws_dir.is_dir() and (ws_dir / "workspace.json").exists():
            try:
                meta = json.loads((ws_dir / "workspace.json").read_text())
                workspaces.append(meta)
            except Exception:
                continue
    return {"workspaces": workspaces}

@app.get("/workspaces/{ws}")
def get_workspace(ws: str):
    wsdir = pathlib.Path(ROOT) / ws
    if not wsdir.exists():
        raise HTTPException(404, "Workspace not found")
    
    meta_file = wsdir / "workspace.json"
    if not meta_file.exists():
        raise HTTPException(404, "Workspace metadata not found")
    
    meta = json.loads(meta_file.read_text())
    
    # Add manifest info
    manifest_file = wsdir / "context/manifest.json"
    if manifest_file.exists():
        manifest = json.loads(manifest_file.read_text())
        meta["manifest"] = manifest
    
    return meta

@app.post("/workspaces/{ws}/upload")
def upload_file(ws: str, file: UploadFile = File(...)):
    wdir = pathlib.Path(ROOT) / ws / "data/uploads"
    wdir.mkdir(parents=True, exist_ok=True)
    dest = wdir / file.filename
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    return {"ok": True, "path": f"data/uploads/{file.filename}", "filename": file.filename}

@app.post("/workspaces/{ws}/intents")
def submit_intent(ws: str, intent: Intent):
    wsdir = pathlib.Path(ROOT) / ws
    if not wsdir.exists():
        raise HTTPException(404, "Workspace not found")
    job_id = f"job_{uuid.uuid4().hex[:8]}"
    plan_preview = {
        "plan_id": f"plan_{uuid.uuid4().hex[:6]}",
        "inputs": intent.inputs,
        "ops": ["infer_website_via_tavily_search(company_name)", "crawl_for_pricing_and_support(website)"],
        "outputs": [{"path":"data/outputs/enriched.csv","format":"csv"}],
        "quotas": {"tavily_max_requests": 300, "qps": 2},
        "policies": intent.constraints,
        "estimates": {"rows":"auto", "credits":"est", "runtime_minutes":"est"},
        "intent_text": intent.intent
    }
    # store draft plan
    plan_path = wsdir / "context/plans" / f"{plan_preview['plan_id']}.preview.json"
    plan_path.write_text(json.dumps(plan_preview, indent=2), encoding="utf-8")

    # emit plan.created
    events.emit("plan.created", {
        "workspace_id": ws, "job_id": job_id, "plan": plan_preview,
        "ts": datetime.datetime.utcnow().isoformat()+"Z"
    })
    return {"ok": True, "job_id": job_id, "plan_preview": plan_preview}

class Approval(BaseModel):
    plan_id: str
    approve: bool = True

@app.post("/workspaces/{ws}/approve")
def approve_plan(ws: str, body: Approval):
    wsdir = pathlib.Path(ROOT) / ws
    preview_path = wsdir / "context/plans" / f"{body.plan_id}.preview.json"
    if not preview_path.exists():
        raise HTTPException(404, "Plan preview not found")
    plan = json.loads(preview_path.read_text())
    # finalize plan
    final_path = wsdir / "context/plans" / f"{body.plan_id}.json"
    final_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    preview_path.unlink(missing_ok=True)
    # queue microagent pipeline
    events.emit("plan.approved", {"workspace_id": ws, "job_id": f"job_for_{body.plan_id}",
                                  "plan": plan})
    return {"ok": True, "queued": True, "plan_id": body.plan_id}

@app.get("/workspaces/{ws}/plans")
def list_plans(ws: str):
    wsdir = pathlib.Path(ROOT) / ws
    if not wsdir.exists():
        raise HTTPException(404, "Workspace not found")
    
    plans_dir = wsdir / "context/plans"
    plans = []
    
    if plans_dir.exists():
        for plan_file in plans_dir.glob("*.json"):
            if not plan_file.name.endswith(".preview.json"):
                try:
                    plan = json.loads(plan_file.read_text())
                    plan["file"] = plan_file.name
                    plans.append(plan)
                except Exception:
                    continue
    
    return {"plans": plans}

@app.get("/workspaces/{ws}/reports")
def list_reports(ws: str):
    wsdir = pathlib.Path(ROOT) / ws
    if not wsdir.exists():
        raise HTTPException(404, "Workspace not found")
    
    reports_dir = wsdir / "context/reports"
    reports = []
    
    if reports_dir.exists():
        for report_file in reports_dir.glob("*.json"):
            try:
                report = json.loads(report_file.read_text())
                report["file"] = report_file.name
                reports.append(report)
            except Exception:
                continue
    
    return {"reports": reports}

# Mount static files at the end to avoid interfering with API routes
if static_path.exists():
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")
    app.mount("/", StaticFiles(directory=str(static_path), html=True), name="root")
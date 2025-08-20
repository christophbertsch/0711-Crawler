import os, json, pathlib, datetime

def ws_path(ws: str) -> pathlib.Path:
    root = os.environ.get("WORKSPACES_ROOT", "/srv/workspaces")
    return pathlib.Path(root) / ws

def write_report(ws: str, job_id: str, name: str, data: dict):
    p = ws_path(ws) / "context/reports" / f"{job_id}_{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return str(p)

def append_decision(ws: str, text: str):
    d = ws_path(ws) / "context/decisions" / f"{datetime.datetime.utcnow().date()}_notes.md"
    d.parent.mkdir(parents=True, exist_ok=True)
    old = d.read_text(encoding="utf-8") if d.exists() else ""
    d.write_text(old + "\n\n" + text, encoding="utf-8")
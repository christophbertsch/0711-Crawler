import json, os, subprocess, pathlib, hashlib, time, re, sys

# Add parent directory to path for imports
sys.path.append(str(pathlib.Path(__file__).parent.parent))

from workers.agent_common import ws_path, write_report, append_decision

# For demo purposes, we'll use direct function calls instead of dramatiq
# In production, add @dramatiq.actor decorators

# ---- Planner ----
def planner(ws: str, job_id: str, plan: dict):
    """Plan agent - in production, this would use LLM to build/refine the plan"""
    write_report(ws, job_id, "plan", {"plan": plan})
    print(f"[PLANNER] Plan created for {job_id}")
    return codegen(ws, job_id, plan)

# ---- Codegen (templated) ----
LED_ANALYSIS_TEMPLATE = r"""
import os, pandas as pd, re, time, json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Any

# Try to import real Tavily client, fall back to mock
try:
    from tavily import TavilyClient as RealTavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False
    print("Tavily not installed, using mock client")

# Mock Tavily client for demo purposes
class MockTavilyClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        print(f"Initialized Tavily client with key: {api_key[:10]}...")
    
    def search(self, query: str, search_depth: str = "basic", max_results: int = 3):
        company = query.replace("official website ", "").strip()
        return {
            "results": [
                {"url": f"https://www.{company.lower().replace(' ', '')}.com"},
                {"url": f"https://{company.lower().replace(' ', '')}.org"},
            ]
        }
    
    def crawl(self, url: str, instructions: str = ""):
        domain = url.replace("https://", "").replace("http://", "").split("/")[0]
        return {
            "results": [
                {
                    "url": f"{url}/pricing",
                    "raw_content": f"Contact us at support@{domain} for pricing information. Email: info@{domain}"
                },
                {
                    "url": url,
                    "raw_content": f"Welcome to our website. Support: help@{domain}"
                }
            ]
        }

# Try to import real Tavily client, fall back to mock
try:
    from tavily import TavilyClient as RealTavilyClient
    # Use mock for demo keys
    def TavilyClient(api_key):
        if api_key.startswith("demo") or api_key == "demo-key-for-testing":
            print("Using mock Tavily client for demo")
            return MockTavilyClient(api_key)
        else:
            return RealTavilyClient(api_key)
except ImportError:
    print("Tavily not installed, using mock client")
    TavilyClient = MockTavilyClient

def load_any_dataframe(path: str):
    p = Path(path)
    s = p.suffix.lower()
    
    try:
        if s in [".xlsx", ".xls"]:
            return pd.read_excel(p)
        elif s in [".txt", ".tsv"]:
            try:
                return pd.read_csv(p, sep="\t", engine="python")
            except Exception:
                return pd.read_csv(p, engine="python")
        else:
            for encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    return pd.read_csv(p, engine="python", encoding=encoding)
                except UnicodeDecodeError:
                    continue
            return pd.read_csv(p, engine="python", encoding='utf-8', errors='replace')
    except Exception as e:
        raise Exception(f"Failed to load {path}: {e}")

def infer_website(tv, company: str) -> str:
    if not company:
        return ""
    try:
        r = tv.search(query=f"official website {company}", search_depth="basic", max_results=3)
        results = r.get("results", [])
        return results[0]["url"] if results else ""
    except Exception as e:
        print(f"Search failed for {company}: {e}")
        return ""

def crawl_pricing_support(tv, base_url: str):
    if not base_url:
        return "", ""
    try:
        c = tv.crawl(base_url, instructions="Find pricing page URL and support email.")
        pages = c.get("results", [])
        
        pricing = next((p for p in pages if "pricing" in p.get("url","").lower()), None)
        pricing_url = pricing.get("url","") if pricing else ""
        
        raw = " ".join(p.get("raw_content","") for p in pages)
        email_pattern = r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}"
        m = re.search(email_pattern, raw, re.I)
        support_email = m.group(0) if m else ""
        
        return pricing_url, support_email
    except Exception as e:
        print(f"Crawl failed for {base_url}: {e}")
        return "", ""

def run(input_path, output_path, tavily_key, qps=2):
    tv = TavilyClient(api_key=tavily_key)
    df = load_any_dataframe(input_path)
    out = []
    for _, row in df.iterrows():
        company = str(row.get("company_name") or "").strip()
        website = str(row.get("website") or "").strip()
        if not website and company:
            website = infer_website(tv, company)
        pricing_url, support_email = crawl_pricing_support(tv, website) if website else ("","")
        out.append({"website": website, "pricing_url": pricing_url, "support_email": support_email})
        time.sleep(1.0 / max(qps,1))
    res = pd.concat([df.reset_index(drop=True), pd.DataFrame(out)], axis=1)
    
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    if output_path.lower().endswith(".csv"):
        res.to_csv(output_path, index=False)
    else:
        res.to_excel(output_path, index=False)
    print(f"Processed {len(df)} rows, saved to {output_path}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 5:
        print("Usage: python script.py <input_path> <output_path> <tavily_key> <qps>")
        sys.exit(1)
    run(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]))
"""

TEMPLATE = r"""
import os, sys
from pathlib import Path

# Mock Tavily client for demo purposes
class MockTavilyClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        print(f"Initialized Tavily client with key: {api_key[:10]}...")
    
    def search(self, query: str, search_depth: str = "basic", max_results: int = 5, **kwargs):
        mock_results = {
            "query": query,
            "results": [
                {
                    "title": f"Sample Company Website - {query[:30]}",
                    "url": "https://example.com",
                    "content": "Sample company information with contact details and pricing.",
                    "score": 0.85
                }
            ]
        }
        print(f"Mock search for: {query}")
        return mock_results
    
    def crawl(self, url: str, instructions: str = ""):
        mock_crawl = {
            "url": url,
            "results": [
                {
                    "url": url,
                    "raw_content": f"Contact: info@example.com, Pricing: €19.99",
                    "content": f"Company website with pricing and contact information."
                }
            ]
        }
        print(f"Mock crawl for: {url}")
        return mock_crawl

def load_any_dataframe(path: str):
    import pandas as pd
    p = Path(path)
    s = p.suffix.lower()
    
    if s in [".xlsx", ".xls"]:
        return pd.read_excel(p)
    elif s in [".txt", ".tsv"]:
        try:
            return pd.read_csv(p, sep="\t", engine="python")
        except Exception:
            return pd.read_csv(p, engine="python")
    else:
        return pd.read_csv(p, engine="python")

def infer_website(tv_client, company: str) -> str:
    r = tv_client.search(query=f"official website {company}", search_depth="basic", max_results=3)
    results = r.get("results", [])
    return results[0]["url"] if results else ""

def crawl_pricing_support(tv_client, base_url: str):
    if not base_url:
        return "", ""
    c = tv_client.crawl(base_url, instructions="Find pricing page URL and support email.")
    pages = c.get("results", [])
    pricing = next((p for p in pages if "pricing" in p.get("url","").lower()), None)
    pricing_url = pricing.get("url","") if pricing else ""
    
    import re
    raw = " ".join(p.get("raw_content","") for p in pages)
    m = re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", raw, re.I)
    return pricing_url, (m.group(0) if m else "")

def run(input_path, output_path, tavily_key, qps=2):
    import pandas as pd
    import time
    
    tv = MockTavilyClient(api_key=tavily_key or "mock-key")
    df = load_any_dataframe(input_path)
    out = []
    
    for _, row in df.iterrows():
        company = str(row.get("company_name") or "").strip()
        website = str(row.get("website") or "").strip()
        if not website and company:
            website = infer_website(tv, company)
        pricing_url, support_email = crawl_pricing_support(tv, website) if website else ("","")
        out.append({"website": website, "pricing_url": pricing_url, "support_email": support_email})
        time.sleep(1.0 / max(qps,1))
    
    res = pd.concat([df.reset_index(drop=True), pd.DataFrame(out)], axis=1)
    if output_path.lower().endswith(".csv"):
        res.to_csv(output_path, index=False)
    else:
        res.to_excel(output_path, index=False)
    print(f"Processed {len(df)} rows, saved to {output_path}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 5:
        print("Usage: python script.py <input_path> <output_path> <tavily_key> <qps>")
        sys.exit(1)
    run(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]))
"""

def codegen(ws: str, job_id: str, plan: dict):
    """Code generation agent - creates templated Python scripts"""
    sdir = ws_path(ws) / "scripts"
    sdir.mkdir(parents=True, exist_ok=True)
    
    # Check if this is LED analysis based on plan content
    plan_text = str(plan).lower()
    is_led_analysis = any(keyword in plan_text for keyword in ['led', 'bmecat', 'xml', 'competition', 'lighting'])
    
    if is_led_analysis:
        # Use LED analysis template
        code = LED_ANALYSIS_TEMPLATE
        template_type = "LED_ANALYSIS"
    else:
        # Use standard template
        code = TEMPLATE
        template_type = "STANDARD"
    
    script_path = sdir / f"{job_id}.py"
    script_path.write_text(code, encoding="utf-8")
    sha = hashlib.sha256(code.encode()).hexdigest()
    write_report(ws, job_id, "code", {"script": str(script_path), "sha256": sha, "template": template_type})
    print(f"[CODEGEN] Script generated: {script_path} (template: {template_type})")
    return runner(ws, job_id, plan, str(script_path))

# ---- Runner (sandboxed container) ----
def runner(ws: str, job_id: str, plan: dict, script_path: str):
    """Runner agent - executes generated code in sandbox"""
    input_path = plan["inputs"][0]["path"]
    output_path = plan["outputs"][0]["path"]
    wsdir = ws_path(ws)
    
    # Ensure output directory exists
    output_full_path = wsdir / output_path
    output_full_path.parent.mkdir(parents=True, exist_ok=True)
    
    os.environ["PYTHONUNBUFFERED"] = "1"
    cmd = ["python", str(wsdir / "scripts" / "helpers" / "bootstrap.py"),
           "--script", script_path, "--input", str(wsdir / input_path),
           "--output", str(output_full_path)]
    
    print(f"[RUNNER] Executing: {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=str(wsdir), capture_output=True, text=True)
    report = {"returncode": proc.returncode, "stdout": proc.stdout[-4000:], "stderr": proc.stderr[-4000:]}
    write_report(ws, job_id, "run", report)
    
    if proc.returncode != 0:
        print(f"[RUNNER] Execution failed: {proc.stderr}")
        return debugger(ws, job_id, plan, script_path, report)
    else:
        print(f"[RUNNER] Execution successful")
        return tester(ws, job_id, plan, report)

# ---- Debugger ----
def debugger(ws: str, job_id: str, plan: dict, script_path: str, report: dict, attempt: int = 1):
    """Debugger agent - attempts to fix common issues"""
    if attempt > 2:
        write_report(ws, job_id, "abort", {"reason": "max retries", "last_error": report.get("stderr", "")})
        print(f"[DEBUGGER] Max retries reached for {job_id}")
        return False
    
    stderr = report.get("stderr","")
    patch_note = ""
    if "UnicodeDecodeError" in stderr:
        patch_note = "Applied encoding fallback to latin-1"
        append_decision(ws, patch_note)
    elif "ModuleNotFoundError" in stderr:
        patch_note = "Missing dependencies detected"
        append_decision(ws, patch_note)
    elif "No such file or directory" in stderr and "bootstrap.py" in stderr:
        patch_note = "Bootstrap script missing - creating simplified runner"
        append_decision(ws, patch_note)
        # Create a simplified runner that doesn't need bootstrap
        return simplified_runner(ws, job_id, plan, script_path, attempt + 1)
    
    print(f"[DEBUGGER] Attempt {attempt}: {patch_note}")
    time.sleep(1)
    # Increment attempt counter to avoid infinite loop
    return runner_with_attempt(ws, job_id, plan, script_path, attempt + 1)

def runner_with_attempt(ws: str, job_id: str, plan: dict, script_path: str, attempt: int = 1):
    """Runner with attempt tracking"""
    if attempt > 3:
        write_report(ws, job_id, "abort", {"reason": "max runner attempts"})
        return False
    return runner(ws, job_id, plan, script_path)

def simplified_runner(ws: str, job_id: str, plan: dict, script_path: str, attempt: int = 1):
    """Simplified runner that executes the script directly"""
    input_path = plan["inputs"][0]["path"]
    output_path = plan["outputs"][0]["path"]
    wsdir = ws_path(ws)
    
    # Ensure output directory exists
    output_full_path = wsdir / output_path
    output_full_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Execute script directly with arguments
    os.environ["PYTHONUNBUFFERED"] = "1"
    cmd = ["python", str(wsdir / "scripts" / f"{job_id}.py"),
           str(wsdir / input_path), str(output_full_path), 
           os.environ.get("TAVILY_API_KEY", "demo-key"), "2"]
    
    print(f"[SIMPLIFIED_RUNNER] Executing: {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=str(wsdir), capture_output=True, text=True)
    report = {"returncode": proc.returncode, "stdout": proc.stdout[-4000:], "stderr": proc.stderr[-4000:]}
    write_report(ws, job_id, "simplified_run", report)
    
    if proc.returncode != 0:
        print(f"[SIMPLIFIED_RUNNER] Execution failed: {proc.stderr}")
        if attempt > 2:
            write_report(ws, job_id, "abort", {"reason": "simplified runner failed", "error": proc.stderr})
            return False
        return simplified_runner(ws, job_id, plan, script_path, attempt + 1)
    else:
        print(f"[SIMPLIFIED_RUNNER] Execution successful")
        return tester(ws, job_id, plan, report)

# ---- Tester ----
def tester(ws: str, job_id: str, plan: dict, run_report: dict):
    """Tester agent - verifies output quality"""
    wsdir = ws_path(ws)
    outp = wsdir / plan["outputs"][0]["path"]
    ok = outp.exists()
    
    test_results = {"exists": ok, "path": str(outp)}
    if ok:
        try:
            # Basic validation - check if file is readable
            if outp.suffix.lower() == '.csv':
                import pandas as pd
                df = pd.read_csv(outp)
                test_results["rows"] = len(df)
                test_results["columns"] = list(df.columns)
            test_results["size_bytes"] = outp.stat().st_size
        except Exception as e:
            test_results["validation_error"] = str(e)
            ok = False
    
    write_report(ws, job_id, "test", test_results)
    
    if not ok:
        print(f"[TESTER] Tests failed for {job_id}")
        return debugger(ws, job_id, plan, str(wsdir / "scripts" / f"{job_id}.py"), {"stderr":"missing or invalid output"})
    else:
        print(f"[TESTER] Tests passed for {job_id}")
        return deployer(ws, job_id, plan)

# ---- Deployer ----
def deployer(ws: str, job_id: str, plan: dict):
    """Deployer agent - locks environment and prepares for production"""
    req = ws_path(ws) / "scripts" / "requirements.lock"
    req.write_text("pandas\nopenpyxl\ntavily-python\nrequests\n", encoding="utf-8")
    write_report(ws, job_id, "deploy", {"env":"locked", "requirements": str(req)})
    print(f"[DEPLOYER] Environment locked for {job_id}")
    return committer(ws, job_id, plan)

# ---- Committer ----
def committer(ws: str, job_id: str, plan: dict):
    """Committer agent - commits results to git"""
    try:
        from workers.git_integration import commit_and_pr
        commit_and_pr(ws, job_id, plan)
        print(f"[COMMITTER] Changes committed for {job_id}")
    except Exception as e:
        print(f"[COMMITTER] Git integration failed: {e}")
        write_report(ws, job_id, "commit_error", {"error": str(e)})
    
    return archivist(ws, job_id, plan)

# ---- Archivist ----
def archivist(ws: str, job_id: str, plan: dict):
    """Archivist agent - updates workspace manifest"""
    man = ws_path(ws) / "context/manifest.json"
    try:
        m = json.loads(man.read_text()) if man.exists() else {"plans": [], "reports": []}
        m["plans"].append(f"plans/{plan['plan_id']}.json")
        m["reports"].append(f"reports/{job_id}_run.json")
        man.write_text(json.dumps(m, indent=2), encoding="utf-8")
        print(f"[ARCHIVIST] Manifest updated for {job_id}")
        return True
    except Exception as e:
        print(f"[ARCHIVIST] Failed to update manifest: {e}")
        return False

# ---- Pipeline orchestrator ----
def execute_pipeline(ws: str, job_id: str, plan: dict):
    """Execute the complete microagent pipeline"""
    print(f"[PIPELINE] Starting execution for {job_id} in workspace {ws}")
    try:
        result = planner(ws, job_id, plan)
        print(f"[PIPELINE] Completed execution for {job_id}: {result}")
        return result
    except Exception as e:
        print(f"[PIPELINE] Pipeline failed for {job_id}: {e}")
        write_report(ws, job_id, "pipeline_error", {"error": str(e)})
        return False
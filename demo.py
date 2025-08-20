#!/usr/bin/env python3
"""
Demo script for the Workspace Orchestrator system.
This demonstrates the complete workflow from workspace creation to job execution.
"""

import os, sys, json, pathlib, time
import pandas as pd

# Add current directory to path for imports
sys.path.append(str(pathlib.Path(__file__).parent))

from tools.init_workspace import init_workspace
from workers.agents import execute_pipeline

def setup_demo_environment():
    """Set up demo environment variables"""
    # Use consistent paths with the agents
    os.environ["WORKSPACES_ROOT"] = "/tmp/demo_workspaces"
    os.environ["BUS_DIR"] = "/tmp/demo_bus"
    os.environ["TAVILY_API_KEY"] = "demo-key-for-testing"
    
    # Create directories
    pathlib.Path(os.environ["WORKSPACES_ROOT"]).mkdir(parents=True, exist_ok=True)
    pathlib.Path(os.environ["BUS_DIR"]).mkdir(parents=True, exist_ok=True)

def create_demo_data():
    """Create sample company data for testing"""
    companies = [
        {"company_name": "Acme Corp", "industry": "Technology"},
        {"company_name": "Global Solutions Inc", "industry": "Consulting"},
        {"company_name": "TechStart LLC", "industry": "Software"},
    ]
    
    df = pd.DataFrame(companies)
    return df

def run_demo():
    """Run the complete demo workflow"""
    print("🚀 Starting Workspace Orchestrator Demo")
    print("=" * 50)
    
    # Setup
    setup_demo_environment()
    
    # 1. Create workspace
    print("\n1. Creating demo workspace...")
    workspace_name = "demo-workspace"
    workspace_path = f"{os.environ['WORKSPACES_ROOT']}/{workspace_name}"
    
    meta = init_workspace(workspace_path, "demo-user")
    print(f"✅ Workspace created: {meta['workspace_id']}")
    print(f"   Path: {workspace_path}")
    
    # 2. Create demo data
    print("\n2. Creating demo data...")
    demo_data = create_demo_data()
    data_path = pathlib.Path(workspace_path) / "data/uploads/companies.xlsx"
    demo_data.to_excel(data_path, index=False)
    print(f"✅ Demo data created: {data_path}")
    print(f"   Companies: {len(demo_data)}")
    
    # 3. Create helper files
    print("\n3. Setting up helper files...")
    helpers_dir = pathlib.Path(workspace_path) / "scripts/helpers"
    
    # Copy helper files to workspace
    import shutil
    source_helpers = pathlib.Path(__file__).parent / "scripts/helpers"
    for helper_file in source_helpers.glob("*.py"):
        shutil.copy2(helper_file, helpers_dir)
    
    print(f"✅ Helper files copied to workspace")
    
    # 4. Create and execute plan
    print("\n4. Creating execution plan...")
    plan = {
        "plan_id": "demo_plan_001",
        "inputs": [{"path": "data/uploads/companies.xlsx", "format": "xlsx"}],
        "ops": ["infer_website_via_tavily_search(company_name)", "crawl_for_pricing_and_support(website)"],
        "outputs": [{"path": "data/outputs/companies_enriched.csv", "format": "csv"}],
        "quotas": {"tavily_max_requests": 10, "qps": 1},
        "policies": {"pii_redaction": False, "egress_allowlist": ["api.tavily.com"]},
        "estimates": {"rows": len(demo_data), "credits": 20, "runtime_minutes": 2},
        "intent_text": "Enrich company data with website, pricing URL, and support email using Tavily Search+Crawl"
    }
    
    job_id = "demo_job_001"
    print(f"✅ Plan created: {plan['plan_id']}")
    
    # 5. Execute pipeline
    print("\n5. Executing microagent pipeline...")
    print("   This will run: Planner → Codegen → Runner → Debugger → Tester → Deployer → Committer → Archivist")
    
    result = execute_pipeline(workspace_name, job_id, plan)
    
    if result:
        print("✅ Pipeline executed successfully!")
        
        # 6. Show results
        print("\n6. Results:")
        output_path = pathlib.Path(workspace_path) / plan["outputs"][0]["path"]
        if output_path.exists():
            try:
                result_df = pd.read_csv(output_path)
                print(f"   📊 Output file: {output_path}")
                print(f"   📈 Rows processed: {len(result_df)}")
                print(f"   📋 Columns: {list(result_df.columns)}")
                print("\n   Sample data:")
                print(result_df.head().to_string(index=False))
            except Exception as e:
                print(f"   ❌ Error reading output: {e}")
        
        # Show reports
        reports_dir = pathlib.Path(workspace_path) / "context/reports"
        if reports_dir.exists():
            reports = list(reports_dir.glob(f"{job_id}_*.json"))
            print(f"\n   📋 Reports generated: {len(reports)}")
            for report in reports:
                print(f"      - {report.name}")
    else:
        print("❌ Pipeline execution failed!")
    
    print(f"\n🎉 Demo completed!")
    print(f"📁 Workspace location: {workspace_path}")
    print(f"🔍 Explore the generated files to see the complete audit trail")

if __name__ == "__main__":
    run_demo()
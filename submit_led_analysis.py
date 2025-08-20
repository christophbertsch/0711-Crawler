#!/usr/bin/env python3
"""
Submit LED Competition Analysis Intent to Workspace Orchestrator
"""

import requests
import json

def submit_led_analysis_intent():
    """Submit the LED competition analysis intent"""
    
    intent_data = {
        "workspace_name": "led-competition-analysis",
        "intent": "Extract all LED products from the BMEcat XML file and use Tavily API to research the largest online stores for LED lights in Europe. Analyze competition, pricing, and market positioning. Generate comprehensive competitive intelligence report.",
        "inputs": [
            {
                "type": "file",
                "path": "data/uploads/BMEcat_ISOLED_2025-05-06 2.xml",
                "format": "xml",
                "description": "BMEcat product catalog with LED lighting products"
            }
        ],
        "constraints": {
            "pii": "redact-before-external",
            "egress_allowlist": ["api.tavily.com"],
            "api_keys": {
                "tavily": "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"
            }
        },
        "acceptance": {
            "outputs_required": [
                "led_products.csv",
                "competitor_analysis.json", 
                "competition_report.json"
            ],
            "min_competitors_analyzed": 10,
            "research_depth": "advanced"
        }
    }
    
    print("🚀 Submitting LED Competition Analysis Intent...")
    print("=" * 60)
    
    try:
        # Submit intent
        response = requests.post(
            "http://localhost:8080/workspaces/led-competition-analysis/intents",
            json=intent_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Intent submitted successfully!")
            print(f"📋 Job ID: {result.get('job_id')}")
            print(f"📋 Plan ID: {result.get('plan_preview', {}).get('plan_id')}")
            
            # Display plan preview
            plan = result.get('plan_preview', {})
            print("\n📊 Plan Preview:")
            print(f"  📥 Inputs: {len(plan.get('inputs', []))}")
            print(f"  ⚙️  Operations: {len(plan.get('ops', []))}")
            print(f"  📤 Outputs: {len(plan.get('outputs', []))}")
            
            print("\n🔧 Planned Operations:")
            for i, op in enumerate(plan.get('ops', []), 1):
                print(f"  {i}. {op}")
            
            print("\n📈 Estimates:")
            estimates = plan.get('estimates', {})
            for key, value in estimates.items():
                print(f"  {key}: {value}")
            
            # Now approve the plan
            print("\n🔄 Auto-approving plan...")
            approval_data = {
                "plan_id": plan.get('plan_id'),
                "approve": True
            }
            
            approval_response = requests.post(
                "http://localhost:8080/workspaces/led-competition-analysis/approve",
                json=approval_data,
                headers={"Content-Type": "application/json"}
            )
            
            if approval_response.status_code == 200:
                print("✅ Plan approved! Execution started.")
                print("\n🔍 Monitor progress at: http://localhost:8080")
                print("📁 Results will be saved to the workspace")
            else:
                print(f"❌ Failed to approve plan: {approval_response.text}")
            
        else:
            print(f"❌ Failed to submit intent: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error submitting intent: {e}")

if __name__ == "__main__":
    submit_led_analysis_intent()
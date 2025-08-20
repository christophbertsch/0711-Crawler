from typing import Tuple
import re

# Mock Tavily client for demo purposes
class MockTavilyClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        print(f"Initialized Tavily client with key: {api_key[:10]}...")
    
    def search(self, query: str, search_depth: str = "basic", max_results: int = 3):
        """Mock search - returns demo results"""
        company = query.replace("official website ", "").strip()
        return {
            "results": [
                {"url": f"https://www.{company.lower().replace(' ', '')}.com"},
                {"url": f"https://{company.lower().replace(' ', '')}.org"},
            ]
        }
    
    def crawl(self, url: str, instructions: str = ""):
        """Mock crawl - returns demo content"""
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
    from tavily import TavilyClient
except ImportError:
    print("Tavily not installed, using mock client")
    TavilyClient = MockTavilyClient

def infer_website(tv, company: str) -> str:
    """Infer company website using Tavily search"""
    if not company:
        return ""
    
    try:
        r = tv.search(query=f"official website {company}", search_depth="basic", max_results=3)
        results = r.get("results", [])
        return results[0]["url"] if results else ""
    except Exception as e:
        print(f"Search failed for {company}: {e}")
        return ""

def crawl_pricing_support(tv, base_url: str) -> Tuple[str, str]:
    """Crawl website for pricing and support information"""
    if not base_url:
        return "", ""
    
    try:
        c = tv.crawl(base_url, instructions="Find pricing page URL and support email.")
        pages = c.get("results", [])
        
        # Look for pricing URL
        pricing = next((p for p in pages if "pricing" in p.get("url","").lower()), None)
        pricing_url = pricing.get("url","") if pricing else ""
        
        # Extract email from content
        raw = " ".join(p.get("raw_content","") for p in pages)
        email_pattern = r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}"
        m = re.search(email_pattern, raw, re.I)
        support_email = m.group(0) if m else ""
        
        return pricing_url, support_email
    except Exception as e:
        print(f"Crawl failed for {base_url}: {e}")
        return "", ""
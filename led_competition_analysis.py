#!/usr/bin/env python3
"""
LED Competition Analysis Script
Extracts products from BMEcat XML and researches European LED market competition using Tavily
"""

import os
import xml.etree.ElementTree as ET
import pandas as pd
import json
import time
from pathlib import Path
from typing import List, Dict, Any
from tavily import TavilyClient

# Set up Tavily API
TAVILY_API_KEY = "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"
tv = TavilyClient(api_key=TAVILY_API_KEY)

def extract_products_from_bmecat(xml_file: str) -> List[Dict[str, Any]]:
    """Extract product information from BMEcat XML file"""
    print(f"📄 Parsing BMEcat XML file: {xml_file}")
    
    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()
        
        products = []
        
        # Find all PRODUCT elements
        for product in root.findall('.//PRODUCT'):
            product_data = {}
            
            # Basic product info
            supplier_pid = product.find('SUPPLIER_PID')
            if supplier_pid is not None:
                product_data['supplier_pid'] = supplier_pid.text
            
            # Product details
            details = product.find('PRODUCT_DETAILS')
            if details is not None:
                desc_short = details.find('DESCRIPTION_SHORT')
                if desc_short is not None:
                    product_data['description_short'] = desc_short.text
                
                desc_long = details.find('DESCRIPTION_LONG')
                if desc_long is not None:
                    product_data['description_long'] = desc_long.text
                
                gtin = details.find('INTERNATIONAL_PID[@type="GTIN"]')
                if gtin is not None:
                    product_data['gtin'] = gtin.text
                
                manufacturer_pid = details.find('MANUFACTURER_PID')
                if manufacturer_pid is not None:
                    product_data['manufacturer_pid'] = manufacturer_pid.text
                
                manufacturer_name = details.find('MANUFACTURER_NAME')
                if manufacturer_name is not None:
                    product_data['manufacturer_name'] = manufacturer_name.text
                
                # Extract keywords
                keywords = []
                for keyword in details.findall('KEYWORD'):
                    if keyword.text:
                        keywords.append(keyword.text)
                product_data['keywords'] = keywords
            
            # Price information
            price_details = product.find('PRODUCT_PRICE_DETAILS')
            if price_details is not None:
                price_amount = price_details.find('.//PRICE_AMOUNT')
                if price_amount is not None:
                    try:
                        product_data['price'] = float(price_amount.text)
                    except (ValueError, TypeError):
                        product_data['price'] = None
                
                currency = price_details.find('.//PRICE_CURRENCY')
                if currency is not None:
                    product_data['currency'] = currency.text
            
            # ETIM classification
            features = product.find('PRODUCT_FEATURES')
            if features is not None:
                etim_group = features.find('REFERENCE_FEATURE_GROUP_ID')
                if etim_group is not None:
                    product_data['etim_group'] = etim_group.text
            
            if product_data:  # Only add if we found some data
                products.append(product_data)
        
        print(f"✅ Extracted {len(products)} products from BMEcat file")
        return products
        
    except ET.ParseError as e:
        print(f"❌ Error parsing XML: {e}")
        return []
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return []

def filter_led_products(products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Filter products to find LED-related items"""
    led_keywords = ['led', 'light', 'beleuchtung', 'lampe', 'leuchte', 'strip', 'modul', 'flex']
    
    led_products = []
    for product in products:
        # Check description
        desc_text = (product.get('description_short', '') + ' ' + 
                    product.get('description_long', '')).lower()
        
        # Check keywords
        keywords_text = ' '.join(product.get('keywords', [])).lower()
        
        # Combined text for searching
        combined_text = desc_text + ' ' + keywords_text
        
        # Check if any LED keyword is present
        if any(keyword in combined_text for keyword in led_keywords):
            led_products.append(product)
    
    print(f"🔍 Found {len(led_products)} LED-related products")
    return led_products

def research_european_led_stores(tv_client: TavilyClient) -> List[Dict[str, Any]]:
    """Research major European online stores selling LED lights"""
    print("🔍 Researching European LED online stores...")
    
    stores_research = []
    
    # Search queries for different aspects
    search_queries = [
        "largest online LED lighting stores Europe 2024",
        "biggest LED light retailers Europe online shopping",
        "major European LED lighting e-commerce websites",
        "top LED lighting online stores Germany France UK Italy",
        "European LED strip lights online retailers competition"
    ]
    
    for query in search_queries:
        print(f"  🔎 Searching: {query}")
        try:
            results = tv_client.search(
                query=query,
                search_depth="advanced",
                max_results=5,
                include_domains=["amazon.com", "amazon.de", "amazon.fr", "amazon.co.uk", 
                               "conrad.de", "reichelt.de", "rs-online.com", "farnell.com",
                               "led-shop.com", "paulmann.com", "osram.com", "philips.com"]
            )
            
            for result in results.get('results', []):
                store_info = {
                    'query': query,
                    'title': result.get('title', ''),
                    'url': result.get('url', ''),
                    'content': result.get('content', ''),
                    'score': result.get('score', 0)
                }
                stores_research.append(store_info)
            
            time.sleep(1)  # Rate limiting
            
        except Exception as e:
            print(f"  ❌ Error searching '{query}': {e}")
            continue
    
    print(f"✅ Collected {len(stores_research)} research results")
    return stores_research

def analyze_specific_competitors(tv_client: TavilyClient, led_products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Analyze specific competitors for LED products"""
    print("🏪 Analyzing specific LED competitors...")
    
    # Major European LED/lighting retailers
    competitors = [
        "Amazon LED lighting Europe",
        "Conrad Electronic LED products",
        "Reichelt LED strips modules",
        "RS Components LED lighting",
        "Farnell LED products Europe",
        "OSRAM LED products online",
        "Philips LED lighting Europe",
        "Paulmann LED lighting",
        "LED-Shop.com Europe",
        "Ledvance LED products"
    ]
    
    competitor_analysis = []
    
    for competitor in competitors:
        print(f"  🔍 Analyzing: {competitor}")
        try:
            # Search for competitor information
            search_results = tv_client.search(
                query=f"{competitor} product range pricing LED strips modules",
                search_depth="advanced",
                max_results=3
            )
            
            # Try to crawl their main page for more details
            if search_results.get('results'):
                main_url = search_results['results'][0].get('url', '')
                if main_url:
                    try:
                        crawl_results = tv_client.crawl(
                            main_url,
                            instructions="Extract information about LED product categories, pricing, and product range"
                        )
                        
                        analysis = {
                            'competitor': competitor,
                            'main_url': main_url,
                            'search_results': search_results,
                            'crawl_results': crawl_results,
                            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                        }
                        competitor_analysis.append(analysis)
                        
                    except Exception as e:
                        print(f"    ⚠️ Could not crawl {main_url}: {e}")
                        # Still save search results
                        analysis = {
                            'competitor': competitor,
                            'main_url': main_url,
                            'search_results': search_results,
                            'crawl_error': str(e),
                            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                        }
                        competitor_analysis.append(analysis)
            
            time.sleep(2)  # Rate limiting for crawling
            
        except Exception as e:
            print(f"  ❌ Error analyzing {competitor}: {e}")
            continue
    
    print(f"✅ Analyzed {len(competitor_analysis)} competitors")
    return competitor_analysis

def generate_competition_report(led_products: List[Dict[str, Any]], 
                              stores_research: List[Dict[str, Any]], 
                              competitor_analysis: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate comprehensive competition analysis report"""
    print("📊 Generating competition analysis report...")
    
    # Analyze product categories
    product_categories = {}
    for product in led_products:
        keywords = product.get('keywords', [])
        for keyword in keywords:
            keyword_lower = keyword.lower()
            if keyword_lower not in product_categories:
                product_categories[keyword_lower] = 0
            product_categories[keyword_lower] += 1
    
    # Sort categories by frequency
    top_categories = sorted(product_categories.items(), key=lambda x: x[1], reverse=True)[:20]
    
    # Extract competitor domains
    competitor_domains = set()
    for analysis in competitor_analysis:
        url = analysis.get('main_url', '')
        if url:
            try:
                from urllib.parse import urlparse
                domain = urlparse(url).netloc
                competitor_domains.add(domain)
            except:
                pass
    
    # Price analysis
    prices = [p.get('price') for p in led_products if p.get('price') is not None]
    price_stats = {}
    if prices:
        price_stats = {
            'min_price': min(prices),
            'max_price': max(prices),
            'avg_price': sum(prices) / len(prices),
            'median_price': sorted(prices)[len(prices)//2] if prices else 0,
            'total_products_with_price': len(prices)
        }
    
    report = {
        'analysis_timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'summary': {
            'total_products_analyzed': len(led_products),
            'total_research_results': len(stores_research),
            'competitors_analyzed': len(competitor_analysis),
            'unique_competitor_domains': len(competitor_domains)
        },
        'product_analysis': {
            'top_product_categories': top_categories,
            'price_statistics': price_stats,
            'sample_products': led_products[:10]  # First 10 products as samples
        },
        'competitor_domains': list(competitor_domains),
        'market_research_summary': {
            'search_queries_used': len(set(r.get('query', '') for r in stores_research)),
            'total_urls_found': len(set(r.get('url', '') for r in stores_research))
        },
        'recommendations': [
            "Focus on LED strip and module products as they appear frequently in the catalog",
            "Consider competitive pricing analysis against major European retailers",
            "Investigate Amazon's LED lighting presence as a major competitor",
            "Explore partnerships with Conrad Electronic and RS Components",
            "Monitor OSRAM and Philips product launches and pricing"
        ]
    }
    
    return report

def save_results(led_products: List[Dict[str, Any]], 
                stores_research: List[Dict[str, Any]], 
                competitor_analysis: List[Dict[str, Any]], 
                report: Dict[str, Any]):
    """Save all results to files"""
    print("💾 Saving results...")
    
    # Create output directory
    output_dir = Path("led_competition_analysis")
    output_dir.mkdir(exist_ok=True)
    
    # Save LED products
    pd.DataFrame(led_products).to_csv(output_dir / "led_products.csv", index=False)
    
    # Save research results
    with open(output_dir / "stores_research.json", 'w', encoding='utf-8') as f:
        json.dump(stores_research, f, indent=2, ensure_ascii=False)
    
    # Save competitor analysis
    with open(output_dir / "competitor_analysis.json", 'w', encoding='utf-8') as f:
        json.dump(competitor_analysis, f, indent=2, ensure_ascii=False)
    
    # Save final report
    with open(output_dir / "competition_report.json", 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    # Create summary CSV for easy viewing
    summary_data = []
    for analysis in competitor_analysis:
        competitor = analysis.get('competitor', '')
        main_url = analysis.get('main_url', '')
        search_results = analysis.get('search_results', {})
        
        # Extract key information
        if search_results.get('results'):
            for result in search_results['results'][:3]:  # Top 3 results
                summary_data.append({
                    'competitor': competitor,
                    'main_url': main_url,
                    'result_title': result.get('title', ''),
                    'result_url': result.get('url', ''),
                    'relevance_score': result.get('score', 0),
                    'content_preview': result.get('content', '')[:200] + '...' if result.get('content') else ''
                })
    
    pd.DataFrame(summary_data).to_csv(output_dir / "competitor_summary.csv", index=False)
    
    print(f"✅ Results saved to {output_dir}/")
    return output_dir

def main():
    """Main execution function"""
    print("🚀 Starting LED Competition Analysis")
    print("=" * 50)
    
    # File path
    xml_file = "BMEcat_ISOLED_2025-05-06 2.xml"
    
    if not Path(xml_file).exists():
        print(f"❌ File not found: {xml_file}")
        return
    
    try:
        # Step 1: Extract products from BMEcat
        print("\n📦 Step 1: Extracting products from BMEcat XML")
        all_products = extract_products_from_bmecat(xml_file)
        
        if not all_products:
            print("❌ No products found in XML file")
            return
        
        # Step 2: Filter LED products
        print("\n💡 Step 2: Filtering LED-related products")
        led_products = filter_led_products(all_products)
        
        if not led_products:
            print("❌ No LED products found")
            return
        
        # Step 3: Research European LED stores
        print("\n🌍 Step 3: Researching European LED online stores")
        stores_research = research_european_led_stores(tv)
        
        # Step 4: Analyze specific competitors
        print("\n🏪 Step 4: Analyzing specific LED competitors")
        competitor_analysis = analyze_specific_competitors(tv, led_products)
        
        # Step 5: Generate comprehensive report
        print("\n📊 Step 5: Generating competition analysis report")
        report = generate_competition_report(led_products, stores_research, competitor_analysis)
        
        # Step 6: Save results
        print("\n💾 Step 6: Saving results")
        output_dir = save_results(led_products, stores_research, competitor_analysis, report)
        
        # Print summary
        print("\n🎉 Analysis Complete!")
        print("=" * 50)
        print(f"📊 Products analyzed: {len(led_products)}")
        print(f"🔍 Research results: {len(stores_research)}")
        print(f"🏪 Competitors analyzed: {len(competitor_analysis)}")
        print(f"📁 Results saved to: {output_dir}")
        
        # Print key findings
        print("\n🔑 Key Findings:")
        for rec in report['recommendations']:
            print(f"  • {rec}")
        
        print(f"\n📈 Price Range: €{report['product_analysis']['price_statistics'].get('min_price', 'N/A')} - €{report['product_analysis']['price_statistics'].get('max_price', 'N/A')}")
        print(f"💰 Average Price: €{report['product_analysis']['price_statistics'].get('avg_price', 'N/A'):.2f}" if report['product_analysis']['price_statistics'].get('avg_price') else "💰 Average Price: N/A")
        
    except Exception as e:
        print(f"❌ Error during analysis: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
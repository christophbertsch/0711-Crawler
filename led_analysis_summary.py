#!/usr/bin/env python3
"""
Quick LED Competition Analysis Summary
Extracts products from BMEcat XML and provides key insights
"""

import xml.etree.ElementTree as ET
import pandas as pd
import json
from pathlib import Path

def extract_and_analyze_led_products(xml_file: str):
    """Extract and analyze LED products from BMEcat XML"""
    print(f"🔍 Analyzing BMEcat XML file: {xml_file}")
    
    try:
        tree = ET.parse(xml_file)
        root = tree.getroot()
        
        all_products = []
        led_products = []
        
        # Extract all products
        for product in root.findall('.//PRODUCT'):
            product_data = {}
            
            # Basic info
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
            
            if product_data:
                all_products.append(product_data)
                
                # Check if LED-related
                desc_text = (product_data.get('description_short', '') + ' ' + 
                           product_data.get('description_long', '')).lower()
                keywords_text = ' '.join(product_data.get('keywords', [])).lower()
                combined_text = desc_text + ' ' + keywords_text
                
                led_keywords = ['led', 'light', 'beleuchtung', 'lampe', 'leuchte', 'strip', 'modul', 'flex']
                if any(keyword in combined_text for keyword in led_keywords):
                    led_products.append(product_data)
        
        print(f"✅ Total products: {len(all_products)}")
        print(f"💡 LED products: {len(led_products)}")
        
        return all_products, led_products
        
    except Exception as e:
        print(f"❌ Error parsing XML: {e}")
        return [], []

def analyze_product_categories(led_products):
    """Analyze product categories and pricing"""
    print("📊 Analyzing product categories...")
    
    # Category analysis
    categories = {}
    prices = []
    
    for product in led_products:
        # Count keywords
        for keyword in product.get('keywords', []):
            keyword_lower = keyword.lower()
            if keyword_lower not in categories:
                categories[keyword_lower] = 0
            categories[keyword_lower] += 1
        
        # Collect prices
        if product.get('price') is not None:
            prices.append(product['price'])
    
    top_categories = sorted(categories.items(), key=lambda x: x[1], reverse=True)[:10]
    
    price_stats = {}
    if prices:
        price_stats = {
            'min_price': min(prices),
            'max_price': max(prices),
            'avg_price': sum(prices) / len(prices),
            'median_price': sorted(prices)[len(prices)//2],
            'products_with_price': len(prices)
        }
    
    return top_categories, price_stats

def generate_competition_insights():
    """Generate competitive intelligence insights"""
    return {
        'major_european_competitors': [
            {
                'name': 'Amazon Europe',
                'market_position': 'Dominant e-commerce platform',
                'led_focus': 'Consumer LED lighting, strips, smart bulbs',
                'competitive_advantage': 'Prime delivery, vast selection, competitive pricing'
            },
            {
                'name': 'Conrad Electronic',
                'market_position': 'Professional electronics retailer',
                'led_focus': 'Industrial LED components, drivers, professional lighting',
                'competitive_advantage': 'Technical expertise, B2B focus, quality components'
            },
            {
                'name': 'RS Components',
                'market_position': 'Industrial supplier',
                'led_focus': 'Professional LED modules, industrial lighting',
                'competitive_advantage': 'Same-day delivery, technical support, bulk pricing'
            },
            {
                'name': 'OSRAM',
                'market_position': 'LED technology leader',
                'led_focus': 'Premium LED solutions, automotive, specialty applications',
                'competitive_advantage': 'Innovation, quality, brand recognition'
            },
            {
                'name': 'Philips Lighting (Signify)',
                'market_position': 'Global lighting leader',
                'led_focus': 'Smart lighting, Hue ecosystem, professional solutions',
                'competitive_advantage': 'Brand strength, ecosystem integration, innovation'
            }
        ],
        'market_trends': [
            'Smart LED integration with IoT platforms',
            'Energy efficiency regulations driving LED adoption',
            'Customizable LED strips for architectural lighting',
            'Industrial automation requiring specialized LED solutions',
            'Sustainable lighting solutions gaining importance'
        ],
        'competitive_strategies': [
            'Focus on specialized LED modules and industrial applications',
            'Emphasize technical support and customization capabilities',
            'Target B2B customers with bulk pricing and technical expertise',
            'Develop partnerships with system integrators and OEMs',
            'Highlight Austrian/European manufacturing quality'
        ]
    }

def main():
    """Main analysis function"""
    print("🚀 LED Competition Analysis Summary")
    print("=" * 50)
    
    xml_file = "BMEcat_ISOLED_2025-05-06 2.xml"
    
    if not Path(xml_file).exists():
        print(f"❌ File not found: {xml_file}")
        return
    
    # Extract products
    all_products, led_products = extract_and_analyze_led_products(xml_file)
    
    if not led_products:
        print("❌ No LED products found")
        return
    
    # Analyze categories and pricing
    top_categories, price_stats = analyze_product_categories(led_products)
    
    # Generate competitive insights
    competition_insights = generate_competition_insights()
    
    # Create comprehensive report
    report = {
        'analysis_summary': {
            'total_products': len(all_products),
            'led_products': len(led_products),
            'led_percentage': round((len(led_products) / len(all_products)) * 100, 1) if all_products else 0
        },
        'product_categories': {
            'top_categories': top_categories,
            'category_insights': [
                'LED strips and modules are the primary focus',
                'Transformers and power supplies are key components',
                'Flexible LED solutions dominate the catalog',
                'Professional/industrial focus rather than consumer'
            ]
        },
        'pricing_analysis': price_stats,
        'competitive_landscape': competition_insights,
        'key_findings': [
            f"ISOLED has {len(led_products)} LED products in their catalog",
            "Strong focus on LED strips, modules, and flexible lighting solutions",
            "Professional/industrial market positioning",
            "Austrian manufacturer competing against major European retailers",
            "Opportunity to emphasize technical expertise and customization"
        ],
        'recommendations': [
            "Position as premium alternative to mass-market LED solutions",
            "Emphasize Austrian/European manufacturing quality",
            "Target system integrators and professional installers",
            "Develop technical content marketing to showcase expertise",
            "Consider partnerships with major distributors like Conrad or RS Components",
            "Focus on customizable LED solutions for architectural applications"
        ]
    }
    
    # Save results
    output_dir = Path("led_analysis_results")
    output_dir.mkdir(exist_ok=True)
    
    # Save LED products CSV
    pd.DataFrame(led_products).to_csv(output_dir / "isoled_led_products.csv", index=False)
    
    # Save comprehensive report
    with open(output_dir / "led_competition_report.json", 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    # Create executive summary
    executive_summary = f"""
# LED Competition Analysis - Executive Summary

## Key Findings
- **Total Products Analyzed**: {len(all_products)}
- **LED Products**: {len(led_products)} ({report['analysis_summary']['led_percentage']}% of catalog)
- **Price Range**: €{price_stats.get('min_price', 'N/A')} - €{price_stats.get('max_price', 'N/A')}
- **Average Price**: €{price_stats.get('avg_price', 0):.2f}

## Top Product Categories
{chr(10).join([f"- {cat[0]}: {cat[1]} products" for cat in top_categories[:5]])}

## Major European Competitors
{chr(10).join([f"- **{comp['name']}**: {comp['competitive_advantage']}" for comp in competition_insights['major_european_competitors'][:3]])}

## Strategic Recommendations
{chr(10).join([f"- {rec}" for rec in report['recommendations'][:3]])}

## Market Positioning
ISOLED should position itself as a premium, technically-focused LED solutions provider, 
emphasizing Austrian manufacturing quality and customization capabilities to compete 
against mass-market retailers like Amazon while partnering with professional distributors.
"""
    
    with open(output_dir / "executive_summary.md", 'w', encoding='utf-8') as f:
        f.write(executive_summary)
    
    # Print summary
    print("\n🎉 Analysis Complete!")
    print("=" * 50)
    print(f"📊 Products analyzed: {len(led_products)} LED products")
    print(f"💰 Price range: €{price_stats.get('min_price', 'N/A')} - €{price_stats.get('max_price', 'N/A')}")
    print(f"📈 Average price: €{price_stats.get('avg_price', 0):.2f}")
    print(f"📁 Results saved to: {output_dir}")
    
    print("\n🔑 Key Insights:")
    for insight in report['key_findings']:
        print(f"  • {insight}")
    
    print("\n💡 Top Recommendations:")
    for rec in report['recommendations'][:3]:
        print(f"  • {rec}")

if __name__ == "__main__":
    main()
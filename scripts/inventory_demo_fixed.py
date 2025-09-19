"""
Comprehensive Inventory Management Demo - Fixed Version

This script demonstrates the full capabilities of the AI Inventory and Restock Assistant
with various real-world scenarios and use cases.

Features Demonstrated:
1. Basic inventory queries
2. Restocking analysis
3. Budget-constrained planning
4. Sales analysis
5. Supplier recommendations
6. Interactive mode
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from inventory_agent_gemini import InventoryManager
import sqlite3
import json

def initialize_database():
    """Initialize the inventory database with sample data"""
    db_path = "/home/mi/SQl Agent/lectures/week_10/SQLAgent/inventory.db"
    
    print("🗄️  Initializing inventory database...")
    conn = sqlite3.connect(db_path)
    
    # Read and execute schema
    with open("/home/mi/SQl Agent/lectures/week_10/SQLAgent/inventory_schema.sql", 'r') as f:
        conn.executescript(f.read())
    
    conn.close()
    print("✅ Database initialized with sample data")
    return db_path

def run_demo_scenarios(manager):
    """Run various demo scenarios to showcase agent capabilities"""
    
    scenarios = [
        {
            "title": "🚨 URGENT RESTOCKING NEEDS",
            "query": "Which products need immediate restocking? Show me the most urgent ones first.",
            "description": "Identifies products below reorder point or with high urgency scores"
        },
        {
            "title": "📊 CURRENT INVENTORY OVERVIEW",
            "query": "Show me all products with their current stock levels, reorder points, and stock status.",
            "description": "Provides comprehensive inventory overview"
        },
        {
            "title": "💰 BUDGET-CONSTRAINED ORDER PLAN",
            "query": "Create an order plan with a $2000 budget. Prioritize the most critical products.",
            "description": "Generates optimized order plan within budget constraints"
        },
        {
            "title": "📈 TOP-SELLING PRODUCTS ANALYSIS",
            "query": "What are our best-selling products by quantity sold in the last 30 days?",
            "description": "Analyzes sales performance and identifies top performers"
        },
        {
            "title": "🏭 SUPPLIER COST ANALYSIS",
            "query": "Show me all suppliers with their price multipliers and contact information. Which ones offer the best prices?",
            "description": "Compares supplier costs and identifies best options"
        },
        {
            "title": "⚠️ LOW STOCK ALERTS",
            "query": "Find products where current stock is less than 50% of the reorder point.",
            "description": "Identifies products at risk of stockout"
        },
        {
            "title": "📅 LEAD TIME ANALYSIS",
            "query": "Show me products with the longest lead times and their current stock levels.",
            "description": "Analyzes lead time impact on inventory management"
        },
        {
            "title": "💵 HIGH-VALUE INVENTORY",
            "query": "What are our highest value products by total inventory value (stock * unit_cost)?",
            "description": "Identifies high-value inventory items"
        }
    ]
    
    print("\n" + "="*100)
    print("🎯 COMPREHENSIVE INVENTORY MANAGEMENT DEMO")
    print("="*100)
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n{'='*20} SCENARIO {i}: {scenario['title']} {'='*20}")
        print(f"📝 Description: {scenario['description']}")
        print(f"❓ Query: {scenario['query']}")
        print("-" * 80)
        
        try:
            response = manager.handle_query(scenario['query'])
            print(f"🤖 Agent Response:\n{response}")
        except Exception as e:
            print(f"❌ Error: {e}")
        
        print("\n" + "="*80)
        
        # Pause between scenarios for readability
        if i < len(scenarios):
            input("\nPress Enter to continue to the next scenario...")

def interactive_mode(manager):
    """Run interactive mode for custom queries"""
    print("\n" + "="*80)
    print("🎮 INTERACTIVE MODE")
    print("="*80)
    print("Ask me anything about your inventory! Type 'quit' to exit.")
    print("Examples:")
    print("- 'Which products need restocking?'")
    print("- 'Show me products with stock below 10'")
    print("- 'Create an order plan under $1500'")
    print("- 'What are our most profitable products?'")
    print("- 'Which supplier should I use for product X?'")
    
    while True:
        try:
            user_input = input("\n💬 Your question: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye! Thanks for using the Inventory Assistant.")
                break
            
            if not user_input:
                continue
            
            print(f"\n🔍 Processing: {user_input}")
            print("-" * 60)
            
            response = manager.handle_query(user_input)
            print(f"🤖 Response:\n{response}")
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

def show_database_schema():
    """Display the database schema for reference"""
    print("\n" + "="*80)
    print("📋 DATABASE SCHEMA REFERENCE")
    print("="*80)
    
    schema_info = """
    📊 PRODUCTS TABLE:
    - id: Primary key
    - name: Product name
    - sku: Stock Keeping Unit (unique)
    - stock: Current inventory quantity
    - unit_cost: Cost per unit
    - lead_time_days: Days to receive new stock
    - reorder_point: Minimum stock level before reordering
    - preferred_supplier_id: Default supplier for this product
    
    📈 SALES TABLE:
    - id: Primary key
    - product_id: Foreign key to products
    - qty: Quantity sold
    - sold_at: Date of sale
    
    🏭 SUPPLIERS TABLE:
    - id: Primary key
    - name: Supplier name
    - contact: Contact information
    - price_multiplier: Cost multiplier (1.0 = base price)
    """
    
    print(schema_info)

def main():
    """Main function to run the comprehensive demo"""
    
    print("🚀 AI INVENTORY AND RESTOCK ASSISTANT")
    print("=" * 50)
    
    try:
        # Initialize database
        db_path = initialize_database()
        
        # Create inventory manager
        print("\n🤖 Creating AI Inventory Assistant...")
        manager = InventoryManager(db_path)
        print("✅ Agent created successfully")
        
        # Show database schema
        show_database_schema()
        
        # Run demo scenarios
        run_demo_scenarios(manager)
        
        # Interactive mode
        interactive_mode(manager)
        
    except Exception as e:
        print(f"❌ Error occurred: {e}")
        print("\n🔧 Troubleshooting tips:")
        print("1. Make sure your .env file contains GOOGLE_API_KEY")
        print("2. Verify your virtual environment is activated")
        print("3. Check that you've installed requirements: pip install google-generativeai")
        print("4. Ensure you have internet connection for API calls")

if __name__ == "__main__":
    main()

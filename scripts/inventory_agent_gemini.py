"""
AI Inventory and Restock Assistant - Gemini Version

This script creates an intelligent SQL agent using Google Gemini that can translate 
natural language requests into SQL queries for inventory management.

Key Features:
- Natural language to SQL translation using Google Gemini
- Restocking calculations with lead time and reorder points
- Budget-constrained order planning
- Supplier recommendations based on cost and preference
- Safety measures (no DROP/DELETE operations)
- JSON formatted results
"""

import sqlite3
import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Type
from dataclasses import dataclass

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Import Google Gemini
import google.generativeai as genai

@dataclass
class RestockRecommendation:
    """Data class for restock recommendations"""
    product_id: int
    product_name: str
    sku: str
    current_stock: int
    reorder_point: int
    avg_daily_sales: float
    lead_time_days: int
    recommended_qty: int
    urgency_score: float
    total_cost: float
    supplier_name: str
    supplier_contact: str

class InventoryManager:
    """Main inventory management class with Gemini integration"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.setup_gemini()
    
    def setup_gemini(self):
        """Initialize Google Gemini API"""
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
    
    def execute_sql_query(self, query: str) -> Dict[str, Any]:
        """Execute SQL query and return results as JSON"""
        try:
            # Safety check - only allow SELECT statements
            query_upper = query.strip().upper()
            if not query_upper.startswith('SELECT'):
                return {
                    "error": "Only SELECT queries are allowed for safety",
                    "query": query
                }
            
            # Check for dangerous operations
            dangerous_keywords = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'TRUNCATE']
            if any(keyword in query_upper for keyword in dangerous_keywords):
                return {
                    "error": f"Query contains dangerous operations. Only SELECT queries are allowed.",
                    "query": query
                }
            
            # Execute query
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute(query)
            results = cursor.fetchall()
            
            # Convert to list of dictionaries
            data = [dict(row) for row in results]
            
            conn.close()
            
            return {
                "success": True,
                "data": data,
                "row_count": len(data),
                "query": query
            }
            
        except Exception as e:
            return {
                "error": str(e),
                "query": query
            }
    
    def analyze_restocking_needs(self, analysis_type: str = 'urgent', budget_limit: Optional[float] = None) -> Dict[str, Any]:
        """Analyze restocking needs and return recommendations"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Calculate average daily sales for each product (last 30 days)
            sales_query = """
            SELECT 
                p.id,
                p.name,
                p.sku,
                p.stock,
                p.unit_cost,
                p.lead_time_days,
                p.reorder_point,
                p.preferred_supplier_id,
                s.name as supplier_name,
                s.contact as supplier_contact,
                s.price_multiplier,
                COALESCE(AVG(daily_sales.avg_daily_qty), 0) as avg_daily_sales
            FROM products p
            LEFT JOIN suppliers s ON p.preferred_supplier_id = s.id
            LEFT JOIN (
                SELECT 
                    product_id,
                    SUM(qty) / 30.0 as avg_daily_qty
                FROM sales 
                WHERE sold_at >= date('now', '-30 days')
                GROUP BY product_id
            ) daily_sales ON p.id = daily_sales.product_id
            GROUP BY p.id
            ORDER BY p.id
            """
            
            cursor.execute(sales_query)
            products = cursor.fetchall()
            
            recommendations = []
            
            for product in products:
                current_stock = product['stock']
                reorder_point = product['reorder_point']
                avg_daily_sales = product['avg_daily_sales'] or 0
                lead_time_days = product['lead_time_days']
                unit_cost = product['unit_cost']
                price_multiplier = product['price_multiplier'] or 1.0
                
                # Calculate recommended quantity
                if avg_daily_sales > 0:
                    safety_stock = lead_time_days * avg_daily_sales
                    recommended_qty = max(0, int(safety_stock + reorder_point - current_stock))
                else:
                    recommended_qty = max(0, reorder_point - current_stock)
                
                # Calculate urgency score
                if avg_daily_sales > 0:
                    days_until_stockout = current_stock / avg_daily_sales if avg_daily_sales > 0 else float('inf')
                    urgency_score = 1.0 / max(1.0, days_until_stockout)
                else:
                    urgency_score = 1.0 if current_stock < reorder_point else 0.0
                
                # Calculate total cost
                total_cost = recommended_qty * unit_cost * price_multiplier
                
                # Filter based on analysis type
                include_product = False
                if analysis_type == 'urgent':
                    include_product = current_stock < reorder_point or recommended_qty > 0
                elif analysis_type == 'all':
                    include_product = True
                elif analysis_type == 'budget':
                    include_product = recommended_qty > 0 and (budget_limit is None or total_cost <= budget_limit)
                
                if include_product and recommended_qty > 0:
                    recommendations.append({
                        "product_id": product['id'],
                        "product_name": product['name'],
                        "sku": product['sku'],
                        "current_stock": current_stock,
                        "reorder_point": reorder_point,
                        "avg_daily_sales": round(avg_daily_sales, 2),
                        "lead_time_days": lead_time_days,
                        "recommended_qty": recommended_qty,
                        "urgency_score": round(urgency_score, 3),
                        "unit_cost": unit_cost,
                        "total_cost": round(total_cost, 2),
                        "supplier_name": product['supplier_name'],
                        "supplier_contact": product['supplier_contact'],
                        "price_multiplier": price_multiplier
                    })
            
            # Sort by urgency score
            recommendations.sort(key=lambda x: x['urgency_score'], reverse=True)
            
            # For budget analysis, limit recommendations
            if analysis_type == 'budget' and budget_limit:
                total_cost = 0
                filtered_recommendations = []
                for rec in recommendations:
                    if total_cost + rec['total_cost'] <= budget_limit:
                        filtered_recommendations.append(rec)
                        total_cost += rec['total_cost']
                    else:
                        break
                recommendations = filtered_recommendations
            
            conn.close()
            
            return {
                "success": True,
                "analysis_type": analysis_type,
                "budget_limit": budget_limit,
                "recommendations": recommendations,
                "total_products_analyzed": len(products),
                "recommendations_count": len(recommendations),
                "total_estimated_cost": sum(rec['total_cost'] for rec in recommendations)
            }
            
        except Exception as e:
            return {
                "error": str(e),
                "analysis_type": analysis_type
            }
    
    def process_natural_language_query(self, user_query: str) -> str:
        """Process natural language query and return appropriate response"""
        
        # System prompt for Gemini
        system_prompt = f"""You are an AI Inventory and Restock Assistant for an e-commerce company.

Database Schema:
- products(id, name, sku, stock, unit_cost, lead_time_days, reorder_point, preferred_supplier_id)
- sales(id, product_id, qty, sold_at)  
- suppliers(id, name, contact, price_multiplier)

Your role:
- Translate user's natural language requests into appropriate actions
- For SQL queries, generate valid SELECT statements only (no DROP/DELETE for safety)
- For restocking analysis, provide analysis type and budget if needed
- Calculate reorder needs using current stock, average daily sales, lead_time_days, and reorder_point
- Suggest suppliers based on preferred_supplier_id or lowest price_multiplier
- Provide results in clear, structured format

Available functions:
1. execute_sql_query(query) - Execute SQL SELECT queries
2. analyze_restocking_needs(analysis_type, budget_limit) - Analyze restocking needs
   - analysis_type: 'urgent', 'all', or 'budget'
   - budget_limit: optional budget constraint

Examples:
- "Which products need restocking?" → analyze_restocking_needs('urgent')
- "Show me all products" → execute_sql_query("SELECT * FROM products")
- "Create order plan under $2000" → analyze_restocking_needs('budget', 2000)
- "Top selling products" → execute_sql_query("SELECT p.name, SUM(s.qty) as total_sold FROM products p JOIN sales s ON p.id = s.product_id GROUP BY p.id ORDER BY total_sold DESC")

User Query: {user_query}

Respond with:
1. The appropriate function call
2. A clear explanation of what you're doing
3. The results in a structured format"""

        try:
            response = self.model.generate_content(system_prompt)
            return response.text
        except Exception as e:
            return f"Error processing query: {str(e)}"
    
    def handle_query(self, user_query: str) -> str:
        """Main method to handle user queries"""
        
        # Simple keyword-based routing for demo purposes
        query_lower = user_query.lower()
        
        if any(word in query_lower for word in ['restock', 'reorder', 'urgent', 'low stock']):
            if 'budget' in query_lower:
                # Extract budget amount
                import re
                budget_match = re.search(r'\$?(\d+)', user_query)
                budget = float(budget_match.group(1)) if budget_match else None
                result = self.analyze_restocking_needs('budget', budget)
            else:
                result = self.analyze_restocking_needs('urgent')
            
            return self.format_restock_results(result)
        
        elif any(word in query_lower for word in ['show', 'list', 'display', 'all products']):
            if 'supplier' in query_lower:
                sql = "SELECT * FROM suppliers ORDER BY price_multiplier"
            elif 'sales' in query_lower or 'selling' in query_lower:
                sql = """SELECT p.name, p.sku, SUM(s.qty) as total_sold 
                        FROM products p 
                        LEFT JOIN sales s ON p.id = s.product_id 
                        GROUP BY p.id, p.name, p.sku 
                        ORDER BY total_sold DESC"""
            else:
                sql = "SELECT * FROM products ORDER BY stock ASC"
            
            result = self.execute_sql_query(sql)
            return self.format_sql_results(result)
        
        else:
            # Use Gemini for complex queries
            return self.process_natural_language_query(user_query)
    
    def format_restock_results(self, result: Dict[str, Any]) -> str:
        """Format restocking analysis results"""
        if not result.get('success'):
            return f"Error: {result.get('error', 'Unknown error')}"
        
        recommendations = result.get('recommendations', [])
        if not recommendations:
            return "No products need restocking at this time."
        
        output = f"📊 RESTOCKING ANALYSIS\n"
        output += f"Analysis Type: {result.get('analysis_type', 'N/A')}\n"
        output += f"Budget Limit: ${result.get('budget_limit', 'N/A')}\n"
        output += f"Products Analyzed: {result.get('total_products_analyzed', 0)}\n"
        output += f"Recommendations: {len(recommendations)}\n"
        output += f"Total Estimated Cost: ${result.get('total_estimated_cost', 0):.2f}\n\n"
        
        for i, rec in enumerate(recommendations, 1):
            output += f"{i}. {rec['product_name']} ({rec['sku']})\n"
            output += f"   Current Stock: {rec['current_stock']}\n"
            output += f"   Reorder Point: {rec['reorder_point']}\n"
            output += f"   Avg Daily Sales: {rec['avg_daily_sales']}\n"
            output += f"   Recommended Qty: {rec['recommended_qty']}\n"
            output += f"   Urgency Score: {rec['urgency_score']}\n"
            output += f"   Unit Cost: ${rec['unit_cost']}\n"
            output += f"   Total Cost: ${rec['total_cost']}\n"
            output += f"   Supplier: {rec['supplier_name']}\n"
            output += f"   Contact: {rec['supplier_contact']}\n\n"
        
        return output
    
    def format_sql_results(self, result: Dict[str, Any]) -> str:
        """Format SQL query results"""
        if not result.get('success'):
            return f"Error: {result.get('error', 'Unknown error')}"
        
        data = result.get('data', [])
        if not data:
            return "No results found."
        
        output = f"�� QUERY RESULTS ({len(data)} rows)\n"
        output += f"Query: {result.get('query', 'N/A')}\n\n"
        
        # Show first 10 rows
        for i, row in enumerate(data[:10], 1):
            output += f"{i}. {dict(row)}\n"
        
        if len(data) > 10:
            output += f"\n... and {len(data) - 10} more rows"
        
        return output

def main():
    """Main function to demonstrate the inventory agent"""
    
    # Database path
    db_path = "/home/mi/SQl Agent/lectures/week_10/SQLAgent/inventory.db"
    
    # Initialize database
    print("🗄️  Initializing inventory database...")
    conn = sqlite3.connect(db_path)
    with open("/home/mi/SQl Agent/lectures/week_10/SQLAgent/inventory_schema.sql", 'r') as f:
        conn.executescript(f.read())
    conn.close()
    print("✅ Database initialized with sample data")
    
    # Create inventory manager
    print("🤖 Creating inventory management system...")
    try:
        manager = InventoryManager(db_path)
        print("✅ System created successfully")
    except ValueError as e:
        print(f"❌ Error: {e}")
        print("Please add your GOOGLE_API_KEY to the .env file")
        return
    
    # Demo queries
    demo_queries = [
        "Which products need restocking this week?",
        "Show me all products with their current stock levels",
        "What are our top-selling products by quantity?",
        "Create an order plan under $1000 budget",
        "Show me supplier information and their price multipliers"
    ]
    
    print("\n" + "="*80)
    print("📊 INVENTORY MANAGEMENT SYSTEM DEMO")
    print("="*80)
    
    for i, query in enumerate(demo_queries, 1):
        print(f"\n🔍 Query {i}: {query}")
        print("-" * 60)
        
        try:
            response = manager.handle_query(query)
            print(f"Response:\n{response}")
        except Exception as e:
            print(f"Error: {e}")
        
        print("\n" + "="*60)
    
    print("\n✅ Demo completed!")
    print("\nKey Features Demonstrated:")
    print("- Natural language to SQL translation")
    print("- Restocking analysis with lead time calculations")
    print("- Budget-constrained order planning")
    print("- Safety measures (no destructive operations)")
    print("- JSON formatted results")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"❌ Error occurred: {e}")
        print("\n🔧 Troubleshooting tips:")
        print("1. Make sure your .env file contains GOOGLE_API_KEY")
        print("2. Verify your virtual environment is activated")
        print("3. Install Google Generative AI: pip install google-generativeai")
        print("4. Ensure you have internet connection for API calls")

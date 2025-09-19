"""
AI Inventory and Restock Assistant

This script creates an intelligent SQL agent that can translate natural language
requests into SQL queries for inventory management. It handles restocking calculations,
budget planning, and supplier recommendations.

Key Features:
- Natural language to SQL translation
- Restocking calculations with lead time and reorder points
- Budget-constrained order planning
- Supplier recommendations based on cost and preference
- Safety measures (no DROP/DELETE operations)
- JSON formatted results

Database Schema:
- products(id, name, sku, stock, unit_cost, lead_time_days, reorder_point, preferred_supplier_id)
- sales(id, product_id, qty, sold_at)
- suppliers(id, name, contact, price_multiplier)
"""

import sqlite3
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Type
from dataclasses import dataclass

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Import LangChain components
from langchain_openai import ChatOpenAI
from langchain.agents import initialize_agent, AgentType
from langchain.tools import BaseTool
from langchain.schema import SystemMessage
from pydantic import BaseModel, Field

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

class SQLQueryInput(BaseModel):
    """Input schema for SQL query tool"""
    query: str = Field(description="SQL SELECT query to execute")

class InventorySQLTool(BaseTool):
    """Tool for executing SQL queries on the inventory database"""
    
    name: str = "inventory_sql_query"
    description: str = """Execute SQL queries on the inventory database. 
    Only use SELECT statements. Never use DROP, DELETE, or other destructive operations.
    The database has tables: products, sales, suppliers."""
    args_schema: Type[BaseModel] = SQLQueryInput
    
    def __init__(self, db_path: str):
        super().__init__()
        self.db_path = db_path
    
    def _run(self, query: str) -> str:
        """Execute SQL query and return results as JSON"""
        try:
            # Safety check - only allow SELECT statements
            query_upper = query.strip().upper()
            if not query_upper.startswith('SELECT'):
                return json.dumps({
                    "error": "Only SELECT queries are allowed for safety",
                    "query": query
                })
            
            # Check for dangerous operations
            dangerous_keywords = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'TRUNCATE']
            if any(keyword in query_upper for keyword in dangerous_keywords):
                return json.dumps({
                    "error": f"Query contains dangerous operations. Only SELECT queries are allowed.",
                    "query": query
                })
            
            # Execute query
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # Enable column access by name
            cursor = conn.cursor()
            
            cursor.execute(query)
            results = cursor.fetchall()
            
            # Convert to list of dictionaries
            data = [dict(row) for row in results]
            
            conn.close()
            
            return json.dumps({
                "success": True,
                "data": data,
                "row_count": len(data),
                "query": query
            })
            
        except Exception as e:
            return json.dumps({
                "error": str(e),
                "query": query
            })

class RestockAnalysisInput(BaseModel):
    """Input schema for restock analysis tool"""
    analysis_type: str = Field(description="Type of analysis: 'urgent', 'all', or 'budget'")
    budget_limit: Optional[float] = Field(default=None, description="Budget limit for restocking (optional)")

class RestockAnalysisTool(BaseTool):
    """Tool for analyzing restocking needs and generating recommendations"""
    
    name: str = "restock_analysis"
    description: str = """Analyze inventory restocking needs. 
    Types: 'urgent' (products below reorder point), 'all' (all products), 'budget' (budget-constrained plan).
    Optionally provide budget_limit for budget analysis."""
    args_schema: Type[BaseModel] = RestockAnalysisInput
    
    def __init__(self, db_path: str):
        super().__init__()
        self.db_path = db_path
    
    def _run(self, analysis_type: str, budget_limit: Optional[float] = None) -> str:
        """Analyze restocking needs and return recommendations"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get current date for calculations
            current_date = datetime.now().strftime('%Y-%m-%d')
            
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
                    # Safety stock = lead_time_days * avg_daily_sales
                    safety_stock = lead_time_days * avg_daily_sales
                    recommended_qty = max(0, int(safety_stock + reorder_point - current_stock))
                else:
                    # If no sales data, use reorder point
                    recommended_qty = max(0, reorder_point - current_stock)
                
                # Calculate urgency score (higher = more urgent)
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
            
            # Sort by urgency score (most urgent first)
            recommendations.sort(key=lambda x: x['urgency_score'], reverse=True)
            
            # For budget analysis, limit recommendations to fit budget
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
            
            return json.dumps({
                "success": True,
                "analysis_type": analysis_type,
                "budget_limit": budget_limit,
                "recommendations": recommendations,
                "total_products_analyzed": len(products),
                "recommendations_count": len(recommendations),
                "total_estimated_cost": sum(rec['total_cost'] for rec in recommendations)
            })
            
        except Exception as e:
            return json.dumps({
                "error": str(e),
                "analysis_type": analysis_type
            })

def create_inventory_agent(db_path: str) -> Any:
    """Create the inventory management agent with SQL tools"""
    
    # Initialize the language model
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0
    )
    
    # Create tools
    sql_tool = InventorySQLTool(db_path)
    restock_tool = RestockAnalysisTool(db_path)
    
    # Define system message
    system_message = SystemMessage(
        content="""You are an AI Inventory and Restock Assistant for an e-commerce company.

Your role:
- Translate user's natural language requests into valid SQL queries
- Use the database schema: products(id, name, sku, stock, unit_cost, lead_time_days, reorder_point, preferred_supplier_id), sales(id, product_id, qty, sold_at), suppliers(id, name, contact, price_multiplier)
- Always return SQL queries only for SELECT, not DROP or DELETE (safety)
- For restocking analysis, use the restock_analysis tool
- Calculate reorder needs using current stock, average daily sales, lead_time_days, and reorder_point
- Suggest suppliers based on preferred_supplier_id or lowest price_multiplier
- For budget-constrained orders, prioritize most urgent products (lowest stock vs reorder_point)
- Provide results in clear JSON format
- If user's request is unclear, ask clarifying questions

Examples:
- "Which products need restocking this week?" → Use restock_analysis with 'urgent' type
- "Suggest an order plan under $2000 budget" → Use restock_analysis with 'budget' type and budget_limit
- "Show me all products with low stock" → Use SQL query to check stock < reorder_point
- "What are our top-selling products?" → Use SQL query to analyze sales data

Always be helpful, accurate, and safety-conscious."""
    )
    
    # Create agent
    agent = initialize_agent(
        tools=[sql_tool, restock_tool],
        llm=llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
        agent_kwargs={
            "system_message": system_message
        }
    )
    
    return agent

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
    
    # Create agent
    print("🤖 Creating inventory management agent...")
    agent = create_inventory_agent(db_path)
    print("✅ Agent created successfully")
    
    # Demo queries
    demo_queries = [
        "Which products need restocking this week?",
        "Show me all products with their current stock levels",
        "What are our top-selling products by quantity?",
        "Suggest an order plan under $1000 budget",
        "Which products have the highest unit costs?",
        "Show me supplier information and their price multipliers"
    ]
    
    print("\n" + "="*80)
    print("📊 INVENTORY MANAGEMENT AGENT DEMO")
    print("="*80)
    
    for i, query in enumerate(demo_queries, 1):
        print(f"\n🔍 Query {i}: {query}")
        print("-" * 60)
        
        try:
            response = agent.invoke({"input": query})
            print(f"Response: {response['output']}")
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
        print("1. Make sure your .env file contains OPENAI_API_KEY")
        print("2. Verify your virtual environment is activated")
        print("3. Check that you've installed requirements: pip install -r requirements.txt")
        print("4. Ensure you have internet connection for API calls")

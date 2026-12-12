import os
import json
import sqlite3
from fastapi import FastAPI
from pydantic import BaseModel
from openai import OpenAI

# Initialize FastAPI and OpenAI Client (Make sure OPENAI_API_KEY is set in your environment)
app = FastAPI(title="Customer Support AI Agent")
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY", "your-api-key-here"))

# ---------------------------------------------------------
# 1. MOCK DATABASE & POLICY SETUP
# ---------------------------------------------------------
STORE_POLICIES = """
- Standard shipping takes 3-5 business days.
- Returns are accepted within 30 days of delivery for unused items.
- Refunds over $100 or damaged item claims MUST be reviewed by a human specialist.
"""

def init_db():
    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            customer_name TEXT,
            item TEXT,
            amount REAL,
            status TEXT
        )
    """)
    cursor.execute("INSERT OR IGNORE INTO orders VALUES ('ORD101', 'Rahul', 'Wireless Headphones', 79.99, 'Shipped - Arriving Tomorrow')")
    cursor.execute("INSERT OR IGNORE INTO orders VALUES ('ORD102', 'Priya', 'Smartwatch Pro', 249.00, 'Delivered')")
    conn.commit()
    conn.close()

init_db()

# ---------------------------------------------------------
# 2. PYTHON TOOLS FOR THE AGENT
# ---------------------------------------------------------
def get_order_status(order_id: str) -> str:
    """Fetches real-time order details from SQLite."""
    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()
    cursor.execute("SELECT item, amount, status FROM orders WHERE order_id = ?", (order_id.upper(),))
    row = cursor.fetchone()
    conn.close()
    if row:
        return json.dumps({"order_id": order_id, "item": row[0], "amount": row[1], "status": row[2]})
    return json.dumps({"error": "Order ID not found."})

def escalate_to_human(reason: str, order_id: str = "N/A") -> str:
    """Triggers a human handoff when stakes are high or the agent is unsure."""
    return json.dumps({
        "escalated": True,
        "ticket_id": "ESC-9942",
        "reason": reason,
        "order_id": order_id,
        "message": "Your request has been escalated to a senior human support agent."
    })

# Tool schemas passed to the LLM
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Look up real-time order status and item amount using an order ID (e.g., ORD101).",
            "parameters": {
                "type": "object",
                "properties": {"order_id": {"type": "string"}},
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Hand over the conversation to a human agent when the user requests a refund over $100, reports a damaged/lost high-value item, or when policy rules are unclear.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string", "description": "Why human review is needed"},
                    "order_id": {"type": "string", "description": "Related order ID if available"}
                },
                "required": ["reason"]
            }
        }
    }
]

# ---------------------------------------------------------
# 3. API ENDPOINT & AGENT LOOP
# ---------------------------------------------------------
class ChatRequest(BaseModel):
    user_message: str

@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    system_prompt = f"""
    You are a helpful store customer support agent.
    Use these official store policies to answer questions:
    {STORE_POLICIES}
    
    RULES:
    1. Always check order status using `get_order_status` if an order ID is mentioned.
    2. If a user wants a refund/return on an order over $100, or if you are unsure how to resolve an issue, call `escalate_to_human` immediately.
    3. Never guess order details or make up policies.
    """

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": req.user_message}
    ]

    # First LLM call: Decide whether to answer directly or call a tool
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=TOOLS,
        tool_choice="auto"
    )

    msg = response.choices[0].message

    # If the LLM decides to use a tool
    if msg.tool_calls:
        messages.append(msg)
        for tool_call in msg.tool_calls:
            fn_name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)

            if fn_name == "get_order_status":
                tool_result = get_order_status(**args)
            elif fn_name == "escalate_to_human":
                tool_result = escalate_to_human(**args)
            else:
                tool_result = json.dumps({"error": "Unknown tool"})

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result
            })

        # Second LLM call: Generate final user-friendly reply using tool results
        final_response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages
        )
        return {"reply": final_response.choices[0].message.content, "tool_used": fn_name}

    return {"reply": msg.content, "tool_used": None}
  

import os
import json
import sqlite3
import chromadb
from fastapi import FastAPI
from pydantic import BaseModel
from openai import OpenAI

app = FastAPI(title="RAG + Tool Calling Support Agent")
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY", "your-api-key-here"))

# ---------------------------------------------------------
# 1. SETUP VECTOR DATABASE (CHROMA DB FOR RAG)
# ---------------------------------------------------------
chroma_client = chromadb.Client()  # Runs in-memory locally
policy_collection = chroma_client.get_or_create_collection(name="store_policies")

# Sample policy chunks (in production, load these from PDF/Markdown files)
POLICY_DOCS = [
    "Shipping Policy: Standard shipping takes 3-5 business days. Express shipping takes 1-2 business days and costs $15.",
    "Return Policy: Unused items in original packaging can be returned within 30 days of delivery for a full refund.",
    "High-Value Escalation Policy: Any refund, replacement, or damaged item claim for orders valued over $100 MUST be escalated to a human specialist.",
    "Warranty Policy: Electronics include a 1-year manufacturer warranty covering hardware defects, excluding accidental water damage."
]

# Add documents to ChromaDB (automatically generates embeddings using default local model)
if policy_collection.count() == 0:
    policy_collection.add(
        documents=POLICY_DOCS,
        ids=[f"policy_{i}" for i in range(len(POLICY_DOCS))]
    )

def retrieve_policy(query: str, top_k: int = 2) -> str:
    """Searches ChromaDB for the most relevant store policy chunks."""
    results = policy_collection.query(query_texts=[query], n_results=top_k)
    matched_docs = results["documents"][0]
    return "\n".join(matched_docs)

# ---------------------------------------------------------
# 2. SETUP SQLITE DATABASE FOR LIVE ORDER DATA
# ---------------------------------------------------------
def init_db():
    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            item TEXT,
            amount REAL,
            status TEXT
        )
    """)
    cursor.execute("INSERT OR IGNORE INTO orders VALUES ('ORD101', 'Wireless Headphones', 79.99, 'Shipped')")
    cursor.execute("INSERT OR IGNORE INTO orders VALUES ('ORD102', 'Smartwatch Pro', 249.00, 'Delivered')")
    conn.commit()
    conn.close()

init_db()

# ---------------------------------------------------------
# 3. DEFINE AGENT TOOLS
# ---------------------------------------------------------
def get_order_status(order_id: str) -> str:
    conn = sqlite3.connect("orders.db")
    cursor = conn.cursor()
    cursor.execute("SELECT item, amount, status FROM orders WHERE order_id = ?", (order_id.upper(),))
    row = cursor.fetchone()
    conn.close()
    if row:
        return json.dumps({"order_id": order_id, "item": row[0], "amount": row[1], "status": row[2]})
    return json.dumps({"error": "Order not found"})

def escalate_to_human(reason: str, order_id: str = "N/A") -> str:
    return json.dumps({
        "escalated": True,
        "ticket_id": "ESC-9942",
        "reason": reason,
        "order_id": order_id,
        "message": "Transferring you to a human specialist now."
    })

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Fetch live order details and price from the database using an order ID.",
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
            "description": "Hand off to a human when refund/damage value exceeds $100 or when policies do not cover the user's issue.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string"},
                    "order_id": {"type": "string"}
                },
                "required": ["reason"]
            }
        }
    }
]

# ---------------------------------------------------------
# 4. RAG + AGENT CHAT ENDPOINT
# ---------------------------------------------------------
class ChatRequest(BaseModel):
    user_message: str

@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    # Step A: Retrieve relevant policy context via RAG
    relevant_policies = retrieve_policy(req.user_message)

    system_prompt = f"""
    You are an AI customer support agent. Answer using ONLY the retrieved store policies below and live order tools.
    
    RETRIEVED POLICIES:
    {relevant_policies}
    
    STRICT RULES:
    1. Always call `get_order_status` first if an order ID is provided.
    2. If the user asks for a refund/claim on an item over $100, or if the retrieved policies do not answer their question, call `escalate_to_human`.
    3. Never invent policies or guess order details.
    """

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": req.user_message}
    ]

    # Step B: Ask LLM to respond or pick a tool
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
        temperature=0.0  # Low temperature reduces hallucinations
    )

    msg = response.choices[0].message

    # Step C: Execute tool if requested
    if msg.tool_calls:
        messages.append(msg)
        tools_executed = []
        for tool_call in msg.tool_calls:
            fn_name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)
            tools_executed.append(fn_name)

            if fn_name == "get_order_status":
                result = get_order_status(**args)
            elif fn_name == "escalate_to_human":
                result = escalate_to_human(**args)
            else:
                result = json.dumps({"error": "Invalid tool"})

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result
            })

        final_reply = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.0
        )
        return {
            "reply": final_reply.choices[0].message.content,
            "retrieved_context": relevant_policies,
            "tools_used": tools_executed
        }

    return {
        "reply": msg.content,
        "retrieved_context": relevant_policies,
        "tools_used": []
  }
  

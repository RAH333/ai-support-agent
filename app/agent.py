import json
from openai import OpenAI
from app.config import OPENAI_API_KEY, MODEL_NAME, REFUND_ESCALATION_LIMIT
from app.rag import search_policies
from app.tools import TOOL_DEFINITIONS, execute_tool

client = OpenAI(api_key=OPENAI_API_KEY)

def run_support_agent(user_message: str, history: list[dict] | None = None) -> dict:
    """Runs the RAG + multi-step tool-calling loop."""
    retrieved_policies = search_policies(user_message)

    system_prompt = f"""
    You are a reliable customer support AI agent.
    Answer customer questions strictly using the RETRIEVED POLICIES below and live order tools.

    RETRIEVED POLICIES:
    {retrieved_policies}

    MANDATORY GUARDRAILS:
    1. Whenever an order ID is mentioned, ALWAYS call `get_order_status` first before answering.
    2. If a user asks for a refund, return, or replacement on an order exceeding ${REFUND_ESCALATION_LIMIT}, call `escalate_to_human`.
    3. If the retrieved policies do not clearly cover the customer's question, call `escalate_to_human`.
    4. Never guess order prices, statuses, or policy rules.
    """

    messages = [{"role": "system", "content": system_prompt}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    tools_used = []
    escalated = False

    # Allow up to 3 tool-calling hops (e.g., check order -> see price > $100 -> escalate)
    for _ in range(3):
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto",
            temperature=0.0
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            return {
                "reply": msg.content,
                "tools_used": tools_used,
                "escalated": escalated,
                "retrieved_context": retrieved_policies
            }

        messages.append(msg)
        for tool_call in msg.tool_calls:
            fn_name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)
            tools_used.append(fn_name)

            if fn_name == "escalate_to_human":
                escalated = True

            result = execute_tool(fn_name, args)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result
            })

    return {
        "reply": "I have routed your request to a human specialist for further assistance.",
        "tools_used": tools_used,
        "escalated": True,
        "retrieved_context": retrieved_policies
    }
  

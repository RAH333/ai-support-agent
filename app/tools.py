import json
import uuid
from app.database import fetch_order_by_id
from app.config import REFUND_ESCALATION_LIMIT

def escalate_to_human(reason: str, order_id: str = "N/A") -> str:
    """Creates an escalation ticket when high-stakes or uncertain conditions occur."""
    ticket_id = f"ESC-{uuid.uuid4().hex[:6].upper()}"
    return json.dumps({
        "escalated": True,
        "ticket_id": ticket_id,
        "order_id": order_id,
        "reason": reason,
        "message": "Your request has been routed to a human specialist."
    })

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Retrieve live order details, item name, price, and shipping status using an order ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order identifier, e.g., ORD101"
                    }
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": (
                f"Hand over the conversation to a human agent when a refund/damage claim exceeds "
                f"${REFUND_ESCALATION_LIMIT}, when the user is dissatisfied, or when policy rules are unclear."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {
                        "type": "string",
                        "description": "Clear explanation of why human intervention is required"
                    },
                    "order_id": {
                        "type": "string",
                        "description": "Order ID if applicable"
                    }
                },
                "required": ["reason"]
            }
        }
    }
]

def execute_tool(name: str, arguments: dict) -> str:
    """Dispatches tool calls safely."""
    if name == "get_order_status":
        return fetch_order_by_id(arguments.get("order_id", ""))
    if name == "escalate_to_human":
        return escalate_to_human(
            reason=arguments.get("reason", "Manual review required"),
            order_id=arguments.get("order_id", "N/A")
        )
    return json.dumps({"error": f"Unknown tool: {name}"})
  

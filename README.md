# Customer Support AI Agent with Human Escalation

Built for the **India AI Open — AI Engineer (Build)** track. This agent answers customer policy questions via RAG, queries live order tables via SQLite tool calling, and automatically escalates high-stakes requests to human specialists.

## Architecture
1. **RAG Layer (`app/rag.py`):** Indexes `data/store_policies.md` into ChromaDB to retrieve relevant policy sections without bloating prompts.
2. **Deterministic Data Tools (`app/database.py` & `app/tools.py`):** Exposes `get_order_status` for real-time SQL lookups and `escalate_to_human` for high-value refund guardrails.
3. **Multi-Hop Agent Loop (`app/agent.py`):** Supports sequential tool calls (e.g., inspecting an order's price before deciding whether to escalate).

## Quickstart
```bash
git clone https://github.com/RAH333/ai-support-agent.git
cd ai-support-agent
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # Add your OPENAI_API_KEY
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000` to test the chat interface, or run `pytest` to verify database and RAG retrieval tests.


# ai-support-agent
Separated in database logic, RAG retrieval, agent orchestration, and evaluation tests into clean modules

```
ai-support-agent/
├── data/
│   └── store_policies.md        # Markdown knowledge base for RAG
├── app/
│   ├── __init__.py              # Makes 'app' a Python package
│   ├── config.py                # Environment variables & model settings
│   ├── database.py              # SQLite order table & query functions
│   ├── rag.py                   # ChromaDB vector store & policy retriever
│   ├── tools.py                 # LLM tool schemas & execution handlers
│   ├── agent.py                 # Core OpenAI agent loop & guardrails
│   └── main.py                  # FastAPI endpoints & static UI server
├── static/
│   └── index.html               # Clean browser chat UI for live demo
├── tests/
│   └── test_agent.py            # Automated evaluation & edge-case tests
├── .env.example                 # Template for API keys
├── .gitignore                   # Files to exclude from Git
├── requirements.txt             # Python dependencies
└── README.md                    # Setup guide & architecture explanation
```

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

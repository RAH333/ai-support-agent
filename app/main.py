from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from app.database import init_db
from app.rag import load_policies_into_vector_db
from app.agent import run_support_agent

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    load_policies_into_vector_db()
    yield

app = FastAPI(title="AI Support Agent with Human Handoff", lifespan=lifespan)

class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []

@app.get("/")
def serve_ui():
    return FileResponse("static/index.html")

@app.post("/api/chat")
def chat_endpoint(req: ChatRequest):
    return run_support_agent(req.message, req.history)
  

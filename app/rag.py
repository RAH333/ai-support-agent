import os
import chromadb
from app.config import POLICY_FILE_PATH

chroma_client = chromadb.Client()
policy_collection = chroma_client.get_or_create_collection(name="store_policies")

def load_policies_into_vector_db():
    """Reads markdown policy sections and indexes them into ChromaDB."""
    if policy_collection.count() > 0:
        return

    if not os.path.exists(POLICY_FILE_PATH):
        raise FileNotFoundError(f"Policy file missing at {POLICY_FILE_PATH}")

    with open(POLICY_FILE_PATH, "r", encoding="utf-8") as f:
        raw_text = f.read()

    # Split markdown by section headers
    chunks = [
        section.strip()
        for section in raw_text.split("# ")
        if section.strip()
    ]

    policy_collection.add(
        documents=chunks,
        ids=[f"sec_{i}" for i in range(len(chunks))]
    )

def search_policies(query: str, top_k: int = 2) -> str:
    """Retrieves the top matching policy sections for a user query."""
    results = policy_collection.query(query_texts=[query], n_results=top_k)
    docs = results.get("documents", [[]])[0]
    return "\n\n".join(docs)
  

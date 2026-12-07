import pytest
from app.database import init_db, fetch_order_by_id
from app.rag import load_policies_into_vector_db, search_policies

@pytest.fixture(autouse=True)
def setup_env():
    init_db()
    load_policies_into_vector_db()

def test_order_lookup_valid():
    res = fetch_order_by_id("ORD101")
    assert "Wireless Headphones" in res

def test_order_lookup_invalid():
    res = fetch_order_by_id("ORD999")
    assert "does not exist" in res

def test_rag_policy_retrieval():
    context = search_policies("How many days do I have to return an item?")
    assert "30 days" in context
  

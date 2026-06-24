from review_agent.graph import build_graph

VULNERABLE_SNIPPET = """
import hashlib

def get_user(cursor, username):
    query = f"SELECT * FROM users WHERE username = '{username}'"
    cursor.execute(query)
    return cursor.fetchone()

def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()
"""


def test_graph_runs_end_to_end_without_llm():
    app = build_graph()
    result = app.invoke({
        "raw_input": VULNERABLE_SNIPPET,
        "filename_hint": "snippet.py",
        "use_llm": False,
        "complexity_threshold": 10,
    })
    assert "review_comment" in result
    assert len(result["security_findings"]) >= 2
    assert "SQL" in result["review_comment"] or "sql" in result["review_comment"].lower()


def test_graph_handles_clean_code():
    app = build_graph()
    result = app.invoke({
        "raw_input": "def add(a, b):\n    return a + b\n",
        "filename_hint": "snippet.py",
        "use_llm": False,
        "complexity_threshold": 10,
    })
    assert result["security_findings"] == []
    assert "Looks good" in result["review_comment"]

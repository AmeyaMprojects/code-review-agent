"""
Graph definition.

    START -> parse_input -> security_scanner    \
                          -> complexity_analyzer  -> summary_writer -> END
                          -> style_checker        /

The three analysis nodes run as parallel branches (LangGraph's "superstep"
model executes nodes with no dependency between them concurrently), and
summary_writer only fires once all three have completed and written their
findings into state. This is the standard fan-out / fan-in pattern.
"""
from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from review_agent.nodes import (
    complexity_node,
    parse_input_node,
    security_node,
    style_node,
    summary_node,
)
from review_agent.state import ReviewState


def build_graph():
    graph = StateGraph(ReviewState)

    graph.add_node("parse_input", parse_input_node)
    graph.add_node("security_scanner", security_node)
    graph.add_node("complexity_analyzer", complexity_node)
    graph.add_node("style_checker", style_node)
    graph.add_node("summary_writer", summary_node)

    graph.add_edge(START, "parse_input")

    # fan-out
    graph.add_edge("parse_input", "security_scanner")
    graph.add_edge("parse_input", "complexity_analyzer")
    graph.add_edge("parse_input", "style_checker")

    # fan-in
    graph.add_edge("security_scanner", "summary_writer")
    graph.add_edge("complexity_analyzer", "summary_writer")
    graph.add_edge("style_checker", "summary_writer")

    graph.add_edge("summary_writer", END)

    return graph.compile()


_app = None


def get_app():
    global _app
    if _app is None:
        _app = build_graph()
    return _app

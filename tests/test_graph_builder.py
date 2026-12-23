import networkx as nx

from impactscope.impact.graph_builder import build_dependency_graph


def test_build_dependency_graph():
    functions = [
        {
            "function_id": "app.py::calculate_total",
            "name": "calculate_total",
            "file_path": "app.py",
            "start_line": 1,
            "end_line": 2,
            "calls": [],
        },
        {
            "function_id": "app.py::process_payment",
            "name": "process_payment",
            "file_path": "app.py",
            "start_line": 4,
            "end_line": 6,
            "calls": ["calculate_total"],
        },
        {
            "function_id": "app.py::checkout",
            "name": "checkout",
            "file_path": "app.py",
            "start_line": 8,
            "end_line": 9,
            "calls": ["process_payment"],
        },
    ]

    graph = build_dependency_graph(functions)

    assert isinstance(graph, nx.DiGraph)
    assert graph.number_of_nodes() == 3
    assert graph.number_of_edges() == 2

    assert graph.has_edge(
        "app.py::process_payment",
        "app.py::calculate_total",
    )

    assert graph.has_edge(
        "app.py::checkout",
        "app.py::process_payment",
    )


def test_function_without_calls_has_no_edges():
    functions = [
        {
            "function_id": "app.py::start",
            "name": "start",
            "file_path": "app.py",
            "start_line": 1,
            "end_line": 2,
            "calls": [],
        }
    ]

    graph = build_dependency_graph(functions)

    assert graph.number_of_nodes() == 1
    assert graph.number_of_edges() == 0


def test_same_file_function_is_preferred():
    functions = [
        {
            "function_id": "a.py::calculate",
            "name": "calculate",
            "file_path": "a.py",
            "start_line": 1,
            "end_line": 2,
            "calls": [],
        },
        {
            "function_id": "b.py::calculate",
            "name": "calculate",
            "file_path": "b.py",
            "start_line": 1,
            "end_line": 2,
            "calls": [],
        },
        {
            "function_id": "a.py::checkout",
            "name": "checkout",
            "file_path": "a.py",
            "start_line": 4,
            "end_line": 5,
            "calls": ["calculate"],
        },
    ]

    graph = build_dependency_graph(functions)

    assert graph.has_edge(
        "a.py::checkout",
        "a.py::calculate",
    )

    assert not graph.has_edge(
        "a.py::checkout",
        "b.py::calculate",
    )


def test_unknown_function_call_is_ignored():
    functions = [
        {
            "function_id": "app.py::checkout",
            "name": "checkout",
            "file_path": "app.py",
            "start_line": 1,
            "end_line": 2,
            "calls": ["unknown_function"],
        }
    ]

    graph = build_dependency_graph(functions)

    assert graph.number_of_nodes() == 1
    assert graph.number_of_edges() == 0

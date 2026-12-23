import networkx as nx
import pytest

from impactscope.impact.impact_analyzer import analyze_impact


def create_sample_graph():
    graph = nx.DiGraph()

    graph.add_edges_from([
        ("checkout", "process_payment"),
        ("process_payment", "calculate_total"),
        ("generate_invoice", "process_payment"),
        ("send_email", "generate_invoice"),
    ])

    return graph


def test_detect_direct_and_indirect_impact():
    graph = create_sample_graph()

    results = analyze_impact(graph, ["calculate_total"])

    distances = {
        item["function_id"]: item["impact_distance"]
        for item in results
    }

    assert distances == {
        "calculate_total": 0,
        "process_payment": 1,
        "checkout": 2,
        "generate_invoice": 2,
        "send_email": 3,
    }


def test_multiple_changed_functions():
    graph = create_sample_graph()

    results = analyze_impact(
        graph,
        ["calculate_total", "generate_invoice"]
    )

    distances = {
        item["function_id"]: item["impact_distance"]
        for item in results
    }

    assert distances["calculate_total"] == 0
    assert distances["generate_invoice"] == 0
    assert distances["process_payment"] == 1
    assert distances["checkout"] == 2
    assert distances["send_email"] == 1


def test_unknown_changed_function_is_ignored():
    graph = create_sample_graph()

    results = analyze_impact(graph, ["unknown_function"])

    assert results == []


def test_no_changed_functions():
    graph = create_sample_graph()

    results = analyze_impact(graph, [])

    assert results == []


def test_cycles_do_not_cause_infinite_traversal():
    graph = nx.DiGraph()

    graph.add_edges_from([
        ("function_a", "function_b"),
        ("function_b", "function_a"),
    ])

    results = analyze_impact(graph, ["function_a"])

    distances = {
        item["function_id"]: item["impact_distance"]
        for item in results
    }

    assert distances == {
        "function_a": 0,
        "function_b": 1,
    }


def test_invalid_graph_raises_error():
    with pytest.raises(TypeError):
        analyze_impact({}, ["function_a"])

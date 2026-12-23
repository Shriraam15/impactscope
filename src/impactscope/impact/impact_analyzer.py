import networkx as nx


def analyze_impact(graph, changed_function_ids):
    """
    Find functions affected by changes using reverse graph traversal.

    Graph direction:
        caller -> callee

    Impact distance:
        0 = directly changed function
        1 = direct caller
        2 = caller of a direct caller
    """

    if not isinstance(graph, nx.DiGraph):
        raise TypeError("graph must be a NetworkX DiGraph")

    if isinstance(changed_function_ids, str):
        changed_function_ids = [changed_function_ids]

    # Reverse the graph so we can travel from changed functions
    # towards the functions that call them.
    reverse_graph = graph.reverse(copy=False)

    impact_distances = {}

    for function_id in changed_function_ids:
        if function_id not in graph:
            continue

        distances = nx.single_source_shortest_path_length(
            reverse_graph,
            function_id
        )

        for affected_id, distance in distances.items():
            if (
                affected_id not in impact_distances
                or distance < impact_distances[affected_id]
            ):
                impact_distances[affected_id] = distance

    results = [
        {
            "function_id": function_id,
            "impact_distance": distance,
        }
        for function_id, distance in impact_distances.items()
    ]

    return sorted(
        results,
        key=lambda item: (item["impact_distance"], item["function_id"])
    )

import networkx as nx


def build_dependency_graph(functions):
    """
    Build a directed dependency graph from AST-extracted functions.

    Edge direction:
        caller -> callee

    Each function must contain:
        function_id, name, file_path, calls
    """

    graph = nx.DiGraph()

    # Add all functions as graph nodes.
    for function in functions:
        graph.add_node(
            function["function_id"],
            name=function["name"],
            file_path=function["file_path"],
            start_line=function["start_line"],
            end_line=function["end_line"],
        )

    # Build a lookup using function names.
    functions_by_name = {}

    for function in functions:
        functions_by_name.setdefault(
            function["name"], []
        ).append(function)

    # Resolve each function call and create dependency edges.
    for caller in functions:
        for called_name in caller["calls"]:
            candidates = functions_by_name.get(called_name, [])

            if not candidates:
                continue

            # Prefer a function in the same file.
            same_file = [
                candidate
                for candidate in candidates
                if candidate["file_path"] == caller["file_path"]
            ]

            if len(same_file) == 1:
                callee = same_file[0]
            elif len(same_file) > 1:
                continue
            elif len(candidates) == 1:
                callee = candidates[0]
            else:
                # Avoid guessing when a name is ambiguous.
                continue

            graph.add_edge(
                caller["function_id"],
                callee["function_id"],
            )

    return graph

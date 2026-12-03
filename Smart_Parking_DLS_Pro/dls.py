def depth_limited_search(graph, start, goal_nodes, limit):
    """
    Depth-Limited Search (DLS).
    Searches a graph only up to the requested depth.
    Returns the first available parking slot found within the limit.
    """
    visited = []
    path = []
    explored_edges = []

    def dfs(node, depth, ancestors):
        visited.append({"node": node, "depth": depth})

        if node in goal_nodes:
            path.append(node)
            return True

        if depth >= limit:
            return False

        for neighbor in graph.get(node, []):
            if neighbor in ancestors:
                continue

            explored_edges.append({"from": node, "to": neighbor})
            if dfs(neighbor, depth + 1, ancestors | {neighbor}):
                path.append(node)
                return True

        return False

    found = dfs(start, 0, {start})

    if found:
        path.reverse()

    return {
        "found": found,
        "path": path,
        "visited": visited,
        "explored_edges": explored_edges,
        "depth_limit": limit,
        "depth_reached": max((x["depth"] for x in visited), default=0),
        "nodes_explored": len(visited),
        "message": f"Slot {path[-1]} found." if found else
                   f"No suitable slot found within depth {limit}."
    }

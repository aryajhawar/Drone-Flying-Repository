
import math
import heapq


def euclidean_dist(p1, p2):
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def greedy_drone_path(grid, start, goal):
    rows, cols = len(grid), len(grid[0])

    # Check that start and goal are inside the grid
    for r, c in (start, goal):
        if not (0 <= r < rows and 0 <= c < cols):
            return None
        if grid[r][c] != 0:
            return None

    # Priority queue containing possible locations
    frontier = [(euclidean_dist(start, goal), start)]

    visited = {start}
    parent = {start: None}

    # Eight possible movement directions
    directions = [
        (-1, 0), (1, 0),
        (0, -1), (0, 1),
        (-1, -1), (-1, 1),
        (1, -1), (1, 1)
    ]

    while frontier:

        # Select the location closest to the goal
        _, current = heapq.heappop(frontier)

        # Reconstruct the route when the goal is reached
        if current == goal:
            path = []

            while current is not None:
                path.append(current)
                current = parent[current]

            return path[::-1]

        # Explore neighboring locations
        for dr, dc in directions:
            nr = current[0] + dr
            nc = current[1] + dc

            # Check grid boundaries
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue

            # Avoid obstacles and visited locations
            if grid[nr][nc] != 0 or (nr, nc) in visited:
                continue

            # Prevent diagonal movement across obstacle corners
            if dr != 0 and dc != 0:
                if grid[current[0] + dr][current[1]] != 0:
                    continue

                if grid[current[0]][current[1] + dc] != 0:
                    continue

            neighbor = (nr, nc)

            visited.add(neighbor)
            parent[neighbor] = current

            distance = euclidean_dist(neighbor, goal)

            heapq.heappush(frontier, (distance, neighbor))

    # No valid route exists
    return None

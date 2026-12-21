
from collections import deque
from waypoint_generator import generate_waypoints


def find_connection(grid, start, goal):

    rows = len(grid)
    cols = len(grid[0])

    queue = deque([start])
    parent = {start: None}

    directions = [
        (-1, 0),
        (1, 0),
        (0, -1),
        (0, 1)
    ]

    while queue:

        current = queue.popleft()

        if current == goal:

            path = []

            while current is not None:
                path.append(current)
                current = parent[current]

            return path[::-1]

        for dr, dc in directions:

            nr = current[0] + dr
            nc = current[1] + dc

            neighbor = (nr, nc)

            if not (0 <= nr < rows and 0 <= nc < cols):
                continue

            if grid[nr][nc] != 0 or neighbor in parent:
                continue

            parent[neighbor] = current
            queue.append(neighbor)

    return None


def generate_coverage_path(grid):

    if not grid or not grid[0]:
        raise ValueError("Grid cannot be empty.")

    rows = len(grid)
    cols = len(grid[0])

    if any(len(row) != cols for row in grid):
        raise ValueError("Grid must be rectangular.")

    targets = []

    # Generate the lawnmower sampling pattern
    for row in range(rows):

        if row % 2 == 0:
            columns = range(cols)

        else:
            columns = range(cols - 1, -1, -1)

        for col in columns:

            if grid[row][col] == 0:
                targets.append((row, col))

    if not targets:
        raise ValueError("No free sampling locations.")

    path = [targets[0]]

    # Connect consecutive sampling locations
    for target in targets[1:]:

        connection = find_connection(
            grid,
            path[-1],
            target
        )

        if connection is None:
            raise ValueError(
                f"Sampling point {target} is unreachable."
            )

        path.extend(connection[1:])

    return path


def generate_multi_altitude_path(
    grid,
    altitudes,
    cell_size=2.0
):

    if not altitudes:
        raise ValueError("Provide at least one altitude.")

    coverage_path = generate_coverage_path(grid)

    full_path = []

    for index, altitude in enumerate(altitudes):

        waypoints = generate_waypoints(
            grid,
            coverage_path,
            cell_size=cell_size,
            altitude=altitude
        )

        # Reverse every second layer
        if index % 2 != 0:
            waypoints.reverse()

        full_path.extend(waypoints)

    return full_path


if __name__ == "__main__":

    airspace = [
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0]
    ]

    altitudes = [2.0, 4.0, 6.0]

    flight_path = generate_multi_altitude_path(
        airspace,
        altitudes,
        cell_size=2.0
    )

    print("Multi-altitude coverage path:")

    for i, waypoint in enumerate(flight_path):
        print(f"Waypoint {i + 1}: {waypoint}")

    print("Total waypoints:", len(flight_path))

    print(
        "Unique sampling locations:",
        len(set(flight_path))
    )

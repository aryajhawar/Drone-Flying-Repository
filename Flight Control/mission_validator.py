
import math

from coverage_planner import generate_multi_altitude_path


def validate_mission(
    grid,
    waypoints,
    altitudes,
    cell_size=2.0,
    max_altitude=8.0,
    max_distance=100.0
):

    # Validate the grid
    if not grid or not grid[0]:
        raise ValueError("Grid is empty.")

    rows = len(grid)
    cols = len(grid[0])

    if any(len(row) != cols for row in grid):
        raise ValueError("Grid must be rectangular.")

    if not waypoints or not altitudes:
        raise ValueError("Mission is empty.")

    for value in (cell_size, max_altitude, max_distance):
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Invalid mission constraints.")

    if any(
        not math.isfinite(z) or not (0 < z <= max_altitude)
        for z in altitudes
    ):
        raise ValueError("Invalid altitude layers.")

    if any(a >= b for a, b in zip(altitudes, altitudes[1:])):
        raise ValueError("Altitudes must be increasing.")

    # Identify all accessible grid cells
    free_cells = {
        (r, c)
        for r in range(rows)
        for c in range(cols)
        if grid[r][c] == 0
    }

    if not free_cells:
        raise ValueError("No free cells.")

    start_row, start_col = min(free_cells)

    # Identify all required sampling positions
    expected = {
        (r, c, layer)
        for r, c in free_cells
        for layer in range(len(altitudes))
    }

    visited = set()
    positions = []
    total_distance = 0.0

    # Validate each waypoint
    for i, waypoint in enumerate(waypoints):

        east, north, up = waypoint

        if not all(math.isfinite(v) for v in waypoint):
            raise ValueError("Invalid waypoint coordinates.")

        if not (0 < up <= max_altitude):
            raise ValueError("Altitude limit exceeded.")

        # Convert coordinates back into grid cells
        row_value = start_row - north / cell_size
        col_value = start_col + east / cell_size

        row = round(row_value)
        col = round(col_value)

        if (
            abs(row_value - row) > 1e-6
            or abs(col_value - col) > 1e-6
        ):
            raise ValueError("Waypoint is not on the grid.")

        if not (0 <= row < rows and 0 <= col < cols):
            raise ValueError("Waypoint outside grid.")

        if grid[row][col] != 0:
            raise ValueError(
                f"Obstacle at waypoint {i + 1}."
            )

        # Identify altitude layer
        layer = min(
            range(len(altitudes)),
            key=lambda j: abs(altitudes[j] - up)
        )

        if abs(altitudes[layer] - up) > 1e-6:
            raise ValueError("Unexpected altitude.")

        positions.append((row, col, layer))
        visited.add((row, col, layer))

    if positions[0] != (start_row, start_col, 0):
        raise ValueError("Incorrect starting position.")

    # Validate movement between waypoints
    for i in range(len(positions) - 1):

        r1, c1, h1 = positions[i]
        r2, c2, h2 = positions[i + 1]

        horizontal_steps = abs(r2 - r1) + abs(c2 - c1)

        if h1 == h2:

            if horizontal_steps != 1:
                raise ValueError(
                    "Invalid horizontal movement."
                )

        else:

            if horizontal_steps != 0 or h2 != h1 + 1:
                raise ValueError(
                    "Invalid altitude transition."
                )

        total_distance += math.dist(
            waypoints[i],
            waypoints[i + 1]
        )

    if total_distance > max_distance:
        raise ValueError("Maximum distance exceeded.")

    # Check sampling coverage
    coverage = len(visited) / len(expected) * 100

    if visited != expected:
        raise ValueError(
            f"Incomplete coverage: {coverage:.2f}%"
        )

    return {
        "total_waypoints": len(waypoints),
        "unique_locations": len(visited),
        "coverage_percent": coverage,
        "total_distance": total_distance,
        "highest_altitude": max(p[2] for p in waypoints)
    }


if __name__ == "__main__":

    airspace = [
        [0, 0, 0],
        [0, 1, 0],
        [0, 0, 0]
    ]

    altitudes = [2.0, 4.0, 6.0]

    waypoints = generate_multi_altitude_path(
        airspace,
        altitudes,
        cell_size=2.0
    )

    report = validate_mission(
        airspace,
        waypoints,
        altitudes
    )

    print("MISSION VALIDATION PASSED")
    print("-------------------------")

    for key, value in report.items():
        print(f"{key}: {value}")

    # Test invalid missions
    tests = [
        ("Altitude limit", waypoints, 4.0, 100.0),
        ("Distance limit", waypoints, 8.0, 30.0),
        ("Incomplete coverage", waypoints[:-1], 8.0, 100.0)
    ]

    print("\nRunning rejection tests:")

    for name, test_path, altitude_limit, distance_limit in tests:

        try:
            validate_mission(
                airspace,
                test_path,
                altitudes,
                max_altitude=altitude_limit,
                max_distance=distance_limit
            )

        except ValueError as error:
            print(f"TEST PASSED - {name} correctly rejected: {error}")

        else:
            raise AssertionError(
                f"TEST FAILED - {name} incorrectly accepted."
            )


import math

from path_validator import validate_path


def generate_waypoints(grid, path, cell_size=2.0, altitude=5.0):

    # Validate our path before converting it
    valid, message = validate_path(grid, path)

    if not valid:
        raise ValueError(message)

    # Validate distance and altitude values
    if not math.isfinite(cell_size) or cell_size <= 0:
        raise ValueError("Cell size must be positive.")

    if not math.isfinite(altitude) or altitude < 0:
        raise ValueError("Invalid altitude.")

    # Starting position becomes our horizontal origin
    start_row, start_col = path[0]

    waypoints = []

    for row, col in path:

        # Convert grid coordinates to meters
        east = (col - start_col) * cell_size

        north = (start_row - row) * cell_size

        up = altitude

        waypoint = (east, north, up)

        waypoints.append(waypoint)

    return waypoints


if __name__ == "__main__":

    grid = [
        [0, 0, 0],
        [0, 1, 0],
        [0, 0, 0]
    ]

    path = [
        (0, 0),
        (1, 0),
        (2, 0),
        (2, 1),
        (2, 2)
    ]

    waypoints = generate_waypoints(
        grid,
        path,
        cell_size=2.0,
        altitude=5.0
    )

    print("Generated waypoints:")

    for i, waypoint in enumerate(waypoints):
        print(f"Waypoint {i + 1}: {waypoint}")

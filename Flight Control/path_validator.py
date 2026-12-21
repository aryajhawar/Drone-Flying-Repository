
def validate_path(grid, path):

    if not grid or not grid[0]:
        return False, "Grid is empty."

    if not path:
        return False, "No valid path was generated."

    rows = len(grid)
    cols = len(grid[0])

    if any(len(row) != cols for row in grid):
        return False, "Grid must be rectangular."

    # Check every coordinate
    for row, col in path:

        if not (0 <= row < rows and 0 <= col < cols):
            return False, f"Point {(row, col)} is outside the grid."

        if grid[row][col] != 0:
            return False, f"Obstacle detected at {(row, col)}."

    # Check movement between consecutive coordinates
    for i in range(len(path) - 1):

        r1, c1 = path[i]
        r2, c2 = path[i + 1]

        dr = abs(r2 - r1)
        dc = abs(c2 - c1)

        if max(dr, dc) != 1:
            return False, "Invalid movement between points."

        # Check for diagonal corner cutting
        if dr == 1 and dc == 1:

            if grid[r1][c2] != 0 or grid[r2][c1] != 0:
                return False, "Diagonal movement crosses an obstacle corner."

    return True, "Path is valid."


if __name__ == "__main__":

    airspace = [
        [0, 0, 0],
        [0, 1, 0],
        [0, 0, 0]
    ]

    valid_path = [
        (0, 0),
        (1, 0),
        (2, 0),
        (2, 1),
        (2, 2)
    ]

    invalid_path = [
        (0, 0),
        (1, 0),
        (2, 1),
        (2, 2)
    ]

    print("Test 1:", validate_path(airspace, valid_path))
    print("Test 2:", validate_path(airspace, invalid_path))

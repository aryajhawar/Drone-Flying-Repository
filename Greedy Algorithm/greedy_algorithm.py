import math


def euclidean_dist(p1, p2):
  return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def greedy_drone_path(grid, start, goal):
  """
    grid: 2D list where 0 = free airspace, 1 = obstacle/no-fly zone
    start, goal: (row, col) tuples
    """
  rows, cols = len(grid), len(grid[0])
  current = start
  path = [current]
  visited = {current}

  # 8-directional movement (allows diagonal flight)
  directions = [
      (-1, 0),
      (1, 0),
      (0, -1),
      (0, 1),
      (-1, -1),
      (-1, 1),
      (1, -1),
      (1, 1),
  ]

  while current != goal:
    neighbors = []
    for dr, dc in directions:
      nr, nc = current[0] + dr, current[1] + dc
      if 0 <= nr < rows and 0 <= nc < cols:
        if grid[nr][nc] == 0 and (nr, nc) not in visited:
          dist = euclidean_dist((nr, nc), goal)
          neighbors.append((dist, (nr, nc)))

    if not neighbors:
      # Greedy dead-end: no unvisited valid neighbors
      return None

    # Greedily pick the neighbor closest to the goal
    neighbors.sort(key=lambda x: x[0])
    current = neighbors[0][1]
    visited.add(current)
    path.append(current)

  return path


# Example Usage
airspace = [
    [0, 0, 0, 0, 0],
    [0, 1, 1, 1, 0],
    [0, 0, 0, 1, 0],
    [0, 1, 0, 0, 0],
    [0, 0, 0, 0, 0],
]
print("Greedy Path:", greedy_drone_path(airspace, (0, 0), (4, 4)))


from greedy_algorithm_new import greedy_drone_path


airspace = [
    [0, 0, 0, 0, 0],
    [0, 1, 1, 1, 0],
    [0, 0, 0, 1, 0],
    [0, 1, 0, 0, 0],
    [0, 0, 0, 0, 0],
]

start = (0, 0)
goal = (4, 4)

path = greedy_drone_path(airspace, start, goal)

if path is None:
    print("ERROR: No valid path found.")
else:
    print("Path successfully calculated!")
    print("Greedy Path:", path)
    print("Number of movements:", len(path) - 1)

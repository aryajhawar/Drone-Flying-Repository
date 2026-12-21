
import math
import numpy as np
import matplotlib.pyplot as plt

from matplotlib.animation import FuncAnimation
from matplotlib.colors import ListedColormap
from greedy_algorithm import greedy_drone_path


# Define the airspace
airspace = [
    [0, 0, 0, 0, 0],
    [0, 1, 1, 1, 0],
    [0, 0, 0, 1, 0],
    [0, 1, 0, 0, 0],
    [0, 0, 0, 0, 0],
]

start = (0, 0)
goal = (4, 4)

# Calculate the path
path = greedy_drone_path(airspace, start, goal)

if path is None:
    print("No valid path found.")
    raise SystemExit

# Calculate total path distance
total_distance = sum(
    math.dist(path[i], path[i + 1])
    for i in range(len(path) - 1)
)

print("Calculated Path:", path)
print("Total Distance:", total_distance, "grid units")

# Convert the airspace into a NumPy array
grid = np.array(airspace)

# Create the figure
fig, ax = plt.subplots(figsize=(7, 7))

# Define colors for free space and obstacles
cmap = ListedColormap(["white", "dimgray"])

ax.imshow(grid, cmap=cmap, vmin=0, vmax=1)

# Configure the grid lines
rows, cols = grid.shape

ax.set_xticks(np.arange(cols))
ax.set_yticks(np.arange(rows))

ax.set_xticks(np.arange(-0.5, cols, 1), minor=True)
ax.set_yticks(np.arange(-0.5, rows, 1), minor=True)

ax.grid(which="minor", color="gray", linewidth=1)
ax.tick_params(which="minor", length=0)

ax.set_xlabel("Column")
ax.set_ylabel("Row")

# Mark the starting point
ax.scatter(
    start[1], start[0],
    color="green",
    s=200,
    label="Start"
)

# Mark the destination
ax.scatter(
    goal[1], goal[0],
    color="red",
    s=200,
    label="Goal"
)

# Draw the complete planned route
path_rows = [point[0] for point in path]
path_cols = [point[1] for point in path]

ax.plot(
    path_cols,
    path_rows,
    linestyle="--",
    color="lightblue",
    label="Planned Path"
)

# Create the animated drone marker
drone, = ax.plot(
    [start[1]], [start[0]],
    marker="o",
    color="blue",
    markersize=12,
    linestyle="None",
    label="Drone"
)

# Create the animated traveled path
trail, = ax.plot(
    [], [],
    color="blue",
    linewidth=2,
    label="Traveled Path"
)

# Update the animation
def update(frame):
    row, col = path[frame]

    drone.set_data([col], [row])

    trail.set_data(
        path_cols[:frame + 1],
        path_rows[:frame + 1]
    )

    ax.set_title(
        f"Greedy Drone Simulation | "
        f"Step {frame}/{len(path) - 1}"
    )

    return drone, trail


# Create the animation
animation = FuncAnimation(
    fig,
    update,
    frames=len(path),
    interval=700,
    repeat=False
)

ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1))

plt.tight_layout()

# Display the simulation
plt.show()

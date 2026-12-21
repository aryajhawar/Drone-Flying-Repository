
import matplotlib.pyplot as plt
from itertools import groupby

from coverage_planner import (
    generate_coverage_path,
    generate_multi_altitude_path
)


def visualize_coverage(
    grid,
    altitudes,
    cell_size=2.0
):

    flight_path = generate_multi_altitude_path(
        grid,
        altitudes,
        cell_size
    )

    # Create the 3D plotting window
    fig = plt.figure(figsize=(10, 8))

    ax = fig.add_subplot(111, projection="3d")

    colors = plt.cm.viridis(
        [i / max(1, len(altitudes) - 1)
         for i in range(len(altitudes))]
    )

    # Separate the route into altitude layers
    layers = []

    for altitude, points in groupby(
        flight_path,
        key=lambda point: point[2]
    ):
        layers.append((altitude, list(points)))

    # Draw each altitude layer
    for i, (altitude, points) in enumerate(layers):

        x, y, z = zip(*points)

        ax.plot(
            x, y, z,
            color=colors[i],
            linewidth=2,
            label=f"Altitude: {altitude} m"
        )

        # Draw sampling positions
        ax.scatter(
            x, y, z,
            color=colors[i],
            s=35
        )

    # Draw transitions between altitude layers
    for i in range(len(flight_path) - 1):

        current = flight_path[i]
        following = flight_path[i + 1]

        if current[2] != following[2]:

            x, y, z = zip(current, following)

            ax.plot(
                x, y, z,
                color="purple",
                linestyle="--",
                linewidth=2
            )

    # Find the horizontal reference point
    start_row, start_col = generate_coverage_path(grid)[0]

    # Display obstacles at every altitude
    obstacle_label = True

    for row in range(len(grid)):

        for col in range(len(grid[row])):

            if grid[row][col] != 0:

                east = (col - start_col) * cell_size
                north = (start_row - row) * cell_size

                for altitude in altitudes:

                    ax.scatter(
                        east,
                        north,
                        altitude,
                        color="red",
                        marker="x",
                        s=100,
                        label="Obstacle" if obstacle_label else None
                    )

                    obstacle_label = False

    # Mark the start position
    ax.scatter(
        *flight_path[0],
        color="limegreen",
        s=130,
        marker="o",
        label="Start"
    )

    # Mark the end position
    ax.scatter(
        *flight_path[-1],
        color="black",
        s=130,
        marker="*",
        label="End"
    )

    # Add graph labels
    ax.set_xlabel("East (meters)")
    ax.set_ylabel("North (meters)")
    ax.set_zlabel("Altitude (meters)")

    ax.set_title(
        "AVX - Multi-Altitude Coverage Simulation"
    )

    # Set initial viewing angle
    ax.view_init(elev=25, azim=-55)

    ax.legend()
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":

    airspace = [
        [0, 0, 0, 0, 0],
        [0, 1, 1, 1, 0],
        [0, 0, 0, 1, 0],
        [0, 1, 0, 0, 0],
        [0, 0, 0, 0, 0]
    ]

    altitudes = [2.0, 4.0, 6.0]

    visualize_coverage(
        airspace,
        altitudes,
        cell_size=2.0
    )

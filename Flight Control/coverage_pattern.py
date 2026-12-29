"""Shared local geometry for the simulation export and the GPS preview."""

from coverage_planner import generate_multi_altitude_path
from mission_validator import validate_mission

GRID = [
    [0, 0, 0],
    [0, 1, 0],
    [0, 0, 0],
]
ALTITUDES = [2.0, 4.0, 6.0]
CELL_SIZE = 2.0


def validated_pattern():
    points = generate_multi_altitude_path(GRID, ALTITUDES, CELL_SIZE)
    report = validate_mission(GRID, points, ALTITUDES, cell_size=CELL_SIZE)
    return points, report

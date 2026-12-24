import json
from pathlib import Path

from coverage_planner import generate_multi_altitude_path
from mission_validator import validate_mission
from gps_converter import convert_waypoints


def export_mission():

    # Define the example airspace
    grid = [
        [0, 0, 0],
        [0, 1, 0],
        [0, 0, 0]
    ]

    altitudes = [2.0, 4.0, 6.0]
    cell_size = 2.0

    # Dummy coordinates for offline testing ONLY
    origin_lat = 47.3977419
    origin_lon = 8.545594
    home_altitude = 488.0

    # Generate local waypoints
    waypoints = generate_multi_altitude_path(
        grid,
        altitudes,
        cell_size
    )

    # Validate before exporting
    validate_mission(
        grid,
        waypoints,
        altitudes,
        cell_size=cell_size
    )

    # Convert local coordinates to GPS coordinates
    gps_waypoints = convert_waypoints(
        waypoints,
        origin_lat,
        origin_lon
    )

    mission_items = []

    # Convert each GPS waypoint into a mission item
    for index, (lat, lon, alt) in enumerate(
        gps_waypoints, start=1
    ):

        item = {
            "type": "SimpleItem",
            "command": 16,
            "frame": 3,
            "doJumpId": index,
            "autoContinue": True,
            "Altitude": alt,
            "AltitudeMode": 1,
            "AMSLAltAboveTerrain": None,
            "params": [
                0,
                0,
                0,
                None,
                lat,
                lon,
                alt
            ]
        }

        mission_items.append(item)

    # Construct the QGroundControl plan
    plan = {
        "fileType": "Plan",
        "groundStation": "QGroundControl",
        "version": 1,

        "mission": {
            "version": 2,
            "firmwareType": 12,
            "vehicleType": 2,
            "globalPlanAltitudeMode": 1,
            "cruiseSpeed": 2.0,
            "hoverSpeed": 1.0,
            "plannedHomePosition": [
                origin_lat,
                origin_lon,
                home_altitude
            ],
            "items": mission_items
        },

        "geoFence": {
            "circles": [],
            "polygons": [],
            "version": 2
        },

        "rallyPoints": {
            "points": [],
            "version": 2
        }
    }

    # Save the plan in the same folder as this script
    output_file = Path(__file__).parent / "SIMULATION_ONLY.plan"

    with open(output_file, "w") as file:
        json.dump(plan, file, indent=4, allow_nan=False)

    print("Mission validated successfully.")
    print(f"Total waypoints: {len(mission_items)}")
    print(f"Mission exported to: {output_file}")
    print("FOR OFFLINE REVIEW ONLY - DO NOT FLY.")


if __name__ == "__main__":
    export_mission()
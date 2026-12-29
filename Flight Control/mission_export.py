import json
from pathlib import Path

from coverage_pattern import validated_pattern
from gps_converter import convert_waypoints


def navigation_item(index, command, lat, lon, alt, hold=0):
    return {
        "type": "SimpleItem",
        "command": command,
        "frame": 3,
        "doJumpId": index,
        "autoContinue": True,
        "Altitude": alt,
        "AltitudeMode": 1,
        "AMSLAltAboveTerrain": None,
        "params": [
            hold,
            0,
            0,
            None,
            lat,
            lon,
            alt
        ]
    }


def qgc_plan(mission_items, origin_lat, origin_lon, home_altitude, firmware, vehicle_type):
    # Construct the QGroundControl plan
    return {
        "fileType": "Plan",
        "groundStation": "QGroundControl",
        "version": 1,

        "mission": {
            "version": 2,
            "firmwareType": firmware,
            "vehicleType": vehicle_type,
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


def export_mission():

    # Dummy coordinates for offline testing ONLY
    origin_lat = 47.3977419
    origin_lon = 8.545594
    home_altitude = 488.0

    waypoints, _ = validated_pattern()

    # Convert local coordinates to GPS coordinates
    gps_waypoints = convert_waypoints(
        waypoints,
        origin_lat,
        origin_lon
    )

    mission_items = [navigation_item(i, 16, *point)
                     for i, point in enumerate(gps_waypoints, start=1)]
    plan = qgc_plan(mission_items, origin_lat, origin_lon, home_altitude, 12, 2)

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

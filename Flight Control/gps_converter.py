
import math

from geographiclib.geodesic import Geodesic

from coverage_planner import generate_multi_altitude_path
from mission_validator import validate_mission


def local_to_gps(
    east,
    north,
    up,
    origin_lat,
    origin_lon
):

    # Validate numerical inputs
    values = [east, north, up, origin_lat, origin_lon]

    if not all(math.isfinite(v) for v in values):
        raise ValueError("Invalid coordinate values.")

    # Validate GPS origin
    if not (-90 < origin_lat < 90):
        raise ValueError("Invalid origin latitude.")

    if not (-180 <= origin_lon <= 180):
        raise ValueError("Invalid origin longitude.")

    # Calculate horizontal distance from origin
    distance = math.hypot(east, north)

    # Calculate bearing clockwise from north
    bearing = math.degrees(
        math.atan2(east, north)
    ) % 360

    # Calculate geographic destination
    result = Geodesic.WGS84.Direct(
        origin_lat,
        origin_lon,
        bearing,
        distance
    )

    latitude = result["lat2"]
    longitude = result["lon2"]

    # Preserve relative altitude
    relative_altitude = up

    return (
        latitude,
        longitude,
        relative_altitude
    )


def convert_waypoints(
    waypoints,
    origin_lat,
    origin_lon
):

    gps_waypoints = []

    for east, north, up in waypoints:

        gps_point = local_to_gps(
            east,
            north,
            up,
            origin_lat,
            origin_lon
        )

        gps_waypoints.append(gps_point)

    return gps_waypoints


if __name__ == "__main__":

    airspace = [
        [0, 0, 0],
        [0, 1, 0],
        [0, 0, 0]
    ]

    altitudes = [2.0, 4.0, 6.0]

    # Dummy geographic origin for offline testing only
    origin_lat = 0.0
    origin_lon = 0.0

    # Generate local waypoints
    local_waypoints = generate_multi_altitude_path(
        airspace,
        altitudes,
        cell_size=2.0
    )

    # Validate the local mission before conversion
    validate_mission(
        airspace,
        local_waypoints,
        altitudes,
        cell_size=2.0,
        max_altitude=8.0,
        max_distance=100.0
    )

    # Convert to GPS coordinates
    gps_waypoints = convert_waypoints(
        local_waypoints,
        origin_lat,
        origin_lon
    )

    print("GPS WAYPOINTS - SIMULATION ONLY")
    print("-------------------------------")

    for i, (lat, lon, alt) in enumerate(gps_waypoints):

        print(
            f"Waypoint {i + 1}: "
            f"Latitude={lat:.8f}, "
            f"Longitude={lon:.8f}, "
            f"Altitude={alt:.2f} m"
        )

    print("\nTotal GPS waypoints:", len(gps_waypoints))

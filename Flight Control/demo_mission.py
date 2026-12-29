"""Build a supervised QGroundControl mission from one fresh, disarmed GPS capture."""

import argparse
import json
import math
import sys
import tempfile
import webbrowser
from datetime import datetime
from pathlib import Path

from pymavlink.dialects.v20 import common as mav

from coverage_pattern import ALTITUDES, CELL_SIZE, GRID, validated_pattern
from coverage_planner import find_connection
from gps_converter import convert_waypoints
from live_preview import HERE, preview_data, write_preview
from mission_export import navigation_item, qgc_plan
from mission_validator import validate_mission
from pixhawk_position import Origin, read_origin, wait_for_port
from preflight_check import check_preflight

FIRMWARE = {"px4": mav.MAV_AUTOPILOT_PX4, "arducopter": mav.MAV_AUTOPILOT_ARDUPILOTMEGA}
SPEED = 1.0
HOLD_SECONDS = 1
MAX_DISTANCE = 100.0


def route():
    """Finish the coverage pass, then walk free cells back at the final height."""
    points, _ = validated_pattern()
    count = len(points)
    home = min((r, c) for r, row in enumerate(GRID) for c, cell in enumerate(row) if not cell)
    east, north, height = points[-1]
    last = home[0] - round(north / CELL_SIZE), home[1] + round(east / CELL_SIZE)
    back = find_connection(GRID, last, home)
    if not back:
        raise ValueError("No connected return path to the origin.")
    for r, c in back[1:]:
        points.append(((c - home[1]) * CELL_SIZE, (home[0] - r) * CELL_SIZE, height))
    report = validate_mission(GRID, points, ALTITUDES, CELL_SIZE, max_distance=MAX_DISTANCE)
    distance = points[0][2] + report["total_distance"] + height
    if points[-1][:2] != (0, 0) or distance > MAX_DISTANCE:
        raise ValueError("Invalid return or complete mission exceeds the distance limit.")
    return points, count, distance


def check_origin(origin, simulation):
    if origin.vehicle_type != mav.MAV_TYPE_QUADROTOR or origin.autopilot not in FIRMWARE.values():
        raise ValueError("Only PX4 and ArduPilot quadcopters are supported. Check the heartbeat.")
    if (not -90 < origin.latitude < 90 or not -180 <= origin.longitude <= 180
            or (origin.latitude, origin.longitude) == (0, 0)
            or origin.altitude_msl is None or not math.isfinite(origin.altitude_msl)):
        raise ValueError("Invalid launch coordinates or MSL altitude.")
    if simulation:
        return
    if not 1 <= origin.system_id <= 255 or origin.fix_type not in (3, 4, 5, 6):
        raise ValueError("Missing aircraft identity or valid GPS fix.")
    if origin.accuracy_m is None or not 0 < origin.accuracy_m < CELL_SIZE / 2:
        raise ValueError("GPS horizontal accuracy unavailable or too coarse for this grid. "
                         "Use the preview only. Check GPS_RAW_INT.h_acc on MAVLink 2.")
    if origin.gps_offset_m is None or not 0 <= origin.gps_offset_m < CELL_SIZE / 2:
        raise ValueError("Raw GPS and filtered launch positions disagree. Check the estimator.")


def build_mission(origin, *, simulation=False, site=None):
    check_origin(origin, simulation)
    local, count, distance = route()
    coords = convert_waypoints(local, origin.latitude, origin.longitude)
    lat, lon = origin.latitude, origin.longitude
    items = [
        navigation_item(1, mav.MAV_CMD_NAV_TAKEOFF, lat, lon, local[0][2]),
        {"type": "SimpleItem", "command": mav.MAV_CMD_DO_CHANGE_SPEED,
         "frame": mav.MAV_FRAME_MISSION, "doJumpId": 2, "autoContinue": True,
         "params": [mav.SPEED_TYPE_GROUNDSPEED, SPEED, -1, 0, 0, 0, 0]},
    ]
    for point in coords:
        items.append(navigation_item(len(items) + 1, mav.MAV_CMD_NAV_WAYPOINT,
                                     *point, hold=HOLD_SECONDS))
    items.append(navigation_item(len(items) + 1, mav.MAV_CMD_NAV_LAND, lat, lon, 0))
    plan = qgc_plan(items, lat, lon, origin.altitude_msl, origin.autopilot, origin.vehicle_type)
    if site is not None:
        if site.get("fileType") != "Plan" or site.get("version") != 1:
            raise ValueError("Expected a saved QGroundControl site plan.")
        for key in ("vehicleType", "firmwareType"):
            if site["mission"][key] != plan["mission"][key]:
                raise ValueError(f"Site plan {key} differs from this aircraft.")
        for key in ("geoFence", "rallyPoints"):
            plan[key] = site[key]

    # Keep the review diagram and exported command sequence on the same coordinates.
    data = preview_data(origin, demo=simulation, route=(local, coords, distance))
    data["firmware"] = next(k for k, v in FIRMWARE.items() if v == origin.autopilot)
    for i, point in enumerate(data["points"]):
        point.update(phase="Coverage" if i < count else "Return", item=i+3)
    data["summary"] = (f"Takeoff to {local[0][2]:g} m · {count} coverage points · "
                       f"{len(local)-count} return points · Land at origin")
    data["notice"] = ("Simulator only. Never load onto hardware." if simulation else
                      capture_notice(origin))
    if site is None:
        data["notice"] += " No site plan supplied. This plan contains NO fences or rally points."
    return plan, data


def capture_notice(origin):
    # read_origin returns only after a fresh, disarmed stream. This is a snapshot.
    _, checks = check_preflight({"connected": True, "armed": False, "gps_fix": origin.fix_type,
                                "battery_percent": origin.battery_percent}, {})
    battery = checks["Battery level"]
    level = "unknown" if battery is None else f"{origin.battery_percent}%"
    notice = f"Battery at capture: {level}. "
    if battery is not True:
        notice += "NO GO until flight battery and reserve are verified (project threshold 80%). "
    return notice + "Verify current aircraft health, RC, home and failsafes in QGroundControl."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--port", help="USB serial device, otherwise auto-detect")
    source.add_argument("--sitl", choices=FIRMWARE, help="Generate a simulator-only plan")
    parser.add_argument("--sim-home", nargs=3, type=float, metavar=("LAT", "LON", "AMSL_M"))
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--site-plan", type=Path, help="Copy fences and rally points from a saved QGC plan")
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    if bool(args.sitl) != bool(args.sim_home):
        parser.error("--sitl and --sim-home must be used together")
    if args.timeout <= 0 or args.baud <= 0:
        parser.error("Timeout and baud must be positive.")
    site = json.loads(args.site_plan.read_text(encoding="utf-8")) if args.site_plan else None
    if args.sitl:
        lat, lon, alt = args.sim_home
        origin = Origin(lat, lon, 0, 0, None, None, FIRMWARE[args.sitl], mav.MAV_TYPE_QUADROTOR, alt)
    else:
        origin = read_origin(args.port or wait_for_port(args.timeout), args.baud, args.timeout)
    plan, data = build_mission(origin, simulation=bool(args.sitl), site=site)
    prefix = "SITL_ONLY" if args.sitl else "REVIEW"
    root = HERE / "previews"
    root.mkdir(mode=0o700, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("%Y%m%d-%H%M%S-"), dir=root))
    filename = f"{prefix}-{data['firmware']}-{folder.name}.plan"
    data["filename"] = filename
    path = folder / filename
    payload = json.dumps(plan, indent=2, allow_nan=False)
    review = write_preview(data, folder)
    path.write_text(payload, encoding="utf-8")
    print(data["summary"])
    print(f"{len(plan['mission']['items'])} commands | {data['distance']:g} m nominal travel")
    print(f"Review: {review}\nQGroundControl plan: {path}")
    print("Nothing uploaded or armed. Verify all commands, existing fences and rally points before upload.")
    print(data["notice"])
    if not args.no_open:
        webbrowser.open(review.as_uri())


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Cancelled.")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        sys.exit(f"Mission generation stopped. {exc}")

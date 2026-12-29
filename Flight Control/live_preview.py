"""Capture a GPS origin and display the coverage pattern locally, without uploading."""

import argparse
import json
import os
import sys
import tempfile
import webbrowser
from datetime import datetime
from pathlib import Path

from serial.tools import list_ports

from coverage_pattern import CELL_SIZE, GRID, validated_pattern
from gps_converter import convert_waypoints
from pixhawk_position import Origin, read_origin, wait_for_port

HERE = Path(__file__).resolve().parent


def preview_data(origin, demo=False, *, route=None):
    if route is None:
        local, report = validated_pattern()
        geographic = convert_waypoints(local, origin.latitude, origin.longitude)
        distance = report["total_distance"]
    else:
        local, geographic, distance = route
    row0, col0 = min((r, c) for r, row in enumerate(GRID)
                     for c, cell in enumerate(row) if cell == 0)
    blocked = [[(c - col0) * CELL_SIZE, (row0 - r) * CELL_SIZE]
               for r, row in enumerate(GRID) for c, cell in enumerate(row) if cell]
    return {
        "demo": demo,
        "captured": datetime.now().astimezone().isoformat(timespec="seconds"),
        "origin": vars(origin),
        "spacing": CELL_SIZE,
        "blocked": blocked,
        "distance": distance,
        "points": [dict(east=e, north=n, up=z, lat=lat, lon=lon)
                   for (e, n, z), (lat, lon, _) in zip(local, geographic)],
    }


def write_preview(data, directory):
    template = (HERE / "preview.html").read_text(encoding="utf-8")
    html = template.replace("/*PREVIEW_DATA*/null", json.dumps(data, allow_nan=False))
    directory.mkdir(mode=0o700, exist_ok=True)
    path = directory / ("demo.html" if data["demo"] else "latest.html")
    with tempfile.NamedTemporaryFile(dir=directory, mode="w", encoding="utf-8",
                                     delete=False) as tmp:
        tmp.write(html)
    os.replace(tmp.name, path)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--port", help="Serial device, otherwise wait for a recognized Pixhawk")
    mode.add_argument("--demo", action="store_true", help="Use a simulated origin without hardware")
    mode.add_argument("--list-ports", action="store_true", help="List serial devices and exit")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--timeout", type=int, default=120, help="Seconds per wait (default 120)")
    parser.add_argument("--no-open", action="store_true", help="Save without opening a browser")
    args = parser.parse_args()
    if args.timeout <= 0 or args.baud <= 0:
        parser.error("Baud and timeout must be positive.")
    if args.list_ports:
        for item in list_ports.comports():
            print(f"{item.device}  {item.description}")
        return 0

    if args.demo:
        print("DEMO — simulated origin, no serial connection.")
        origin = Origin(47.3977419, 8.545594, 0, 3, None, None)
    else:
        port = args.port or wait_for_port(args.timeout)
        origin = read_origin(port, args.baud, args.timeout)
        print("Origin captured. Serial connection closed.")

    data = preview_data(origin, demo=args.demo)
    path = write_preview(data, HERE / "previews")
    print(f"Origin ({origin.latitude:.7f}, {origin.longitude:.7f})")
    print(f"{len(data['points'])} waypoints | {data['distance']:.1f} m between waypoints")
    print(f"Local preview only, no mission sent.\n{path}")
    if not args.no_open and not webbrowser.open(path.as_uri()):
        print("Open the file above in your browser.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit("Preview cancelled.")
    except (OSError, ValueError) as error:
        sys.exit(f"Preview stopped. {error}")

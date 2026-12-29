"""Compare the original plan to a separate QGC download saved after upload."""

import argparse
import json
import math
import sys
from pathlib import Path

from pymavlink.dialects.v20 import common as mav

from demo_mission import build_mission
from pixhawk_position import Origin


def close(a, b, tolerance):
    if a is None or b is None:
        return a is b
    return all(type(v) in (int, float) and math.isfinite(v) for v in (a, b)) and abs(a-b) <= tolerance


def verify(expected, downloaded):
    # Rebuild the expected commands too, so two copies of an old/incomplete
    # export cannot validate one another. Do not use downloaded home to rebase.
    m = expected["mission"]
    lat, lon, alt = m["plannedHomePosition"]
    origin = Origin(lat, lon, 0, 0, None, None, m["firmwareType"], m["vehicleType"], alt)
    canonical, _ = build_mission(origin, simulation=True)
    commands = canonical["mission"]["items"]
    for name, plan in (("Original", expected), ("Download", downloaded)):
        if plan["fileType"] != "Plan" or plan["version"] != 1:
            raise ValueError(f"{name} is not a QGroundControl plan.")
        mission = plan["mission"]
        for key in ("vehicleType", "firmwareType"):
            if mission[key] != m[key]:
                raise ValueError(f"{name} has different {key}.")
        actual = mission["items"]
        if len(actual) != len(commands):
            raise ValueError(f"{name} contains {len(actual)} items, expected {len(commands)}.")
        for i, (want, got) in enumerate(zip(commands, actual), 1):
            for key in ("type", "command", "autoContinue"):
                if got[key] != want[key]:
                    raise ValueError(f"{name} item {i} has different {key}.")
            speed = want["command"] == mav.MAV_CMD_DO_CHANGE_SPEED
            frames = (mav.MAV_FRAME_MISSION,) if speed else (
                mav.MAV_FRAME_GLOBAL_RELATIVE_ALT, mav.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT)
            if got["frame"] not in frames or len(got["params"]) != 7:
                raise ValueError(f"{name} item {i} has invalid frame or parameters.")
            if not speed and (got.get("AltitudeMode", 1) != 1 or
                              not close(got.get("Altitude", got["params"][6]), want["Altitude"], .01)):
                raise ValueError(f"{name} item {i} has inconsistent relative altitude.")
            for k, (a, b) in enumerate(zip(want["params"], got["params"]), 1):
                # Allow E7 position quantization and centimetre altitude precision.
                tolerance = 2e-7 if k in (5, 6) else .01 if k == 7 else 1e-5
                if not close(a, b, tolerance):
                    raise ValueError(f"{name} item {i}, parameter {k} differs ({a} vs {b}).")
    for key in ("geoFence", "rallyPoints"):
        if expected[key] != downloaded[key]:
            raise ValueError(f"Different {key}. Review the site configuration.")
    return len(commands)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("download", type=Path)
    args = parser.parse_args()
    if args.original.samefile(args.download):
        raise ValueError("Select a separate download from the vehicle.")
    plans = [json.loads(p.read_text(encoding="utf-8")) for p in (args.original, args.download)]
    count = verify(*plans)
    print(f"{count} commands match. Check live aircraft identity, home and all preflight checks separately.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, IndexError, AttributeError) as exc:
        sys.exit(f"STOP. Could not confirm plan match. {exc}")

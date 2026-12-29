from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from geographiclib.geodesic import Geodesic
from pymavlink.dialects.v20 import common as mav

import demo_mission as demo
import mission_export
from pixhawk_position import Origin, OriginTracker
from test_live_preview import sample
from verify_mission import verify

ORIGIN = Origin(37.4219999, -122.0840575, 1, 3, 12, .6, 12, 2, 28.4, 90, .3)


class TestDemo(unittest.TestCase):
    def test_identity_change_and_battery_freshness(self):
        tracker = OriginTracker()
        tracker.receive(sample(0)[0], 0)
        changed = sample(1)[0]
        changed.autopilot = mav.MAV_AUTOPILOT_ARDUPILOTMEGA
        with self.assertRaisesRegex(ValueError, "changed"):
            tracker.receive(changed, 1)
        for time_sent, expected in ((1, None), (4, 22)):
            tracker = OriginTracker()
            sender = mav.MAVLink(None, srcSystem=1, srcComponent=1)
            status = sender.sys_status_encode(0, 0, 0, 0, 15500, 0, 22, 0, 0, 0, 0, 0, 0)
            status.pack(sender)
            for t in range(6):
                if t == time_sent:
                    tracker.receive(status, t)
                for msg in sample(t):
                    origin = tracker.receive(msg, t)
            self.assertEqual(origin.battery_percent, expected)
            self.assertIn("NO GO", demo.capture_notice(origin))

    def test_complete_flight(self):
        for firmware in (12, 3):
            plan, review = demo.build_mission(replace(ORIGIN, autopilot=firmware))
            mission = plan["mission"]
            items = mission["items"]
            self.assertEqual(mission["firmwareType"], firmware)
            self.assertEqual([p["command"] for p in items], [22, 178] + [16]*37 + [21])
            self.assertEqual([p["doJumpId"] for p in items], list(range(1, 41)))
            self.assertEqual(items[1]["params"][:3], [1, 1, -1])
            home = [ORIGIN.latitude, ORIGIN.longitude]
            self.assertEqual(mission["plannedHomePosition"], home+[28.4])
            self.assertEqual(items[0]["params"][4:], home+[2])
            self.assertEqual(items[-1]["params"][4:], home+[0])
            self.assertEqual(review["distance"], 80)
            self.assertEqual([p["up"] for p in review["points"]], [2]*11+[4]*11+[6]*15)
            self.assertEqual([p["phase"] for p in review["points"]], ["Coverage"]*33+["Return"]*4)
            for p, item in zip(review["points"], items[2:-1]):
                self.assertEqual(item["params"][4:], [p["lat"], p["lon"], p["up"]])
                self.assertNotEqual((p["east"], p["north"]), (2, -2))
                self.assertEqual(item["frame"], 3)
                self.assertEqual(item["params"][0], 1)
            self.assertAlmostEqual(items[-2]["params"][4], home[0])
            self.assertAlmostEqual(items[-2]["params"][5], home[1])
            self.assertEqual(verify(plan, json.loads(json.dumps(plan, allow_nan=False))), 40)

    def test_unsupported_or_unreliable_capture(self):
        for field, value in (("autopilot", None), ("autopilot", 0), ("vehicle_type", 1),
                             ("altitude_msl", None), ("fix_type", 2), ("accuracy_m", None),
                             ("accuracy_m", 1.4), ("gps_offset_m", 5), ("latitude", float("nan"))):
            with self.subTest(field=field), self.assertRaises(ValueError):
                demo.build_mission(replace(ORIGIN, **{field: value}))
        with patch.object(demo, "MAX_DISTANCE", 79), self.assertRaises(ValueError):
            demo.build_mission(ORIGIN)

    def test_preserve_site_settings_and_detect_changes(self):
        site, _ = demo.build_mission(ORIGIN)
        site["geoFence"]["circles"].append({"example": 1})
        site["rallyPoints"]["points"].append([37, -122, 50])
        plan, _ = demo.build_mission(ORIGIN, site=site)
        self.assertEqual(verify(plan, site), 40)
        with self.assertRaises(ValueError):
            demo.build_mission(replace(ORIGIN, autopilot=3), site=site)
        for edit in (lambda p: p["mission"]["items"].pop(),
                     lambda p: p["mission"]["items"][0].update(frame=0),
                     lambda p: p["mission"]["items"][-1].update(command=16),
                     lambda p: p["mission"]["items"][5]["params"].__setitem__(4, 37.5),
                     lambda p: p["mission"]["items"][5]["params"].__setitem__(6, float("nan")),
                     lambda p: p["geoFence"]["circles"].clear()):
            copy = deepcopy(plan)
            edit(copy)
            with self.assertRaises(ValueError):
                verify(plan, copy)

    def test_live_capture_to_plan(self):
        tracker = OriginTracker()
        for t in range(6):
            for msg in sample(t):
                origin = tracker.receive(msg, t)
        with tempfile.TemporaryDirectory() as tmp, patch.object(demo, "HERE", Path(tmp)), \
             patch.object(demo, "read_origin", return_value=origin), \
             patch("sys.argv", ["demo_mission.py", "--port", "mock", "--no-open"]):
            demo.main()
            path, = Path(tmp).rglob("REVIEW-*.plan")
            plan = json.loads(path.read_text())
            self.assertIn(path.name, (path.parent/"latest.html").read_text())
            self.assertEqual(plan["mission"]["plannedHomePosition"], [37.4219999, -122.0840575, 1])
            self.assertEqual(verify(plan, plan), 40)

    def test_int_coordinate_roundtrip(self):
        plan, _ = demo.build_mission(ORIGIN)
        copy = deepcopy(plan)
        sender = mav.MAVLink(None)
        receiver = mav.MAVLink(None)
        for i, item in enumerate(copy["mission"]["items"]):
            params = item["params"]
            if item["command"] == 178:
                continue
            x, y = [round(d * 1e7) for d in params[4:6]]
            msg = sender.mission_item_int_encode(1, 1, i, 6, item["command"], 0, 1,
                       *params[:3], float("nan"), x, y, params[6])
            decoded = receiver.parse_char(msg.pack(sender))
            distance = Geodesic.WGS84.Inverse(*params[4:6], decoded.x/1e7, decoded.y/1e7)["s12"]
            self.assertLess(distance, .01)
            params[4:7] = [decoded.x/1e7, decoded.y/1e7, decoded.z]
        self.assertEqual(verify(plan, copy), 40)

    def test_legacy_simulation_preserved(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(mission_export, "__file__", tmp+"/test.py"):
            mission_export.export_mission()
            filename = "SIMULATION_ONLY.plan"
            self.assertEqual((Path(tmp)/filename).read_bytes(), (demo.HERE/filename).read_bytes())

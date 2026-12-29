import json
import os
import select
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pymavlink.dialects.v20 import common as mav

import live_preview
from pixhawk_position import Origin, OriginTracker, detect_port, read_origin


def sample(t, *, system=1, fix=3, speed=0, lat=374219999, lon=-1220840575, armed=False):
    sender = mav.MAVLink(None, srcSystem=system, srcComponent=1)
    status = mav.MAV_MODE_FLAG_SAFETY_ARMED if armed else 0
    messages = [
        sender.heartbeat_encode(2, 12, status, 0, 3),
        sender.gps_raw_int_encode(t * 1000000, fix, lat, lon, 1000, 100, 100,
                                  speed, 0, 12, h_acc=900),
        sender.global_position_int_encode(t * 1000, lat, lon, 1000, 0, speed, 0, 0, 0),
    ]
    for msg in messages:
        msg.pack(sender)
    return messages


def feed(tracker, t, **kwargs):
    result = None
    for msg in sample(t, **kwargs):
        result = tracker.receive(msg, t)
    return result


class TestPreview(unittest.TestCase):
    def test_pick_port(self):
        def port(desc):
            return SimpleNamespace(device=desc, description=desc, product=None, manufacturer=None)
        self.assertIsNone(detect_port([port("Bluetooth")]))
        self.assertEqual(detect_port([port("Bluetooth"), port("Pixhawk")]), "Pixhawk")
        with self.assertRaises(ValueError):
            detect_port([port("PX4"), port("ArduPilot")])

    def test_capture_latest_filtered_position(self):
        tracker = OriginTracker()
        for t in range(5):
            self.assertIsNone(feed(tracker, t))
        hb, gps, pos = sample(5)
        pos.lat += 10
        tracker.receive(hb, 5)
        tracker.receive(gps, 5)
        result = tracker.receive(pos, 5)
        self.assertAlmostEqual(result.latitude, 37.4220009)
        self.assertAlmostEqual(result.longitude, -122.0840575)
        self.assertAlmostEqual(result.gps_offset_m, .111, places=3)
        self.assertEqual((result.autopilot, result.vehicle_type, result.altitude_msl), (12, 2, 1))

    def test_reset_on_invalid_data_or_motion(self):
        for change in [dict(fix=2), dict(speed=60), dict(lat=374221000),
                       dict(lat=0, lon=0), dict(lon=1900000000)]:
            with self.subTest(change=change):
                tracker = OriginTracker()
                for t in range(5):
                    feed(tracker, t)
                self.assertIsNone(feed(tracker, 5, **change))
                for t in range(6, 11):
                    self.assertIsNone(feed(tracker, t))
                self.assertIsNotNone(feed(tracker, 11))

    def test_stale_streams_and_duplicates(self):
        for missing in range(3):
            tracker = OriginTracker()
            feed(tracker, 0)
            for t in range(1, 10):
                for i, msg in enumerate(sample(t)):
                    if i != missing:
                        self.assertIsNone(tracker.receive(msg, t))
        tracker = OriginTracker()
        for t in range(10):
            for msg in sample(0):
                self.assertIsNone(tracker.receive(msg, t))

    def test_reject_armed_or_mixed_links(self):
        tracker = OriginTracker()
        feed(tracker, 0)
        with self.assertRaisesRegex(ValueError, "armed"):
            feed(tracker, 1, armed=True)
        with self.assertRaisesRegex(ValueError, "Multiple"):
            feed(tracker, 2, system=2)

    def test_route_and_rendering(self):
        origin = Origin(37.4219999, -122.0840575, 1, 3, 12, .9)
        data = live_preview.preview_data(origin)
        points = data["points"]
        self.assertEqual(len(points), 33)
        self.assertEqual(data["blocked"], [[2, -2]])
        self.assertEqual(data["distance"], 64)
        self.assertAlmostEqual(points[0]["lat"], origin.latitude)
        self.assertAlmostEqual(points[0]["lon"], origin.longitude)
        self.assertGreater(points[1]["lon"], origin.longitude)
        self.assertLess(points[-1]["lat"], origin.latitude)
        with tempfile.TemporaryDirectory() as tmp:
            path = live_preview.write_preview(data, Path(tmp))
            self.assertEqual(path.name, "latest.html")
            self.assertIn(json.dumps(data), path.read_text())
            self.assertNotIn("47.3977419", path.read_text())
            self.assertFalse(list(Path(tmp).glob("*.plan")))

    def test_no_preview_on_failure(self):
        with patch("sys.argv", ["live_preview.py", "--port", "test"]), \
             patch("live_preview.read_origin", side_effect=TimeoutError), \
             patch("live_preview.write_preview") as save:
            with self.assertRaises(TimeoutError):
                live_preview.main()
            save.assert_not_called()

    @unittest.skipUnless(hasattr(os, "openpty"), "Requires a POSIX pseudo-terminal")
    def test_serial_receive_only(self):
        master, slave = os.openpty()
        stop = threading.Event()

        def transmit():
            for tick in range(1, 60):
                if stop.wait(.15):
                    break
                # Include noise to exercise the parser's serial resynchronization.
                os.write(master, b'noise' + b''.join(m.get_msgbuf() for m in sample(tick)))

        thread = threading.Thread(target=transmit)
        thread.start()
        try:
            origin = read_origin(os.ttyname(slave), 115200, 8)
            self.assertEqual(origin, Origin(37.4219999, -122.0840575, 1, 3, 12, .9,
                                            12, 2, 1, None, 0))
            self.assertFalse(select.select([master], [], [], 0)[0], "Unexpected serial output")
        finally:
            stop.set()
            thread.join()
            os.close(master)
            os.close(slave)


if __name__ == "__main__":
    unittest.main()

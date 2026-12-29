"""Read a single stationary Pixhawk position from an existing MAVLink stream."""

import math
import time
from dataclasses import dataclass

import serial
from geographiclib.geodesic import Geodesic
from pymavlink.dialects.v20 import common as mav
from serial.tools import list_ports

FRESH_SECONDS = 2.0
STABLE_SECONDS = 5.0
MAX_DRIFT_M = 1.5
MAX_SPEED_MPS = 0.5


@dataclass(frozen=True)
class Origin:
    latitude: float
    longitude: float
    system_id: int
    fix_type: int
    satellites: int | None
    accuracy_m: float | None
    autopilot: int | None = None
    vehicle_type: int | None = None
    altitude_msl: float | None = None
    battery_percent: int | None = None
    gps_offset_m: float | None = None


def detect_port(ports):
    """Only open recognizable controllers automatically. Never probe every device."""
    matches = []
    for port in ports:
        name = f"{port.description} {port.product} {port.manufacturer}".lower()
        if "bootloader" in name or "-bl" in name:
            continue
        if any(tag in name for tag in ("pixhawk", "px4", "ardupilot", "cubeorange",
                                       "cubeblack", "fmuv", "fmu-v")):
            matches.append(port.device)
    if len(matches) > 1:
        raise ValueError("Multiple controllers found. Select one with --port " +
                         " or --port ".join(matches))
    return matches[0] if matches else None


def wait_for_port(timeout):
    print("Waiting for a Pixhawk USB connection. Press Ctrl+C to cancel.")
    deadline = time.monotonic() + timeout
    shown = set()
    while time.monotonic() < deadline:
        devices = list_ports.comports()
        port = detect_port(devices)
        if port:
            return port
        for item in devices:
            if item.vid is not None and item.device not in shown:
                print(f"Unrecognized USB device {item.description}. If this is your "
                      f"controller, run live_preview.py --port {item.device}")
                shown.add(item.device)
        time.sleep(1)
    raise TimeoutError("No recognized Pixhawk. Use --list-ports and select --port DEVICE.")


class OriginTracker:
    """All timestamps for freshness and stability are local monotonic seconds."""

    def __init__(self):
        self.system = None
        self.vehicle = None
        self.battery_at = -math.inf
        self.battery = None
        self.heartbeat_at = self.gps_at = self.position_at = -math.inf
        self.last_gps_usec = self.last_position_ms = None
        self.anchor = None
        self.gps = None
        self.status = "Waiting for the autopilot heartbeat"

    def reset_window(self, reason):
        self.anchor = None
        self.status = reason

    def check_age(self, now):
        if now - self.heartbeat_at > FRESH_SECONDS:
            self.gps = None
            self.reset_window("Waiting for a fresh autopilot heartbeat")
        elif now - self.gps_at > FRESH_SECONDS:
            self.gps = None
            self.reset_window("Waiting for fresh GPS_RAW_INT")
        elif self.gps and now - self.position_at > FRESH_SECONDS:
            self.reset_window("Waiting for fresh GLOBAL_POSITION_INT")

    def receive(self, msg, now):
        self.check_age(now)
        if msg.get_srcComponent() != mav.MAV_COMP_ID_AUTOPILOT1:
            return
        system = msg.get_srcSystem()
        kind = msg.get_type()
        if kind == "HEARTBEAT" and msg.autopilot != mav.MAV_AUTOPILOT_INVALID:
            if self.system is not None and system != self.system:
                raise ValueError("Multiple autopilots on this link. Connect just one.")
            if msg.base_mode & mav.MAV_MODE_FLAG_SAFETY_ARMED:
                raise ValueError("Aircraft is armed. Capture cancelled.")
            identity = (msg.autopilot, msg.type)
            if self.vehicle and identity != self.vehicle:
                raise ValueError("Autopilot or airframe changed during capture.")
            self.vehicle = identity
            self.system = system
            self.heartbeat_at = now
            return
        if system != self.system or now - self.heartbeat_at > FRESH_SECONDS:
            return

        if kind == "SYS_STATUS":
            self.battery_at = now
            self.battery = msg.battery_remaining if 0 <= msg.battery_remaining <= 100 else None
            return

        if kind == "GPS_RAW_INT":
            if msg.fix_type not in (3, 4, 5, 6):
                self.gps = None
                self.gps_at = now
                self.reset_window(f"Waiting for a 3D GPS fix (type {msg.fix_type})")
            elif msg.time_usec != self.last_gps_usec:
                self.gps = msg
                self.gps_at = now
                self.last_gps_usec = msg.time_usec
            return

        if kind != "GLOBAL_POSITION_INT" or self.gps is None:
            return
        if msg.time_boot_ms == self.last_position_ms:
            return
        if self.last_position_ms is not None and msg.time_boot_ms < self.last_position_ms:
            self.reset_window("Position clock restarted")
        self.last_position_ms = msg.time_boot_ms
        self.position_at = now
        lat, lon = msg.lat / 1e7, msg.lon / 1e7
        if not (-90 < lat < 90 and -180 <= lon <= 180) or (lat, lon) == (0, 0):
            self.reset_window("Waiting for valid position coordinates")
            return
        if math.hypot(msg.vx, msg.vy) / 100 > MAX_SPEED_MPS:
            self.reset_window("Movement detected. Keep the aircraft stationary")
            return

        if self.anchor is None:
            self.anchor = (now, lat, lon)
        start, first_lat, first_lon = self.anchor
        drift = Geodesic.WGS84.Inverse(first_lat, first_lon, lat, lon)["s12"]
        if drift > MAX_DRIFT_M:
            self.reset_window(f"Position drifted {drift:.1f} m. Waiting for stability")
            return

        elapsed = now - start
        self.status = (f"System {system} | GPS fix {self.gps.fix_type} | "
                       f"Stationary {int(elapsed)}/{STABLE_SECONDS:.0f} s")
        if elapsed >= STABLE_SECONDS:
            gps = self.gps
            offset = Geodesic.WGS84.Inverse(lat, lon, gps.lat / 1e7, gps.lon / 1e7)["s12"]
            return Origin(lat, lon, system, gps.fix_type,
                          None if gps.satellites_visible == 255 else gps.satellites_visible,
                          gps.h_acc / 1000 if gps.h_acc else None,
                          *self.vehicle, msg.alt / 1000,
                          self.battery if now - self.battery_at <= FRESH_SECONDS else None,
                          offset if math.isfinite(offset) else None)


def read_origin(port, baud, timeout):
    # A receive-only parser has no output stream, command sender, or mission API.
    parser = mav.MAVLink(None)
    parser.robust_parsing = True
    tracker = OriginTracker()
    print(f"Listening on {port}. Keep the aircraft disarmed and stationary.")
    with serial.Serial(port, baud, timeout=0.2) as link:
        link.reset_input_buffer()
        deadline = time.monotonic() + timeout
        previous = None
        while time.monotonic() < deadline:
            data = link.read(min(link.in_waiting or 1, 4096))
            now = time.monotonic()
            tracker.check_age(now)
            origin = None
            for msg in parser.parse_buffer(data) or []:
                result = tracker.receive(msg, now)
                if result:
                    origin = result
                if tracker.anchor is None:
                    origin = None
            if origin:
                return origin
            if tracker.status != previous:
                print(tracker.status, flush=True)
                previous = tracker.status
    raise TimeoutError(f"No origin captured. {tracker.status}. Check the GPS and MAVLink stream.")

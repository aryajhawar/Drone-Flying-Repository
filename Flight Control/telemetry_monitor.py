import argparse
import math
from pymavlink import mavutil


def process_message(message_type, data):

    # Check the drone's arming status
    if message_type == "HEARTBEAT":

        armed = bool(
            data["base_mode"]
            & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED
        )

        print(f"Armed: {armed}")

    # Read the drone's estimated position
    elif message_type == "GLOBAL_POSITION_INT":

        latitude = data["lat"] / 1e7
        longitude = data["lon"] / 1e7
        altitude = data["relative_alt"] / 1000

        ground_speed = math.hypot(
            data["vx"],
            data["vy"]
        ) / 100

        print(f"Latitude: {latitude:.7f}")
        print(f"Longitude: {longitude:.7f}")
        print(f"Relative altitude: {altitude:.2f} m")
        print(f"Ground speed: {ground_speed:.2f} m/s")

    # Monitor battery status
    elif message_type == "SYS_STATUS":

        voltage = data["voltage_battery"]
        remaining = data["battery_remaining"]

        if voltage == 65535:
            print("Battery voltage: Unknown")
        else:
            print(f"Battery voltage: {voltage / 1000:.2f} V")

        if remaining == -1:
            print("Battery remaining: Unknown")
        else:
            print(f"Battery remaining: {remaining}%")

    # Monitor GPS quality
    elif message_type == "GPS_RAW_INT":

        fix_type = data["fix_type"]
        satellites = data["satellites_visible"]

        print(f"GPS fix type: {fix_type}")

        if satellites == 255:
            print("Satellites visible: Unknown")
        else:
            print(f"Satellites visible: {satellites}")

    # Monitor mission progress
    elif message_type == "MISSION_CURRENT":

        print(f"Current mission sequence: {data['seq']}")


def run_demo():

    print("=== SIMULATED TELEMETRY ===\n")

    messages = [
        ("HEARTBEAT", {
            "base_mode": 0
        }),

        ("GLOBAL_POSITION_INT", {
            "lat": 473977419,
            "lon": 85455940,
            "relative_alt": 4000,
            "vx": 120,
            "vy": 0
        }),

        ("SYS_STATUS", {
            "voltage_battery": 15600,
            "battery_remaining": 85
        }),

        ("GPS_RAW_INT", {
            "fix_type": 3,
            "satellites_visible": 12
        }),

        ("MISSION_CURRENT", {
            "seq": 14
        })
    ]

    for message_type, data in messages:
        process_message(message_type, data)
        print()


def run_simulator_monitor():

    connection = mavutil.mavlink_connection(
        "udpin:127.0.0.1:14551"
    )

    try:

        print("Waiting for simulator heartbeat...")

        heartbeat = connection.wait_heartbeat(timeout=10)

        if heartbeat is None:
            print("No simulator heartbeat received.")
            return

        print("Simulator detected.")

        while True:

            message = connection.recv_match(
                type=[
                    "HEARTBEAT",
                    "GLOBAL_POSITION_INT",
                    "SYS_STATUS",
                    "GPS_RAW_INT",
                    "MISSION_CURRENT"
                ],
                blocking=True,
                timeout=5
            )

            if message is None:
                print("No recent telemetry received.")
                continue

            message_type = message.get_type()
            data = message.to_dict()

            process_message(message_type, data)
            print("-" * 30)

    except KeyboardInterrupt:

        print("\nTelemetry monitor stopped.")

    finally:

        connection.close()


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--simulator",
        action="store_true"
    )

    args = parser.parse_args()

    if args.simulator:
        run_simulator_monitor()
    else:
        run_demo()
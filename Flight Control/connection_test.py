
import argparse
from pymavlink import mavutil
from serial.tools import list_ports


def show_ports():
    ports = list(list_ports.comports())

    print("Available serial ports:")

    for port in ports:
        print(f"{port.device}: {port.description}")

    if not ports:
        print("No serial ports found.")


def connect_drone(port, baud=115200):

    print(f"Connecting to {port}...")

    connection = None

    try:
        connection = mavutil.mavlink_connection(
            port,
            baud=baud
        )

        print("Waiting for MAVLink heartbeat...")

        heartbeat = connection.wait_heartbeat(timeout=15)

        if heartbeat is None:
            print("No heartbeat received.")
            return

        print("Drone connected successfully!")
        print(f"System ID: {heartbeat.get_srcSystem()}")
        print(f"Component ID: {heartbeat.get_srcComponent()}")

        print(f"Autopilot type: {heartbeat.autopilot}")

        armed = bool(
            heartbeat.base_mode
            & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED
        )

        print(f"Armed: {armed}")

    except Exception as error:
        print(f"Connection failed: {error}")

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--port")
    parser.add_argument("--baud", type=int, default=115200)

    args = parser.parse_args()

    if args.port:
        connect_drone(args.port, args.baud)
    else:
        show_ports()

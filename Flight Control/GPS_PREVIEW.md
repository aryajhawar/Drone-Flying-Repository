# Preview a route from the Pixhawk's GPS position

This is the read-only 33-point preview. For the separate QGroundControl mission generator, rehearsal and verification workflow, see [Autonomous demo](AUTONOMOUS_DEMO.md).

## On this Mac

1. Remove propellers for the ground test. Connect the GPS according to the controller and receiver manuals with power off. Close QGroundControl and any other serial monitors.
2. Place the disarmed aircraft outdoors with a clear sky view. Connect the Pixhawk to the Mac using a USB data cable. Keep the aircraft stationary.
3. Double-click **Preview Flight.command** in Finder. You can also start it before connecting the USB cable. It waits up to 120 seconds for a recognized controller, then up to 120 seconds for position data. Press Control-C to cancel.
4. Look for **Origin captured** in Terminal. The preview opens in your browser. Compare the origin coordinates with the expected location. Use the altitude buttons and waypoint slider to inspect each point. Run the launcher again to capture a different position.

The preview is a single snapshot. The program closes the serial port before rendering. It sends no MAVLink messages, changes no home settings, and never arms or uploads a mission. It does not install a background USB service.

The last successful capture is stored locally in `previews/latest.html`, including precise coordinates. The file is ignored by Git. A failed run leaves the previous snapshot untouched. Check the timestamp before using it and delete the file if you no longer want it stored.

## Terminal options

Run these commands from the Flight Control directory. The second command shows an example device name. Substitute the actual Pixhawk device from the list.

```sh
.venv/bin/python live_preview.py --list-ports
.venv/bin/python live_preview.py --port /dev/cu.usbmodem123401
```

- Use `--baud 57600` for a serial link configured at that rate. The default is 115200.
- Use `--timeout 300` for longer waits, or `--no-open` to save without opening the browser.
- Run `.venv/bin/python live_preview.py --demo` for a simulated example saved separately to `previews/demo.html`. There is no automatic fallback to demo coordinates.
- If the board connects but capture times out, inspect the link in QGroundControl after the preview exits. The board must already stream HEARTBEAT, GPS_RAW_INT and GLOBAL_POSITION_INT from the autopilot component on the same system. The reader does not request stream changes. Close QGroundControl before retrying.

## How the origin is chosen

The program waits for a disarmed autopilot heartbeat and a GPS fix type of 3, 4, 5 or 6. Each of the three streams must stay fresh within two seconds. For five seconds, the reported horizontal speed must stay at or below 0.5 m/s and estimated position must stay within 1.5 m of the first sample. An interruption restarts the window. The last qualifying filtered GLOBAL_POSITION_INT latitude and longitude become the horizontal origin. These thresholds are preview defaults, not a guarantee of absolute accuracy.

The diagram is north-up. The first point is above the origin, at the northwest corner of the example grid. The route extends 4 m east and 4 m south regardless of aircraft heading. The center block is a manually defined example. GPS does not map obstacles. Heights are model offsets only. The preview does not establish autopilot home or account for terrain, positioning error, turns, takeoff, return or landing.

Edit `coverage_pattern.py` to change the geometry shared by the preview and simulation exporter. The standalone plotting examples use their own grids. Keep `SIMULATION_ONLY.plan` for offline review.

## Fresh environment and tests

Python 3.10 or newer is required. From this directory on a fresh checkout, run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-preview.txt
.venv/bin/python -m unittest -v test_live_preview
```

The tests use synthetic telemetry, including a virtual serial port on macOS and Linux.

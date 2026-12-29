# AVX drone coverage planner

This project turns a Pixhawk GPS reading into a multi-altitude coverage route for a **PX4 or ArduPilot quadcopter**. Python reads the position over USB and writes a local plan. You review and transfer it in QGroundControl (QGC). After the pilot starts the mission, the flight controller follows the stored waypoints onboard.

[Printable lab checklist](output/pdf/avx-pixhawk-physical-demo.pdf) · [GPS preview guide](Flight%20Control/GPS_PREVIEW.md) · [Simulation and supervised flight guide](Flight%20Control/AUTONOMOUS_DEMO.md)

> [!WARNING]
> Keep the aircraft disarmed with propellers removed throughout the USB workflow. Stop all simulators first. **Never upload `SIMULATION_ONLY.plan` or `SITL_ONLY-*.plan` to hardware.** Python cannot arm or start the aircraft. A successful export or file comparison does not establish flight readiness.

## What to run at the lab

[Setup](#1-prepare-the-mac) · [Connect](#2-connect-and-back-up-in-qgroundcontrol) · [Generate](#3-capture-the-origin-and-generate-the-mission) · [Upload and verify](#4-review-upload-and-verify) · [Code overview](#how-the-code-fits-together)

| Goal | Run from `Flight Control` | Result |
| --- | --- | --- |
| Check GPS and see the grid | `.venv/bin/python live_preview.py` or **Preview Flight.command** | A 33-point diagram in `previews/latest.html` |
| Prepare a mission from a fresh GPS capture | `.venv/bin/python demo_mission.py --site-plan "path/to/site-backup.plan"` | A new `REVIEW-*.plan` and matching HTML review in a timestamped folder |
| Send the mission to the Pixhawk | QGC **Plan View → Open**, then **Upload** | The connected aircraft receives the plan |
| Check what the aircraft stored | Download again in QGC, then run `verify_mission.py` with both file paths | A comparison of commands, fences and rally points |

If this is your first checkout, start with setup below. The preview is optional. The mission generator captures its own position and runs the planning modules automatically. **Only one program should use the USB serial port at a time.**

### 1. Prepare the Mac

Use Python 3.10 or newer and QGroundControl 5.1. Open Terminal in the repository root. Run this once per Terminal session, then stay in this directory for the remaining commands.

```sh
cd "Flight Control"
```

On a fresh checkout, create the environment once. The launchers also use this local `.venv`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-preview.txt
```

To check the installation without hardware, run the tests and open a simulated preview.

```sh
.venv/bin/python -m unittest discover -v
.venv/bin/python live_preview.py --demo
```

### 2. Connect and back up in QGroundControl

- [ ] With power disconnected, connect the GPS using the board and receiver manuals. Use a USB **data** cable between the Pixhawk and Mac.
- [ ] Open QGC. Confirm a single disarmed aircraft, its system ID, firmware and frame. Record them on the [lab sheet](output/pdf/avx-pixhawk-physical-demo.pdf).
- [ ] At the intended outdoor launch point, check for a stable 3D GPS fix or better. Confirm the map position and heading agree with the physical aircraft.
- [ ] In **Plan View → ☰ → Download**, retrieve the current plan. Use **☰ → Save As** to save `site-backup.plan` in a new folder for this session. Check existing geofences and rally points. Avoid **Clear** while connected because it can also clear the vehicle.
- [ ] Quit QGC completely with **Command-Q**. Leave the USB cable connected and the aircraft stationary.

See the QGC guides to [connecting a vehicle](https://docs.qgroundcontrol.com/Stable_V5.1/en/qgc-user-guide/getting_started/quick_start.html) and [Plan View](https://docs.qgroundcontrol.com/Stable_V5.1/en/qgc-user-guide/plan_view/plan_view.html).

### 3. Capture the origin and generate the mission

Use the backup from this aircraft and site. Replace the example path with the actual file path. On macOS, you can type the command through `--site-plan`, add a space and drag the file from Finder into Terminal.

```sh
.venv/bin/python demo_mission.py --site-plan "/path/to/site-backup.plan"
```

This copies the backup's fence and rally sections into the new plan and generates a new route. **Only if the site has no existing or required fences or rally points**, you can instead double-click **Prepare Demo Mission.command** or run `.venv/bin/python demo_mission.py`. That version writes empty fence and rally sections.

- [ ] Wait for Terminal to print the **QGroundControl plan** path. Python closes the serial port after capture. The browser displays the review diagram.
- [ ] Check the timestamp, origin, firmware, flight area and landing point. Use the new `previews/<run>/REVIEW-*.plan` file for QGC. The adjacent `latest.html` is only for viewing.
- [ ] If capture fails or the launch point changes, stop and capture again. Earlier files may still exist. Keep plans and backups private because they contain precise coordinates. Git ignores `Flight Control/previews/`.

### 4. Review, upload and verify

- [ ] Reopen QGC and confirm the same aircraft ID. Select **Plan View → Open**. Press **Shift-Command-G** in the file picker and paste the full `REVIEW-*.plan` path printed by Terminal.
- [ ] Compare the route with the [expected mission](#expected-mission). Check the relative heights, site boundaries, landing clearance, geofences and rally points. An upload can replace the existing plan data.
- [ ] After review and lab approval, select **Upload** and wait for success. This changes the stored mission. Starting flight is a separate pilot action.
- [ ] Choose **☰ → Download** again to retrieve the mission **from the aircraft**. Save it as a separate `readback.plan`. Saving a second copy of the local original would miss transfer errors.
- [ ] In the same Terminal, pass the generated original first and the downloaded file second. Replace both paths. QGC can remain open because the verifier only reads files.

```sh
.venv/bin/python verify_mission.py "/path/to/REVIEW-original.plan" "/path/to/readback.plan"
```

For the default grid, expect **40 commands match.** Investigate any mismatch before flight. QGC or the firmware may rewrite fields. The comparison cannot confirm which aircraft produced a file, its actual home position, the active mission item or its current health.

### 5. Hand over to the pilot

Follow the [supervised flight checklist](Flight%20Control/AUTONOMOUS_DEMO.md). Complete a matching firmware simulation and pilot-controlled hover before the autonomous demo. Power down and disconnect USB before fitting propellers per lab procedure. Recheck the aircraft, mission start item, home, battery, failsafes and preflight report after power changes.

Use flight telemetry for QGC monitoring and a tested RC transmitter and receiver for pilot takeover. The pilot must know the configured mode switch and link-loss responses. Start and takeover behavior differ between [PX4 Mission](https://docs.px4.io/main/en/flight_modes_mc/mission) and [ArduCopter Auto](https://ardupilot.org/copter/docs/auto-mode.html). No Python process needs to run during flight.

## Expected mission

The default grid starts at the **northwest corner** and extends 4 m east and 4 m south regardless of aircraft heading. The planner uses 2 m spacing. Each layer visits eight free cells, revisiting some to get around a simulated center block.

| QGC items | Requested behavior |
| --- | --- |
| 1–2 | Take off to 2 m above aircraft home, then request 1 m/s ground speed |
| 3–13 | Cover the 2 m layer |
| 14–24 | Reverse the route at 4 m |
| 25–35 | Cover the 6 m layer |
| 36–39 | Return along the outer edge to the captured origin at 6 m |
| 40 | Land at the captured latitude and longitude |

The 33 coverage points span 64 m of travel. Adding takeoff, four return points and descent gives **80 m nominal travel**. The 37 navigation waypoints each request a one-second hold. The aircraft establishes its own home. The diagram does not account for terrain, GPS error or corner rounding.

Keep the entire footprint, including the center and a generous surrounding buffer, clear of people and obstacles. The blocked cell is a planning example. There is no obstacle sensor integration.

## How the code fits together

```mermaid
flowchart TD
    gps["GPS via Pixhawk and USB"] --> origin["Capture one fixed origin"]
    grid["Grid, spacing and heights"] --> local["Generate and validate local waypoints"]
    origin --> convert["Convert offsets to WGS84 coordinates"]
    local --> convert
    convert --> preview["HTML preview"]
    convert --> plan["QGC plan with takeoff, coverage, return and landing"]
    plan --> qgc["Operator reviews and uploads in QGroundControl"]
    qgc --> controller["Pixhawk stores mission"]
    controller --> download["Operator downloads plan in QGroundControl"]
    download --> compare["Compare both files with verify_mission.py"]
    plan --> compare
```

| Stage | Implementation |
| --- | --- |
| Capture | [pixhawk_position.py](Flight%20Control/pixhawk_position.py) reads the autopilot heartbeat, GPS quality, filtered global position and optional battery data. It sends no MAVLink commands. |
| Plan | [coverage_pattern.py](Flight%20Control/coverage_pattern.py) holds the grid, spacing and heights. [coverage_planner.py](Flight%20Control/coverage_planner.py) scans alternating rows, connects targets with breadth-first search and reverses every second layer. |
| Convert and check | [path_validator.py](Flight%20Control/path_validator.py) checks cells and moves. [waypoint_generator.py](Flight%20Control/waypoint_generator.py) expresses offsets in meters east, north and up from the first cell. [mission_validator.py](Flight%20Control/mission_validator.py) checks coverage, transitions, heights and distance. |
| Georeference | [gps_converter.py](Flight%20Control/gps_converter.py) converts each horizontal offset to a WGS84 latitude and longitude using GeographicLib. Altitude stays relative to home in the mission. |
| Preview and export | [live_preview.py](Flight%20Control/live_preview.py) fills [preview.html](Flight%20Control/preview.html). [demo_mission.py](Flight%20Control/demo_mission.py) adds a return route, checks total distance and builds QGC commands with [mission_export.py](Flight%20Control/mission_export.py). Running the exporter directly writes the legacy simulation file. |
| Cross-check | [verify_mission.py](Flight%20Control/verify_mission.py) rebuilds the expected commands using the original planned home and current code. It checks both files and compares fence and rally data. Keep the configuration unchanged between generation and verification. |

### Diagnostics and experiments

- **No connection** — Quit QGC and other serial monitors. Run `.venv/bin/python live_preview.py --list-ports` and add `--port` followed by the actual device to the generation command. [connection_test.py](Flight%20Control/connection_test.py) can separately check a heartbeat with `--port`.
- **No capture** — In QGC's MAVLink Inspector, check for fresh `HEARTBEAT`, `GPS_RAW_INT` and `GLOBAL_POSITION_INT` messages. Quit QGC before retrying. The [capture rules](Flight%20Control/GPS_PREVIEW.md) require five stable seconds. The default mission also requires reported horizontal accuracy better than 1 m and raw/filtered position disagreement under 1 m. These tests cannot guarantee clearance.
- **Battery unknown or low** — [preflight_check.py](Flight%20Control/preflight_check.py) supplies the 80% battery check. The generator can still save a plan with a **NO GO** warning. Verify the flight battery and reserve separately. Running the checker directly uses synthetic inputs.
- **Offline tools** — [telemetry_monitor.py](Flight%20Control/telemetry_monitor.py) uses sample data or simulator UDP. [visualize_coverage.py](Flight%20Control/visualize_coverage.py) plots a separate example grid. The [Greedy Algorithm](Greedy%20Algorithm/) folder contains two point-to-point search experiments and their simulations. The live planner uses the coverage algorithm above. Optional plots require `matplotlib` and `numpy`.
- **Tests** — [test_live_preview.py](Flight%20Control/test_live_preview.py) exercises the serial reader and preview with synthetic telemetry. [test_demo_mission.py](Flight%20Control/test_demo_mission.py) checks export, routing and comparison. These tests do not fly a simulator or verify physical hardware.

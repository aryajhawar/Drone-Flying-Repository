# AVX outdoor quadcopter demo

Use this workflow for a supervised mission in an approved, open outdoor area. The bench preview, simulation rehearsal and aircraft mission use separate files. Generating a plan never arms the aircraft or transfers it to the controller. A qualified pilot makes the launch decision.

## What flies

The Pixhawk executes the mission onboard after a pilot uploads and starts it with the correct firmware procedure. The Mac does not stream the route. Plan for a working in-flight telemetry link to QGroundControl and a separate, tested RC control link. Never take off tethered to USB.

| QGC item | Expected action for the current grid |
| --- | --- |
| 1 | Take off to 2 m above aircraft home at the launch location |
| 2 | Request 1 m/s ground speed for the route |
| 3–13 | Cover the first layer at 2 m |
| 14–24 | Reverse the path at 4 m |
| 25–35 | Cover the third layer at 6 m |
| 36–39 | Go north on the east edge, then west to the launch coordinates, still at 6 m |
| 40 | Land at the original latitude and longitude |

Each of the 37 navigation waypoints requests a one-second hold. The nominal 80 m includes climb, return and descent. The speed request does not set takeoff or landing rates. The actual path depends on aircraft tuning, position error, acceptance radii and firmware. Inspect all heights, speeds and turns in the matching simulator. A point being marked reached does not prove the aircraft passed through its exact coordinates.

The starting point is the northwest corner. The example spans 4 m east and 4 m south. Keep the **whole area**, including the example center cell and an ample buffer on all sides, free of people and obstacles. The example grid cannot detect obstructions. Do not use it to fly around a physical object. Verify a clear landing area even with GPS drift. The return waypoints are independent of the autopilot's emergency Return behavior.

## 1. Identify the aircraft and rehearse before field use

- [ ] With propellers removed, identify the actual firmware, version, quadcopter frame and system ID in QGroundControl. Use the matching [PX4 simulator](https://docs.px4.io/main/en/simulation/) or [ArduPilot Copter simulator](https://ardupilot.org/dev/docs/sitl-simulator-software-in-the-loop.html). Disconnect hardware and radios before simulation.
- [ ] Start the simulator separately. In Terminal, use the simulator's actual launch latitude, longitude and elevation above mean sea level. The following is a PX4 example only. For ArduPilot use `--sitl arducopter` with its own simulator coordinates.

```sh
cd "/Users/arya/Documents/AVX-Drone-Flying/Flight Control"
.venv/bin/python demo_mission.py --sitl px4 --sim-home 47.3977419 8.545594 488
```

- [ ] In QGroundControl Plan View, load the printed `SITL_ONLY-*.plan` into the simulator alone. Confirm the aircraft, position, speeds, altitude references, takeoff, route and landing match the table. Use the upload and readback procedure below.
- [ ] Run the simulated mission from the ground through landing and disarm. Check the actual track and logs for early transitions, altitude errors, skipped points and landing dispersion. Rehearse interruption, takeover and loss of GPS, RC and telemetry in simulation. Resolve unexpected behavior before using hardware.

## 2. Prepare a fresh field plan

- [ ] Complete the lab's aircraft inspection and configuration checklist. Verify sensor calibration, motor direction and order with props off, battery, radio range, takeovers and failsafes. Demonstrate normal pilot-controlled flight first. Do not disable arming checks.
- [ ] With the aircraft disarmed, use QGroundControl to download and save the existing plan, fences and rally points as a backup. Check the actual firmware and site. Quit QGroundControl before opening the same serial device in Python.
- [ ] At the exact intended launch point under open sky, keep the aircraft disarmed, stationary and with props off. Use the GPS manufacturer's recommended wiring and connect the Pixhawk by USB.
- [ ] If there are **no existing or required plan fences or rally points**, double-click **Prepare Demo Mission.command**. Otherwise supply the current QGC backup from this site so those sections are carried forward. Replace the example filename with your backup.

```sh
.venv/bin/python demo_mission.py --site-plan "/path/to/site-backup.plan"
```

If detection fails, run `.venv/bin/python live_preview.py --list-ports` and append `--port /dev/cu.YOUR_DEVICE` to the generation command. The script waits for the same fresh, disarmed five-second capture as the preview. It checks the heartbeat for PX4 or ArduPilot and quadcopter type. It uses the current filtered latitude, longitude and MSL altitude for planned home. The autopilot establishes its own actual home. The generator never changes it.

For this 2 m grid the generator requires a reported horizontal accuracy better than 1 m and less than 1 m between raw GPS and the filtered estimate. These are project screening limits, not guaranteed margins. Some receivers or MAVLink 1 streams cannot provide them. If capture fails, use the read-only **Preview Flight.command** and troubleshoot. Do not substitute an earlier file or simulator plan.

- [ ] Review the new timestamped `REVIEW-*.plan` and matching HTML in the printed `previews` subfolder. Verify the aircraft identity, coordinates and open area. These files contain precise location data. Regenerate after moving the aircraft or if launch and home disagree.
- [ ] The 80% battery check is a snapshot. A USB-only board may report unknown. Verify the actual flight battery, reserve and live health before launch. A generated file does not confer flight readiness.

## 3. Transfer and cross-check while disarmed

- [ ] Reopen QGroundControl and confirm only the intended vehicle is connected. In [Plan View](https://docs.qgroundcontrol.com/Stable_V5.1/en/qgc-user-guide/plan_view/plan_view.html) open the specific new plan. Never use `SIMULATION_ONLY.plan` or `SITL_ONLY-*` on the physical aircraft.
- [ ] Compare all commands, home, heading, altitude frame, clearance, speed, geofences and rally points against the site and backup. A plan upload can replace existing fences and rally points. Stop if anything is missing or mismatched.
- [ ] Upload in QGroundControl and wait for success. Explicitly download the mission **from the vehicle** and save that download under a separate filename. Do not just save the original twice. Run the comparison with both actual paths.

```sh
.venv/bin/python verify_mission.py "/path/to/original.plan" "/path/to/download.plan"
```

The verifier compares commands and fence/rally data, allowing small coordinate and altitude quantization. Firmware or QGC can rewrite fields. Treat any mismatch as a stop for investigation. A match cannot prove where the files came from, which aircraft is connected, the active item, real home or flight readiness.

## 4. Supervised launch and recovery

- [ ] Follow the lab's power-down and propeller installation procedure. Disconnect USB. Use an in-flight telemetry link and the tested RC link. Recheck the loaded mission starts at takeoff after power changes. Verify aircraft position, heading, actual home when available, configured emergency return path, flight battery, weather, reserve and arming report.
- [ ] Confirm the pilot and spotter know who can call an abort and how the pilot will take control with and without working GPS. Resolve every warning. Keep the landing area clear for the entire flight.
- [ ] The pilot initiates the mission via the verified [PX4 Mission](https://docs.px4.io/main/en/flight_modes_mc/mission) or [ArduCopter Auto](https://ardupilot.org/copter/docs/auto-mode.html) procedure rehearsed in simulation. Start behavior differs. Never assume moving the sticks cancels Auto.
- [ ] Monitor the aircraft directly and follow mission progress in QGroundControl. If it deviates, the environment changes, or the pilot sees a warning, follow the rehearsed abort procedure. Do not continue a failed mission just to complete the grid.
- [ ] Confirm touchdown, disarm and stopped motors before approaching. Disconnect power per the aircraft manual. Save the track and logs and compare against the planned route before repeating.

The transmitter is the handheld pilot control. The receiver relays its switches and sticks to the Pixhawk. Test mode switching, receiver signal-loss indication and configured responses separately from ground-station link loss. See [PX4 safety settings](https://docs.px4.io/main/en/config/safety) or [ArduCopter radio failsafe](https://ardupilot.org/copter/docs/radio-failsafe.html).

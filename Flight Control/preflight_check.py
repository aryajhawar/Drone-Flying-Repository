import math


def check_preflight(telemetry, manual_checks, min_battery=80):

    results = {}

    # 1. Check connection
    results["MAVLink connection"] = telemetry.get("connected")

    # 2. Check that the drone is disarmed
    armed = telemetry.get("armed")

    results["Drone disarmed"] = (
        None if armed is None else armed is False
    )

    # 3. Check battery percentage
    battery = telemetry.get("battery_percent")

    if battery is None or not 0 <= battery <= 100:
        results["Battery level"] = None
    else:
        results["Battery level"] = battery >= min_battery

    # 4. Check GPS fix
    gps_fix = telemetry.get("gps_fix")

    if gps_fix is None:
        results["GPS fix"] = None
    else:
        results["GPS fix"] = gps_fix in (3, 4, 5, 6)

    # 5. Check telemetry freshness
    data_age = telemetry.get("data_age_seconds")

    if data_age is None or not math.isfinite(data_age):
        results["Telemetry freshness"] = None
    else:
        results["Telemetry freshness"] = 0 <= data_age <= 2

    # 6. Check mission validation
    results["Mission validated"] = manual_checks.get(
        "mission_validated"
    )

    # 7. Check hardware and operating conditions
    required_checks = {
        "Hardware inspected": "hardware_inspected",
        "RC control verified": "rc_verified",
        "Sensors calibrated": "sensors_calibrated",
        "Failsafes verified": "failsafes_verified",
        "Autopilot checks passed": "autopilot_ready",
        "Flight area reviewed": "area_reviewed",
        "Weather reviewed": "weather_reviewed",
        "Takeoff and landing reviewed": "takeoff_landing_reviewed",
        "SITL testing completed": "sitl_tested"
    }

    for label, key in required_checks.items():
        results[label] = manual_checks.get(key)

    # Every required check must explicitly be True
    all_passed = all(
        result is True for result in results.values()
    )

    return all_passed, results


def print_report(telemetry, manual_checks):

    all_passed, results = check_preflight(
        telemetry,
        manual_checks
    )

    print("\n===== PREFLIGHT CHECK =====")

    for check, passed in results.items():

        if passed is True:
            status = "PASS"
        elif passed is False:
            status = "FAIL"
        else:
            status = "UNKNOWN"

        print(f"[{status}] {check}")

    print("-" * 35)

    if all_passed:
        print("RESULT: Preliminary checks passed.")
        print("Supervised flight review still required.")
    else:
        print("RESULT: NO GO - resolve outstanding checks.")

    return all_passed


if __name__ == "__main__":

    # Artificial telemetry for offline testing only
    telemetry = {
        "connected": True,
        "armed": False,
        "battery_percent": 85,
        "gps_fix": 3,
        "data_age_seconds": 0.5
    }

    # Hardware checks have not been performed
    manual_checks = {
        "mission_validated": True
    }

    print("TEST 1: Simulated telemetry, unverified hardware")

    assert not print_report(telemetry, manual_checks)

    print("\nTEST 2: Simulated low battery")

    low_battery = telemetry.copy()
    low_battery["battery_percent"] = 15

    assert not print_report(low_battery, manual_checks)

    print("\nTEST 3: No telemetry available")

    assert not print_report({}, {})

    print("\nAll expected test outcomes confirmed.")
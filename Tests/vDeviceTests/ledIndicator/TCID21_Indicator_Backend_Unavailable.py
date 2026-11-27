"""
/**
 * @file TCID21_Indicator_Backend_Unavailable.py
 * @brief Verifies LEDControl behavior when the AIDL indicator is unavailable.
 *
 * @testcase TCID21_Indicator_Backend_Unavailable
 * @details Stops the backend through target-provided commands, activates
 *          LEDControl, verifies all APIs fail, then restores the backend and
 *          confirms LEDControl recovers after reactivation.
 */
"""

import os
import shlex
import subprocess
import time

from utils import (
    LEDCONTROL_CALLSIGN,
    PLUGIN_INIT_WAIT,
    SKIPPED,
    activate_plugin,
    deactivate_plugin,
    log_error,
    log_info,
    log_success,
    log_warning,
    jsonrpc_has_error,
    send_jsonrpc_command,
)


STOP_COMMAND = os.environ.get("LEDCONTROL_BACKEND_STOP_COMMAND", "").strip()
START_COMMAND = os.environ.get("LEDCONTROL_BACKEND_START_COMMAND", "").strip()
BACKEND_SETTLE_SECONDS = float(
    os.environ.get("LEDCONTROL_BACKEND_SETTLE_SECONDS", "2")
)


def _run_control_command(command, label):
    try:
        result = subprocess.run(
            shlex.split(command),
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except (OSError, ValueError) as exc:
        log_error(f"{label} command could not run: {exc}")
        return False

    if result.stdout.strip():
        log_info(f"{label} stdout: {result.stdout.strip()}")
    if result.stderr.strip():
        log_warning(f"{label} stderr: {result.stderr.strip()}")
    return result.returncode == 0


def run_test():
    if not STOP_COMMAND or not START_COMMAND:
        log_warning(
            "TCID21_Indicator_Backend_Unavailable Skipped: set "
            "LEDCONTROL_BACKEND_STOP_COMMAND and "
            "LEDCONTROL_BACKEND_START_COMMAND to enable fault injection"
        )
        return SKIPPED

    start_time = time.perf_counter()
    backend_stop_attempted = False
    failures = []

    try:
        if not deactivate_plugin(LEDCONTROL_CALLSIGN):
            log_error(
                "TCID21_Indicator_Backend_Unavailable Failed "
                "(unable to deactivate LEDControl before fault injection)"
            )
            return False

        backend_stop_attempted = True
        if not _run_control_command(STOP_COMMAND, "Backend stop"):
            log_error(
                "TCID21_Indicator_Backend_Unavailable Failed "
                "(backend stop command failed)"
            )
            return False
        time.sleep(BACKEND_SETTLE_SECONDS)

        if not activate_plugin(LEDCONTROL_CALLSIGN):
            log_error(
                "TCID21_Indicator_Backend_Unavailable Failed "
                "(LEDControl activation failed with backend unavailable)"
            )
            return False
        time.sleep(PLUGIN_INIT_WAIT)

        calls = (
            ("getLEDState", None),
            ("getSupportedLEDStates", None),
            ("setLEDState", {"state": "ACTIVE"}),
        )
        for method, params in calls:
            response = send_jsonrpc_command(
                f"{LEDCONTROL_CALLSIGN}.{method}",
                params=params,
            )
            log_warning(f"{method} backend-unavailable response: {response}")
            if not jsonrpc_has_error(response):
                failures.append(f"{method} did not return an error")
    finally:
        deactivate_plugin(LEDCONTROL_CALLSIGN)
        if backend_stop_attempted:
            if not _run_control_command(START_COMMAND, "Backend start"):
                failures.append("backend start command failed")
            else:
                time.sleep(BACKEND_SETTLE_SECONDS)

        if activate_plugin(LEDCONTROL_CALLSIGN):
            time.sleep(PLUGIN_INIT_WAIT)
            health = send_jsonrpc_command(
                f"{LEDCONTROL_CALLSIGN}.getLEDState"
            )
            if not isinstance(health, dict) or "error" in health:
                failures.append("getLEDState failed after backend recovery")
        else:
            failures.append("LEDControl reactivation failed after recovery")

    if failures:
        log_error(
            "TCID21_Indicator_Backend_Unavailable Failed: "
            + "; ".join(failures)
        )
        return False

    elapsed = time.perf_counter() - start_time
    message = "TCID21_Indicator_Backend_Unavailable Passed"
    if os.environ.get("ENABLE_TC_PROFILING"):
        log_success(f"{message} time consumed: {elapsed:.3f}s")
    else:
        log_success(message)
    return True

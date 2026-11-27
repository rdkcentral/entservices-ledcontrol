"""
/**
 * @file TCID20_Inactive_Plugin_APIs.py
 * @brief Verifies LEDControl APIs fail while the plugin is inactive.
 *
 * @testcase TCID20_Inactive_Plugin_APIs
 * @details Deactivates LEDControl, verifies all public APIs return JSON-RPC
 *          errors, then reactivates the plugin and confirms recovery.
 */
"""

import os
import time

from utils import (
    LEDCONTROL_CALLSIGN,
    PLUGIN_INIT_WAIT,
    activate_plugin,
    deactivate_plugin,
    log_error,
    log_info,
    log_success,
    log_warning,
    jsonrpc_has_error,
    send_jsonrpc_command,
)


SETTLE_SECONDS = float(
    os.environ.get("LEDCONTROL_DEACTIVATE_SETTLE_SECONDS", "2")
)


def run_test():
    start_time = time.perf_counter()
    reactivated = False
    failures = []

    try:
        log_info("Deactivating org.rdk.LEDControl")
        if not deactivate_plugin(LEDCONTROL_CALLSIGN):
            log_error(
                "TCID20_Inactive_Plugin_APIs Failed "
                "(plugin deactivation failed)"
            )
            return False
        time.sleep(SETTLE_SECONDS)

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
            log_warning(f"{method} inactive response: {response}")
            if not jsonrpc_has_error(response):
                failures.append(f"{method} did not return an error")
    finally:
        log_info("Reactivating org.rdk.LEDControl")
        reactivated = activate_plugin(LEDCONTROL_CALLSIGN)
        if reactivated:
            time.sleep(PLUGIN_INIT_WAIT)

    if not reactivated:
        failures.append("plugin reactivation failed")
    else:
        health = send_jsonrpc_command(
            f"{LEDCONTROL_CALLSIGN}.getLEDState"
        )
        if not isinstance(health, dict) or "error" in health:
            failures.append("getLEDState failed after reactivation")

    if failures:
        log_error(
            "TCID20_Inactive_Plugin_APIs Failed: " + "; ".join(failures)
        )
        return False

    elapsed = time.perf_counter() - start_time
    message = "TCID20_Inactive_Plugin_APIs Passed"
    if os.environ.get("ENABLE_TC_PROFILING"):
        log_success(f"{message} time consumed: {elapsed:.3f}s")
    else:
        log_success(message)
    return True

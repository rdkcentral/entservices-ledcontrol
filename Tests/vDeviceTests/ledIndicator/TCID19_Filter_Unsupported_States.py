"""
/**
 * @file TCID19_Filter_Unsupported_States.py
 * @brief Verifies getSupportedLEDStates filters raw backend state names.
 *
 * @testcase TCID19_Filter_Unsupported_States
 * @details Requires a successful supported-state response and verifies it
 *          contains only recognized middleware state names.
 */
"""

import os
import time

from utils import (
    LEDCONTROL_CALLSIGN,
    log_error,
    log_info,
    log_success,
    log_warning,
    send_jsonrpc_command,
)


ALLOWED_STATES = {
    "ACTIVE",
    "STANDBY",
    "WPS_CONNECTING",
    "WPS_CONNECTED",
    "WPS_ERROR",
    "FACTORY_RESET",
    "USB_UPGRADE",
    "DOWNLOAD_ERROR",
}

FORBIDDEN_RAW_STATES = {
    "NONE",
    "BOOT",
    "NO_IP",
    "WIFI_ERROR",
    "WPS_SES_OVERLAP",
    "PSU_FAILURE",
    "IP_ACQUIRED",
    "OFF",
    "DEEP_SLEEP",
    "FULL_SYSTEM_RESET",
    "SOFTWARE_DOWNLOAD_ERROR",
}


def run_test():
    start_time = time.perf_counter()
    response = send_jsonrpc_command(
        f"{LEDCONTROL_CALLSIGN}.getSupportedLEDStates"
    )
    log_warning(f"Response: {response}")
    if not isinstance(response, dict) or "error" in response:
        log_error(
            "TCID19_Filter_Unsupported_States Failed "
            "(getSupportedLEDStates returned an error)"
        )
        return False

    result = response.get("result")
    if not isinstance(result, dict) or result.get("success") is not True:
        log_error(
            "TCID19_Filter_Unsupported_States Failed "
            "(invalid result shape or success=false)"
        )
        return False

    states = result.get("supportedLEDStates")
    if not isinstance(states, list) or not all(
        isinstance(state, str) for state in states
    ):
        log_error(
            "TCID19_Filter_Unsupported_States Failed "
            "(supportedLEDStates is not a string list)"
        )
        return False

    returned = set(states)
    log_info(f"Returned middleware states: {sorted(returned)}")
    forbidden = returned & FORBIDDEN_RAW_STATES
    unknown = returned - ALLOWED_STATES
    if forbidden:
        log_error(
            "TCID19_Filter_Unsupported_States Failed "
            f"(raw backend states leaked: {sorted(forbidden)})"
        )
        return False
    if unknown:
        log_error(
            "TCID19_Filter_Unsupported_States Failed "
            f"(unknown middleware states returned: {sorted(unknown)})"
        )
        return False

    elapsed = time.perf_counter() - start_time
    message = "TCID19_Filter_Unsupported_States Passed"
    if os.environ.get("ENABLE_TC_PROFILING"):
        log_success(f"{message} time consumed: {elapsed:.3f}s")
    else:
        log_success(message)
    return True

"""
/**
 * @file TCID16_Reject_Invalid_States.py
 * @brief Verifies malformed LED state values are rejected.
 *
 * @testcase TCID16_Reject_Invalid_States
 * @details Sends unknown, incorrectly cased, empty, null, and numeric state
 *          values and verifies every request is rejected without side effects.
 */
"""

import os
import time

from utils import exercise_rejected_led_states, log_error, log_success


INVALID_STATES = (
    ("unknown state", "INVALID_STATE"),
    ("lowercase state", "active"),
    ("mixed-case state", "Active"),
    ("invalid separator", "WPS-CONNECTING"),
    ("empty state", ""),
    ("null state", None),
    ("numeric state", 999),
)


def run_test():
    start_time = time.perf_counter()
    failures = exercise_rejected_led_states(INVALID_STATES)
    if failures:
        log_error(
            "TCID16_Reject_Invalid_States Failed: " + "; ".join(failures)
        )
        return False

    elapsed = time.perf_counter() - start_time
    message = "TCID16_Reject_Invalid_States Passed"
    if os.environ.get("ENABLE_TC_PROFILING"):
        log_success(f"{message} time consumed: {elapsed:.3f}s")
    else:
        log_success(message)
    return True

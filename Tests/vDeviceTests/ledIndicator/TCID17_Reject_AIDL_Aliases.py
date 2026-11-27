"""
/**
 * @file TCID17_Reject_AIDL_Aliases.py
 * @brief Verifies backend-only state aliases are rejected by setLEDState.
 *
 * @testcase TCID17_Reject_AIDL_Aliases
 * @details Sends IP_ACQUIRED, OFF, and DEEP_SLEEP through the middleware
 *          setter and verifies they are rejected without changing LED state.
 */
"""

import os
import time

from utils import exercise_rejected_led_states, log_error, log_success


AIDL_ONLY_STATES = (
    ("AIDL alias IP_ACQUIRED", "IP_ACQUIRED"),
    ("AIDL alias OFF", "OFF"),
    ("AIDL alias DEEP_SLEEP", "DEEP_SLEEP"),
)


def run_test():
    start_time = time.perf_counter()
    failures = exercise_rejected_led_states(AIDL_ONLY_STATES)
    if failures:
        log_error(
            "TCID17_Reject_AIDL_Aliases Failed: " + "; ".join(failures)
        )
        return False

    elapsed = time.perf_counter() - start_time
    message = "TCID17_Reject_AIDL_Aliases Passed"
    if os.environ.get("ENABLE_TC_PROFILING"):
        log_success(f"{message} time consumed: {elapsed:.3f}s")
    else:
        log_success(message)
    return True

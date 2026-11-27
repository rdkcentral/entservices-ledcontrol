"""
/**
 * @file TCID15_Reject_NONE_State.py
 * @brief Verifies setLEDState rejects the unmappable NONE state.
 *
 * @testcase TCID15_Reject_NONE_State
 * @details Sends NONE through the middleware setter, requires a JSON-RPC
 *          error, and verifies the current LED state is unchanged.
 */
"""

import os
import time

from utils import exercise_rejected_led_states, log_error, log_success


def run_test():
    start_time = time.perf_counter()
    failures = exercise_rejected_led_states((("NONE state", "NONE"),))
    if failures:
        log_error(
            "TCID15_Reject_NONE_State Failed: " + "; ".join(failures)
        )
        return False

    elapsed = time.perf_counter() - start_time
    message = "TCID15_Reject_NONE_State Passed"
    if os.environ.get("ENABLE_TC_PROFILING"):
        log_success(f"{message} time consumed: {elapsed:.3f}s")
    else:
        log_success(message)
    return True

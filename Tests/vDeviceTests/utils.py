"""
/**
 * @file utils.py
 * @brief Utility module providing helper functions and constants for LED indicator test suite.
 *
 * @testcase utils
 * @details Provides logging utilities, JSON-RPC communication, curl command execution, plugin activation, and vComponent configuration support for test cases.
 *
 * @precondition
 *  - JSON-RPC endpoint and vComponent API are accessible via configured endpoints.
 *  - vComponent YAML configuration files are available locally or at /etc paths.
 *
 * @dependencies
 *  - os, json, subprocess, tempfile, re, pathlib (Python standard library)
 *
 * @expected_result
 *  - All utility functions execute successfully with proper logging and response handling.
 *
 * @pass_criteria
 *  - Helper functions return expected data types and handle errors gracefully.
 *
 * @failure_criteria
 *  - Endpoint connectivity issues, malformed responses, or missing configuration files.
 */
"""

import os
import json
import subprocess
import tempfile
import re
import time
from pathlib import Path


# Base paths for vComponent YAML commands.
# Prefer testcase-local YAMLs, fallback to /etc paths, and allow env overrides.
_BASE_DIR = Path(__file__).resolve().parent
_LOCAL_INDICATOR_CMD_BASE = _BASE_DIR / "vcomponent_configurations" / "indicator" / "commands"

def _pick_existing_dir(primary, fallback):
    if primary.is_dir():
        return str(primary)
    return fallback


INDICATOR_CMD_BASE = os.environ.get("INDICATOR_CMD_BASE") or _pick_existing_dir(
    _LOCAL_INDICATOR_CMD_BASE,
    "/etc/indicator/vcomponent_configurations/commands",
)

# Endpoint selection for local/QEMU execution.
# - TARGET_HOST sets both MW and vComponent host in one place.
# - Explicit URL env vars take precedence.
TARGET_HOST = os.environ.get("TARGET_HOST", "127.0.0.1")
JSONRPC_PORT = os.environ.get("JSONRPC_PORT", "9998")
VCOMPONENT_PORT = os.environ.get("VCOMPONENT_PORT", "8080")
WPEFRAMEWORK_JSONRPC_URL = (
    os.environ.get("WPEFRAMEWORK_JSONRPC_URL")
    or os.environ.get("JSONRPC_URL")
    or f"http://{TARGET_HOST}:{JSONRPC_PORT}/jsonrpc"
)
VCOMPONENT_API_URL = (
    os.environ.get("VCOMPONENT_API_URL")
    or f"http://{TARGET_HOST}:{VCOMPONENT_PORT}/api/postKVP"
)
PLUGIN_INIT_WAIT = float(
    os.environ.get(
        "LEDCONTROL_PLUGIN_INIT_WAIT",
        os.environ.get("PLUGIN_INIT_WAIT", "6"),
    )
)
SKIPPED = "SKIPPED"
LEDCONTROL_CALLSIGN = "org.rdk.LEDControl"
LEDCONTROL_WRITABLE_STATES = {
    "ACTIVE",
    "STANDBY",
    "WPS_CONNECTING",
    "WPS_CONNECTED",
    "WPS_ERROR",
    "FACTORY_RESET",
    "USB_UPGRADE",
    "DOWNLOAD_ERROR",
}


# ---------- ANSI COLOR CONSTANTS ----------
RESET = "\033[0m"
BOLD = "\033[1m"

RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
CYAN = "\033[96m"

PROFILING_ENABLED_ENV = "ENABLE_TC_PROFILING"

# ---------- OPTIONAL LOG HELPERS ----------
def log_info(msg):
    print(f"{CYAN}{msg}{RESET}")

def log_success(msg):
    if os.environ.get(PROFILING_ENABLED_ENV, "0").lower() not in ("1", "true", "yes"):
        msg = re.sub(r"\s+time consumed:\s+\d+(?:\.\d+)?s$", "", msg)
    print(f"{GREEN}{BOLD}{msg}{RESET}")

def log_warning(msg):
    print(f"{YELLOW}{msg}{RESET}")

def log_error(msg):
    print(f"{RED}{BOLD}{msg}{RESET}")


def send_jsonrpc_command(method, params=None, request_id=1, timeout=5):
    '''Send a JSON-RPC request to WPEFramework and return parsed response dict.
    Returns None when request fails or response is not JSON.
    '''
    payload = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": method,
    }
    if params is not None:
        payload["params"] = params

    cmd = [
        "curl", "-sS", "--max-time", str(timeout),
        "-H", "Content-Type: application/json",
        "-X", "POST",
        "--data", json.dumps(payload),
        WPEFRAMEWORK_JSONRPC_URL,
    ]

    try:
        result = subprocess.run(
            cmd,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if result.returncode != 0:
            return None
        body = (result.stdout or "").strip()
        if not body:
            return None
        return json.loads(body)
    except Exception:
        return None


def get_led_state():
    response = send_jsonrpc_command(f"{LEDCONTROL_CALLSIGN}.getLEDState")
    if not isinstance(response, dict) or "error" in response:
        return None
    result = response.get("result")
    if not isinstance(result, dict):
        return None
    state = result.get("state")
    return state if isinstance(state, str) else None


def set_led_state(state):
    return send_jsonrpc_command(
        f"{LEDCONTROL_CALLSIGN}.setLEDState",
        params={"state": state},
    )


def jsonrpc_has_error(response):
    return (
        isinstance(response, dict)
        and isinstance(response.get("error"), dict)
    )


def exercise_rejected_led_states(cases):
    baseline = get_led_state()
    if baseline is None:
        return ["unable to read baseline LED state"]

    failures = []
    try:
        for label, state in cases:
            log_info(f"Submitting {label}: state={state!r}")
            response = set_led_state(state)
            log_warning(f"Response: {response}")
            if not jsonrpc_has_error(response):
                failures.append(f"{label} was not rejected")

            current = get_led_state()
            if current != baseline:
                failures.append(
                    f"{label} changed state from {baseline} to {current}"
                )
    finally:
        current = get_led_state()
        if (
            current != baseline
            and baseline in LEDCONTROL_WRITABLE_STATES
        ):
            set_led_state(baseline)
            time.sleep(1)

    return failures


def activate_plugin(callsign, timeout_seconds=40):
    '''Activate an RDK plugin via Controller.1.activate.
    Returns True on success, False otherwise.
    '''
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        response = send_jsonrpc_command(
            "Controller.1.activate",
            params={"callsign": callsign},
            request_id=1234567890,
        )
        if not response or "error" in response:
            time.sleep(1)
            continue
        return "result" in response
    return False


def deactivate_plugin(callsign, timeout_seconds=40):
    '''Deactivate an RDK plugin via Controller.1.deactivate.
    Returns True on success, False otherwise.
    '''
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        response = send_jsonrpc_command(
            "Controller.1.deactivate",
            params={"callsign": callsign},
            request_id=1234567890,
        )
        if not response or "error" in response:
            time.sleep(1)
            continue
        return "result" in response
    return False

def send_curl_command(curl_command):
    '''This function is used to send the curl commands to get the output response using os module'''
    output_response = ""
    try:
        # Send the curl command using os.system module
        response = os.popen(curl_command)

        # Find the line that is a valid JSON for extracting only the json response
        for line in response.readlines():
            try:
                # Try to parse the current line as JSON
                json.loads(line)
                output_response = line
                # Exit the loop as we found the JSON line
                break
            except json.JSONDecodeError:
                # If current line is not a valid JSON, just pass and continue with the next line
                pass

        # Check the output response and add a message if the obtained output response is null
        if len(output_response) < 5:
            output_response = "< No response from WPEFramework >"
    except:
        print("Inside Utils.py : Exception in send_curl_command function")
    finally:
        # Return the output json response of given curl command as a string
        return output_response


def send_vcomponent_command(yaml_file_path):
    '''Post a YAML command file to the vComponent HTTP API (new implementation).
    Uses: curl -sS -X POST -H "Content-Type: application/x-yaml"
               --data-binary @<yaml_file> http://127.0.0.1:8080/api/postKVP
    Returns (http_code: int, body: str) tuple.
    http_code 200 indicates success.
    '''
    def _post_file(path_to_post):
        cmd = [
            "curl", "-sS", "-w", "\n%{http_code}",
            "-X", "POST",
            "-H", "Content-Type: application/x-yaml",
            "--data-binary", f"@{path_to_post}",
            VCOMPONENT_API_URL,
        ]

        result = subprocess.run(
            cmd,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        # curl output format is: <body>\n<http_code> from "-w \n%{http_code}"
        # Keep split robust even when body is empty (e.g. "\n200").
        stdout = result.stdout or ""
        parts = stdout.rsplit("\n", 1)
        if len(parts) == 2:
            body = parts[0]
            http_code_str = parts[1].strip()
        else:
            body = stdout.strip()
            http_code_str = "0"
        try:
            http_code = int(http_code_str)
        except ValueError:
            http_code = 0
        # Some vComponent builds close the connection without sending an HTTP
        # response body/status after applying YAML, which curl reports as
        # CURLE_GOT_NOTHING (52). Treat this as accepted so callers can
        # continue with functional verification via MW APIs.
        if (
            http_code == 0
            and result.returncode == 52
            and "Empty reply from server" in (result.stderr or "")
        ):
            return 200, "Empty reply from server (accepted)"
        # Help diagnosis when curl cannot connect (HTTP code 000).
        if http_code == 0 and result.stderr.strip():
            body = result.stderr.strip()
        return http_code, body

    try:
        if not Path(yaml_file_path).is_file():
            return 0, f"YAML file not found: {yaml_file_path}"

        http_code, body = _post_file(yaml_file_path)

        # Compatibility fallback for indicator set-state commands.
        # Some vComponent variants expect different YAML key casing/command style.
        p = Path(yaml_file_path)
        is_indicator_state_cmd = (
            "/indicator/commands/" in str(p).replace("\\", "/")
            and (
                p.name.startswith("indicator_set_state_")
                or p.name.startswith("SetState_")
            )
        )
        if is_indicator_state_cmd and 200 <= http_code < 300:
            try:
                original_text = p.read_text(encoding="utf-8")
                compat_text = (
                    original_text
                    .replace("\nIndicator:\n", "\nindicator:\n")
                    .replace("\n  command: set_state\n", "\n  command: setState\n")
                    .replace("\n  instance_id:", "\n  instanceId:")
                )
                if compat_text != original_text:
                    with tempfile.NamedTemporaryFile(
                        mode="w",
                        suffix=".yaml",
                        prefix="indicator_compat_",
                        delete=False,
                        encoding="utf-8",
                    ) as tmp:
                        tmp.write(compat_text)
                        tmp_path = tmp.name
                    try:
                        compat_code, compat_body = _post_file(tmp_path)
                        if 200 <= compat_code < 300:
                            body = f"{body}; compat_variant={compat_body}"
                    finally:
                        try:
                            os.unlink(tmp_path)
                        except OSError:
                            pass
            except Exception:
                # Keep original response semantics if compatibility post fails.
                pass

            # Last-resort compatibility: if explicitly enabled, enforce the
            # equivalent MW state. Disabled by default to avoid masking
            # vComponent-path regressions.
            if os.environ.get("ENABLE_INDICATOR_MW_FALLBACK", "0").lower() not in ("1", "true", "yes"):
                return http_code, body
            try:
                token = ""
                m_new = re.match(r"^SetState_(.+)\.yaml$", p.name)
                m_old = re.match(r"^indicator_set_state_(.+)\.yaml$", p.name)
                if m_new:
                    token = m_new.group(1).lower()
                elif m_old:
                    token = m_old.group(1)

                state_map = {
                    "active": "ACTIVE",
                    "standby": "STANDBY",
                    "wps_connecting": "WPS_CONNECTING",
                    "wps_connected": "WPS_CONNECTED",
                    "wps_error": "WPS_ERROR",
                    "full_system_reset": "FACTORY_RESET",
                    "usb_upgrade": "USB_UPGRADE",
                    "software_download_error": "DOWNLOAD_ERROR",
                    # AIDL states that MW maps to canonical values.
                    "deep_sleep": "STANDBY",
                    "off": "STANDBY",
                    "ip_acquired": "ACTIVE",
                }
                mw_state = state_map.get(token)
                if mw_state:
                    mw_resp = send_jsonrpc_command(
                        "org.rdk.LEDControl.setLEDState",
                        params={"state": mw_state},
                        request_id=987654321,
                    )
                    mw_ok = False
                    if isinstance(mw_resp, dict) and "error" not in mw_resp:
                        result = mw_resp.get("result")
                        mw_ok = (result is True) or (
                            isinstance(result, dict) and result.get("success") is True
                        )
                    if mw_ok:
                        body = f"{body}; mw_fallback_set={mw_state}"
            except Exception:
                pass

        return http_code, body
    except Exception as exc:
        print(f"Inside Utils.py : Exception in send_vcomponent_command: {exc}")
        return 0, ""

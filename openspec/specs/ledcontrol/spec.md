# LEDControl Plugin Specification

## Overview
The `LEDControl` plugin (callsign `org.rdk.LEDControl`) is a Thunder (WPEFramework) plugin that exposes the platform LED indicator state through `Exchange::ILEDControl` over COM-RPC and generated JSON-RPC. It provides runtime discovery of supported states, reads the current indicator state, and requests a mapped platform state.

The specification describes the behavior of the implementation as it exists in this repository.

## Description
Provide a single Thunder plugin specification for runtime discovery and control of the platform LED indicator state through COM-RPC and JSON-RPC.

## Requirements

### Requirement: Plugin lifecycle
The thin `LEDControl` plugin SHALL create `LEDControlImplementation` out-of-process through `Root<Exchange::ILEDControl>` with a 5000 ms timeout, register generated `JLEDControl` JSON-RPC methods when the implementation is available, and unregister and release the implementation during deactivation.

#### Scenario: Successful initialization
- **WHEN** Thunder activates the plugin and `Root<Exchange::ILEDControl>` returns an implementation
- **THEN** `Initialize` returns an empty string and `getLEDState`, `getSupportedLEDStates`, and `setLEDState` are registered

#### Scenario: Implementation cannot be created
- **WHEN** `Root<Exchange::ILEDControl>` returns null
- **THEN** `Initialize` returns `"LEDControl plugin could not be initialised"` and no LED JSON-RPC methods are registered

#### Scenario: Deinitialization
- **WHEN** Thunder deactivates the plugin
- **THEN** JSON-RPC methods are unregistered, the implementation is released, the matching remote connection is terminated and released when present, and the shell reference is released

#### Scenario: Out-of-process crash
- **WHEN** the remote connection whose id matches `_connectionId` is deactivated
- **THEN** the plugin submits a `DEACTIVATED` / `FAILURE` job for its shell
- **AND** a deactivation of a non-matching connection id is ignored

### Requirement: Platform indicator initialization
`LEDControlImplementation` SHALL initialize the Android Binder indicator service during construction, acquire `IIndicatorManager`, obtain the first indicator id, acquire `IIndicator`, and mark the platform initialized only after those steps succeed.

#### Scenario: Indicator service available
- **WHEN** the indicator manager and first indicator can be acquired
- **THEN** the implementation logs successful acquisition and enables indicator operations

#### Scenario: Indicator service unavailable
- **WHEN** the Binder service is missing, cannot be cast, returns no indicator ids, or cannot acquire an indicator
- **THEN** initialization is logged as failed and indicator operations report `ERROR_NOT_SUPPORTED`
- **AND** construction completes and the plugin object remains available

#### Scenario: Destructor
- **WHEN** `LEDControlImplementation` is destroyed after successful initialization
- **THEN** the implementation releases the indicator and indicator-manager handles and resets its initialized state

### Requirement: Get LED state
`getLEDState` SHALL read the current state from `IIndicator::get`, map the returned platform state to `Exchange::ILEDControl::LEDControlState`, and return the middleware string name.

The plugin SHALL return `ERROR_NONE` for a successful read. A recognized platform alias SHALL be mapped according to the alias table. An unrecognized platform state SHALL return `LEDSTATE_NONE` and `ERROR_NONE`. If the platform indicator is unavailable, the call SHALL return `ERROR_NOT_SUPPORTED`. If the AIDL read fails, the call SHALL return `ERROR_GENERAL`.

#### Scenario: Current state read
- **WHEN** the indicator read returns `ACTIVE`
- **THEN** `getLEDState` returns `{"state":"ACTIVE"}`

#### Scenario: Platform alias read
- **WHEN** the indicator read returns `IP_ACQUIRED`, `OFF`, or `DEEP_SLEEP`
- **THEN** the call maps `IP_ACQUIRED` to `ACTIVE`, and `OFF` or `DEEP_SLEEP` to `STANDBY`

#### Scenario: Unknown platform state
- **WHEN** the indicator read returns a state not in the middleware/AIDL mapping
- **THEN** the call returns `NONE` without surfacing the unknown platform string

#### Scenario: Indicator unavailable
- **WHEN** the implementation is not initialized or has no indicator handle
- **THEN** the call returns `ERROR_NOT_SUPPORTED`

#### Scenario: Indicator read failure
- **WHEN** `IIndicator::get` returns an unsuccessful Binder status
- **THEN** the call returns `ERROR_GENERAL`

### Requirement: Discover supported LED states
`getSupportedLEDStates` SHALL call `IIndicator::getCapabilities`, filter `Capabilities.supportedStates` through the middleware/AIDL state mapping, remove unrecognized platform states, and return the recognized middleware names without duplicates.

The call SHALL set `success=true` and return `ERROR_NONE` after a successful capabilities read, even if the resulting recognized-state list is empty.

#### Scenario: Supported states returned
- **WHEN** capabilities contain recognized states
- **THEN** `getSupportedLEDStates` returns `supportedLEDStates` as a string array, `success=true`, and `ERROR_NONE`

#### Scenario: Runtime subset
- **WHEN** the platform supports only `ACTIVE` and `STANDBY`
- **THEN** the result contains only `ACTIVE` and `STANDBY`

#### Scenario: Unrecognized platform states
- **WHEN** capabilities contain AIDL-only or unknown states
- **THEN** unrecognized states are skipped and no middleware name is synthesized for them

#### Scenario: Indicator unavailable
- **WHEN** the implementation is not initialized or has no indicator handle
- **THEN** the call returns `ERROR_NOT_SUPPORTED`

#### Scenario: Capabilities read failure
- **WHEN** `IIndicator::getCapabilities` returns an unsuccessful Binder status
- **THEN** the call returns `ERROR_GENERAL`

### Requirement: Set LED state
`setLEDState` SHALL accept one middleware state, map it to the corresponding AIDL indicator string, call `IIndicator::set`, and set `success=true` only when both the Binder call and returned set result succeed.

The call SHALL use the platform-mapped value for state changes and SHALL not expose a state transition sequence or ordering policy.

#### Scenario: Valid state set
- **WHEN** `setLEDState` is called with a supported and mappable state
- **THEN** the implementation calls `IIndicator::set` with the corresponding AIDL state and, on success, returns `{"success":true}`

#### Scenario: Supported state mapping
- **WHEN** a caller requests `FACTORY_RESET` or `DOWNLOAD_ERROR`
- **THEN** the implementation maps `FACTORY_RESET` to `FULL_SYSTEM_RESET` and `DOWNLOAD_ERROR` to `SOFTWARE_DOWNLOAD_ERROR`

#### Scenario: Indicator unavailable
- **WHEN** the implementation is not initialized or has no indicator handle
- **THEN** the call returns `ERROR_NOT_SUPPORTED`

#### Scenario: State cannot be mapped
- **WHEN** `state` is `NONE`, `MAX`, or another unmapped enum value
- **THEN** the call returns `ERROR_BAD_REQUEST` and does not call the indicator

#### Scenario: Indicator set failure
- **WHEN** `IIndicator::set` returns an unsuccessful Binder status or `setResult=false`
- **THEN** the call returns `ERROR_GENERAL`

### Requirement: Middleware and platform state mapping
The middleware SHALL recognize these wire names:

| Middleware wire name | Middleware enum | AIDL/indicator name | Alias behavior |
| :-- | :-- | :-- | :-- |
| `NONE` | `LEDSTATE_NONE` | unmapped | No valid set operation |
| `ACTIVE` | `LEDSTATE_ACTIVE` | `ACTIVE` | `IP_ACQUIRED` maps to ACTIVE |
| `STANDBY` | `LEDSTATE_STANDBY` | `STANDBY` | `OFF` and `DEEP_SLEEP` map to STANDBY |
| `WPS_CONNECTING` | `LEDSTATE_WPS_CONNECTING` | `WPS_CONNECTING` | none |
| `WPS_CONNECTED` | `LEDSTATE_WPS_CONNECTED` | `WPS_CONNECTED` | none |
| `WPS_ERROR` | `LEDSTATE_WPS_ERROR` | `WPS_ERROR` | none |
| `FACTORY_RESET` | `LEDSTATE_FACTORY_RESET` | `FULL_SYSTEM_RESET` | none |
| `USB_UPGRADE` | `LEDSTATE_USB_UPGRADE` | `USB_UPGRADE` | none |
| `DOWNLOAD_ERROR` | `LEDSTATE_DOWNLOAD_ERROR` | `SOFTWARE_DOWNLOAD_ERROR` | none |
| `MAX` | `LEDSTATE_MAX` | unmapped | Sentinel; not settable |

#### Scenario: AIDL-only states
- **WHEN** the platform returns `BOOT`, `NO_IP`, `WIFI_ERROR`, `WPS_SES_OVERLAP`, `PSU_FAILURE`, or another unmapped AIDL state
- **THEN** it is not returned as a supported middleware state and is not settable through the middleware

### Requirement: Concurrency
Indicator capabilities, reads, and writes SHALL be serialized with the implementation's `_adminLock` critical section.

#### Scenario: Concurrent indicator operations
- **WHEN** multiple calls access the indicator
- **THEN** capabilities, read, and write calls do not execute concurrently through the implementation

### Requirement: Plugin configuration
The plugin SHALL use callsign `org.rdk.LEDControl`, precondition `Platform`, `autostart=false`, and an optional `startuporder` from `PLUGIN_LEDCONTROL_STARTUPORDER`.

The root configuration SHALL contain `mode=PLUGIN_LEDCONTROL_MODE` and `locator=lib<PLUGIN_IMPLEMENTATION>.so`; the implementation library is `libWPEFrameworkLEDControlImplementation.so` for the standard build.

#### Scenario: Default startup
- **WHEN** no overrides are supplied
- **THEN** the plugin is not auto-started and waits for the `Platform` precondition

#### Scenario: Custom startup order
- **WHEN** `PLUGIN_LEDCONTROL_STARTUPORDER` is set
- **THEN** the generated plugin configuration includes that startup order

## Architecture / Design

```
 +-------------------------------+
 | JSON-RPC / COM-RPC client     |
 +---------------+---------------+
                 |
                 v
 +---------------+---------------+   Root<ILEDControl>()   +--------------------------------+
 | LEDControl                    | ----------------------> | LEDControlImplementation       |
 | IPlugin + JSONRPC             |   out-of-process       | Exchange::ILEDControl          |
 | JLEDControl register/unregister|                      | plugin/LEDControlImplementation|
 +---------------+---------------+                         +---------------+----------------+
                 |                                                 |
                 v                                                 v
       Thunder JSON-RPC handlers                         Android Binder indicator
                                                           IIndicatorManager / IIndicator
                                                                           |
                                                                           v
                                                                      HAL indicator
```

Key components:
- `LEDControl` is the thin Thunder plugin and owns remote connection lifecycle.
- `LEDControlImplementation` owns the Binder indicator handles and performs state mapping.
- `Exchange::ILEDControl` is the COM-RPC and generated JSON-RPC interface.
- No LED event or notification is emitted by the current interface.

## External Interfaces

Interface: `Exchange::ILEDControl`, API documentation version 1.0.0. Plugin implementation metadata is 1.0.2. Callsign: `org.rdk.LEDControl`.

| Method | Params | Result | Events |
| :-- | :-- | :-- | :-- |
| `getLEDState` | none | `{"state":"<LED state>"}` | none |
| `getSupportedLEDStates` | none | `{"supportedLEDStates":["<LED state>", ...],"success":true}` | none |
| `setLEDState` | `{"state":"<LED state>"}` | `{"success":true}` | none |

JSON-RPC examples:
```json
{"jsonrpc":"2.0","id":0,"method":"org.rdk.LEDControl.getLEDState"}
```
```json
{"jsonrpc":"2.0","id":1,"method":"org.rdk.LEDControl.getSupportedLEDStates"}
```
```json
{"jsonrpc":"2.0","id":2,"method":"org.rdk.LEDControl.setLEDState","params":{"state":"FACTORY_RESET"}}
```

Error and result conventions:
- `ERROR_NONE` indicates successful operation.
- `ERROR_NOT_SUPPORTED` indicates that the implementation or platform indicator is unavailable.
- `ERROR_BAD_REQUEST` indicates an unmappable LED enum.
- `ERROR_GENERAL` indicates Binder capability/read/write failure.

## Performance
No explicit latency or throughput target is defined in the repository.

The implementation performs in-process mapping after a single Binder capabilities, read, or write call. It creates no background polling thread and emits no events. The plugin root creation timeout is 5000 ms.

## Security
- The plugin SHALL NOT set unmapped enum values or AIDL-only states.
- The plugin SHALL reject `NONE` and `MAX` for set operations with `ERROR_BAD_REQUEST`.
- The plugin SHALL have no authentication or authorization policy in its implementation; Thunder/host security must be the controlling boundary.
- State capability and hardware access SHALL be protected by the implementation critical section.

## Versioning & Compatibility
The interface is documented as API version 1.0.0, while plugin implementation metadata is 1.0.2. The implementation also provides a backward-compatible overload of `GetLEDState`.

## Conformance Testing & Validation
- L2 JSON-RPC and COM-RPC tests cover supported states, state get/set operations, and capability/error cases in `Tests/L2Tests/tests/LedControl_L2Test.cpp`.
- vDevice tests cover get state, supported states, set state, state sequences/lifecycle flows, alias mapping, and supported-state validation under `Tests/vDeviceTests/ledIndicator/`.
- Test infrastructure is documented in `Tests/README.md`.

## Covered Code
- `plugin/LEDControl.cpp`:
    - `LEDControl::LEDControl`
    - `LEDControl::~LEDControl`
    - `LEDControl::Initialize`
    - `LEDControl::Deinitialize`
    - `LEDControl::Information`
    - `LEDControl::Deactivated`
- `plugin/LEDControl.h`:
    - `LEDControl`
    - `~LEDControl`
    - `Initialize`
    - `Deinitialize`
    - `Information`
    - `Deactivated`
- `plugin/LEDControlImplementation.cpp`:
    - `LEDControlImplementation::LEDControlImplementation`
    - `LEDControlImplementation::~LEDControlImplementation`
    - `LEDControlImplementation::GetSupportedLEDStates`
    - `LEDControlImplementation::GetLEDState`
    - `LEDControlImplementation::SetLEDState`
    - `ledControlStateToAidlState`
    - `aidlStateToLEDControlState`
    - `LEDControlStateToString`
    - `findByAidlState`
- `plugin/LEDControlImplementation.h`:
    - `LEDControlImplementation`
    - `~LEDControlImplementation`
    - `GetSupportedLEDStates`
    - `GetLEDState`
    - `SetLEDState`
- `plugin/LEDControl.config`:
    - Plugin callsign, precondition, autostart, startup order, mode, and locator configuration
- `plugin/CMakeLists.txt`:
    - Plugin and implementation library build configuration
- `Tests/L2Tests/tests/LedControl_L2Test.cpp`:
    - `LEDControl_L2test`
    - `LEDControl_L2test::LEDControl_L2test`
    - `LEDControl_L2test::~LEDControl_L2test`
    - `CreateDeviceLEDControlInterfaceObject`
    - `LEDControl_L2test::CreateDeviceLEDControlInterfaceObject`
    - L2 JSON-RPC and COM-RPC test cases
- `Tests/vDeviceTests/ledIndicator/`:
    - LED indicator virtual-device test scripts
- `Tests/README.md`:
    - Test infrastructure documentation

## Open Queries
- The implementation currently uses Android Binder indicator HAL APIs, while older architecture and L2 test files describe DS-FPD APIs. Confirm whether DS-FPD compatibility remains required or whether the AIDL implementation is the authoritative target.
- L2 tests use `org.rdk.LEDControl.1` in some JSON-RPC identifiers and the implementation documentation uses `org.rdk.LEDControl`; confirm the intended versioned callsign behavior.
- The API document declares ILEDControl 1.0.0, while plugin metadata is 1.0.2. Confirm whether the plugin metadata and interface version should be kept aligned.
- No performance target is recorded. Confirm whether required latency, throughput, and resource limits should be specified.
- No plugin-level caller authorization is implemented. Confirm whether Thunder ACL or another host mechanism is the required authorization boundary.
- Supported-state discovery does not define behavior for zero recognized states. Confirm whether an empty array with `success=true` or a platform-not-supported result is desired.
- The vDevice suite contains longer state lifecycle tests and alias validation, but no repository result report is present. Confirm whether vDevice tests are release gates.

## References
- [LEDControl.md](../../../../LEDControl.md) - generated API documentation
- `plugin/LEDControl.cpp` - plugin lifecycle and JSON-RPC registration
- `plugin/LEDControlImplementation.cpp` - AIDL indicator integration and state mapping
- `plugin/LEDControl.config` - Thunder plugin configuration
- `Tests/L2Tests/tests/LedControl_L2Test.cpp` - L2 JSON-RPC and COM-RPC coverage

## Change History
- [2026-12-23] - openspec-templater - Restructured to match spec template.

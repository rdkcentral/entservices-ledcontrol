#pragma once

#include <string>
#include <vector>

// One shared library owns the state used by both the plugin and the L2 test DSO.
namespace LEDControlAidlMock {
struct State {
    bool serviceAvailable = true;
    bool managerAvailable = true;
    bool idsOk = true;
    bool indicatorOk = true;
    bool indicatorAvailable = true;
    bool capabilitiesOk = true;
    bool getOk = true;
    bool setOk = true;
    bool setResult = true;
    std::vector<std::string> ids { "default" };
    std::vector<std::string> supportedStates { "ACTIVE" };
    std::string currentState = "ACTIVE";
    std::string requestedState;
    std::string requestedId;
    std::string requestedService;
    unsigned capabilitiesCalls = 0;
    unsigned getCalls = 0;
    unsigned setCalls = 0;
};

__attribute__((visibility("default"))) void Configure(const State& state);
__attribute__((visibility("default"))) State Snapshot();
__attribute__((visibility("default"))) void Reset();
__attribute__((visibility("default"))) bool GetService(const std::string& name);
}

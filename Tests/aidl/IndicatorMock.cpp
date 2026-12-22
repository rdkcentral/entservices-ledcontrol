#include <IndicatorMock.h>

#include <mutex>
#include <com/rdk/hal/indicator/IIndicatorManager.h>

namespace {
std::mutex stateMutex;
LEDControlAidlMock::State state;
}

namespace LEDControlAidlMock {
void Configure(const State& value)
{
    std::lock_guard<std::mutex> lock(stateMutex);
    state = value;
}

State Snapshot()
{
    std::lock_guard<std::mutex> lock(stateMutex);
    return state;
}

void Reset()
{
    Configure(State {});
}

bool GetService(const std::string& name)
{
    std::lock_guard<std::mutex> lock(stateMutex);
    state.requestedService = name;
    return state.serviceAvailable;
}
}

namespace com { namespace rdk { namespace hal { namespace indicator {
android::binder::Status IIndicatorManager::getIndicatorIds(std::vector<IIndicator::Id>* ids)
{
    std::lock_guard<std::mutex> lock(stateMutex);
    *ids = state.ids;
    return android::binder::Status(state.idsOk);
}

android::binder::Status IIndicatorManager::getIndicator(
    const IIndicator::Id& id, android::sp<IIndicator>* indicator)
{
    std::lock_guard<std::mutex> lock(stateMutex);
    state.requestedId = id;
    if (state.indicatorOk && state.indicatorAvailable) {
        *indicator = new IIndicator();
    } else {
        indicator->clear();
    }
    return android::binder::Status(state.indicatorOk);
}

android::binder::Status IIndicator::getCapabilities(Capabilities* capabilities)
{
    std::lock_guard<std::mutex> lock(stateMutex);
    ++state.capabilitiesCalls;
    capabilities->supportedStates.clear();
    for (const auto& name : state.supportedStates) {
        capabilities->supportedStates.emplace_back(name);
    }
    return android::binder::Status(state.capabilitiesOk);
}

android::binder::Status IIndicator::get(android::String16* value)
{
    std::lock_guard<std::mutex> lock(stateMutex);
    ++state.getCalls;
    *value = android::String16(state.currentState);
    return android::binder::Status(state.getOk);
}

android::binder::Status IIndicator::set(const android::String16& value, bool* result)
{
    std::lock_guard<std::mutex> lock(stateMutex);
    ++state.setCalls;
    state.requestedState = value.str();
    *result = state.setResult;
    if (state.setOk && state.setResult) {
        state.currentState = value.str();
    }
    return android::binder::Status(state.setOk);
}
}}}}

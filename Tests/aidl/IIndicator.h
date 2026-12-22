#pragma once

#include <string>
#include <binder/IServiceManager.h>
#include <com/rdk/hal/indicator/Capabilities.h>

namespace com { namespace rdk { namespace hal { namespace indicator {
class __attribute__((visibility("default"))) IIndicator : public android::IBinder {
public:
    using Id = std::string;
    virtual ~IIndicator() = default;
    virtual android::binder::Status getCapabilities(Capabilities* capabilities);
    virtual android::binder::Status get(android::String16* state);
    virtual android::binder::Status set(const android::String16& state, bool* result);
};
}}}}

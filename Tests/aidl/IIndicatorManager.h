#pragma once

#include <com/rdk/hal/indicator/IIndicator.h>

namespace com { namespace rdk { namespace hal { namespace indicator {
class __attribute__((visibility("default"))) IIndicatorManager : public android::IBinder {
public:
    virtual ~IIndicatorManager() = default;
    static std::string serviceName()
    {
        return "com.rdk.hal.indicator.IIndicatorManager/default";
    }
    virtual android::binder::Status getIndicatorIds(std::vector<IIndicator::Id>* ids);
    virtual android::binder::Status getIndicator(
        const IIndicator::Id& id, android::sp<IIndicator>* indicator);
};
}}}}

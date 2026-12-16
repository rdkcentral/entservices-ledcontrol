#!/bin/sh

set -eu

HEADER_ROOT="${1:?usage: generate_aidl_stub_headers.sh <header-root>}"

mkdir -p \
  "${HEADER_ROOT}/binder" \
  "${HEADER_ROOT}/utils" \
  "${HEADER_ROOT}/linux/android" \
  "${HEADER_ROOT}/com/rdk/hal/indicator"

cat <<'EOF' > "${HEADER_ROOT}/utils/String16.h"
#ifndef STUB_UTILS_STRING16_H
#define STUB_UTILS_STRING16_H

#include <string>

namespace android {
class String16 {
public:
    String16() = default;
    explicit String16(const char* value) : mValue(value ? value : "") {}
    explicit String16(const std::string& value) : mValue(value) {}

    const std::string& str() const { return mValue; }

    friend bool operator==(const String16& lhs, const String16& rhs) { return lhs.mValue == rhs.mValue; }
    friend bool operator!=(const String16& lhs, const String16& rhs) { return !(lhs == rhs); }

private:
    std::string mValue;
};
}

#endif
EOF

cat <<'EOF' > "${HEADER_ROOT}/utils/String8.h"
#ifndef STUB_UTILS_STRING8_H
#define STUB_UTILS_STRING8_H

#include <string>

#include "String16.h"

namespace android {
class String8 {
public:
    String8() = default;
    explicit String8(const char* value) : mValue(value ? value : "") {}
    explicit String8(const String16& value) : mValue(value.str()) {}

    const char* c_str() const { return mValue.c_str(); }
    const char* string() const { return mValue.c_str(); }

private:
    std::string mValue;
};
}

#endif
EOF

cat <<'EOF' > "${HEADER_ROOT}/utils/Vector.h"
#ifndef STUB_UTILS_VECTOR_H
#define STUB_UTILS_VECTOR_H

#include <vector>

namespace android {
template <typename T>
using Vector = std::vector<T>;
}

#endif
EOF

cat <<'EOF' > "${HEADER_ROOT}/utils/StrongPointer.h"
#ifndef STUB_UTILS_STRONGPOINTER_H
#define STUB_UTILS_STRONGPOINTER_H

#include <memory>

namespace android {
template <typename T>
class sp {
public:
    sp() = default;
    sp(std::nullptr_t) : mPtr(nullptr) {}
    sp(T* ptr) : mPtr(ptr) {}
    sp(const std::shared_ptr<T>& ptr) : mPtr(ptr) {}

    T* get() const { return mPtr.get(); }
    T* operator->() const { return mPtr.get(); }
    operator bool() const { return static_cast<bool>(mPtr); }
    bool operator==(std::nullptr_t) const { return mPtr == nullptr; }
    bool operator!=(std::nullptr_t) const { return mPtr != nullptr; }

    sp& operator=(T* ptr) {
        mPtr.reset(ptr);
        return *this;
    }

    void clear() { mPtr.reset(); }

private:
    std::shared_ptr<T> mPtr;
};
}

#endif
EOF

cat <<'EOF' > "${HEADER_ROOT}/binder/Status.h"
#ifndef STUB_BINDER_STATUS_H
#define STUB_BINDER_STATUS_H

#include <string>
#include <utility>

#include "utils/String8.h"

namespace android { namespace binder {
class Status {
public:
    Status() : mOk(true), mMessage("OK") {}
    explicit Status(bool ok, std::string message = "OK") : mOk(ok), mMessage(std::move(message)) {}

    static Status ok() { return Status(true, "OK"); }
    bool isOk() const { return mOk; }
    android::String8 toString8() const { return android::String8(mMessage.c_str()); }

private:
    bool mOk;
    std::string mMessage;
};
}}

#endif
EOF

cat <<'EOF' > "${HEADER_ROOT}/binder/IServiceManager.h"
#ifndef STUB_BINDER_ISERVICEMANAGER_H
#define STUB_BINDER_ISERVICEMANAGER_H

#include "binder/Status.h"
#include "utils/StrongPointer.h"
#include "utils/String16.h"
#include "utils/Vector.h"

namespace android {
class IBinder {
public:
    virtual ~IBinder() = default;
};

class IServiceManager {
public:
    virtual ~IServiceManager() = default;
    virtual sp<IBinder> getService(const String16&) { return sp<IBinder>(new IBinder()); }
    virtual Vector<String16> listServices() { return {}; }
};

class StubServiceManager : public IServiceManager {};

inline sp<IServiceManager> defaultServiceManager()
{
    static sp<IServiceManager> manager(new StubServiceManager());
    return manager;
}

template <typename T>
sp<T> interface_cast(const sp<IBinder>&)
{
    return sp<T>(new T());
}
}

#endif
EOF

cat <<'EOF' > "${HEADER_ROOT}/binder/ProcessState.h"
#ifndef STUB_BINDER_PROCESSSTATE_H
#define STUB_BINDER_PROCESSSTATE_H

namespace android {
class ProcessState {
public:
    static ProcessState* self()
    {
        static ProcessState instance;
        return &instance;
    }

    void startThreadPool() {}
};
}

#endif
EOF

cat <<'EOF' > "${HEADER_ROOT}/linux/android/binder.h"
#ifndef STUB_LINUX_ANDROID_BINDER_H
#define STUB_LINUX_ANDROID_BINDER_H

#include <cstdint>
#include <sys/ioctl.h>

typedef uintptr_t binder_uintptr_t;

struct binder_version {
    int32_t protocol_version;
};

struct binder_write_read {
    uint64_t write_size;
    uint64_t write_consumed;
    binder_uintptr_t write_buffer;
    uint64_t read_size;
    uint64_t read_consumed;
    binder_uintptr_t read_buffer;
};

struct binder_transaction_data {
    union {
        uint32_t handle;
        binder_uintptr_t ptr;
    } target;
    binder_uintptr_t cookie;
    uint32_t code;
    uint32_t flags;
    int32_t sender_pid;
    int32_t sender_euid;
    uint64_t data_size;
    uint64_t offsets_size;
    union {
        struct {
            binder_uintptr_t buffer;
            binder_uintptr_t offsets;
        } ptr;
        uint8_t buf[8];
    } data;
};

#define BINDER_WRITE_READ _IOWR('b', 1, struct binder_write_read)
#define BC_TRANSACTION 0x0
#define TF_ACCEPT_FDS 0x10
#define BR_REPLY 0x1
#define BR_DEAD_REPLY 0x2
#define BR_FAILED_REPLY 0x3
#define BR_TRANSACTION_COMPLETE 0x4
#define BR_NOOP 0x5
#define BR_OK 0x6

#endif
EOF

cat <<'EOF' > "${HEADER_ROOT}/com/rdk/hal/indicator/Capabilities.h"
#ifndef STUB_COM_RDK_HAL_INDICATOR_CAPABILITIES_H
#define STUB_COM_RDK_HAL_INDICATOR_CAPABILITIES_H

#include <vector>

#include "utils/String16.h"

namespace com { namespace rdk { namespace hal { namespace indicator {
struct Capabilities {
    std::vector<android::String16> supportedStates {
        android::String16("ACTIVE")
    };
};
}}}}

#endif
EOF

cat <<'EOF' > "${HEADER_ROOT}/com/rdk/hal/indicator/IIndicator.h"
#ifndef STUB_COM_RDK_HAL_INDICATOR_IINDICATOR_H
#define STUB_COM_RDK_HAL_INDICATOR_IINDICATOR_H

#include <string>

#include "binder/IServiceManager.h"
#include "binder/Status.h"
#include "com/rdk/hal/indicator/Capabilities.h"

#ifdef RDK_SERVICE_L2_TEST
#include "dsFPD.h"
#include "dsError.h"
#endif

namespace com { namespace rdk { namespace hal { namespace indicator {
class IIndicator : public android::IBinder {
public:
    using Id = std::string;

    virtual ~IIndicator() = default;

    virtual android::binder::Status getCapabilities(Capabilities* capabilities)
    {
#ifdef RDK_SERVICE_L2_TEST
        try {
            unsigned int states = 0;
            if (dsFPGetSupportedLEDStates(&states) != dsERR_NONE) {
                return android::binder::Status(false);
            }
            if (capabilities) {
                capabilities->supportedStates.clear();
                if (states & (1 << dsFPD_LED_DEVICE_ACTIVE)) capabilities->supportedStates.emplace_back("ACTIVE");
                if (states & (1 << dsFPD_LED_DEVICE_STANDBY)) capabilities->supportedStates.emplace_back("STANDBY");
                if (states & (1 << dsFPD_LED_DEVICE_WPS_CONNECTING)) capabilities->supportedStates.emplace_back("WPS_CONNECTING");
                if (states & (1 << dsFPD_LED_DEVICE_WPS_CONNECTED)) capabilities->supportedStates.emplace_back("WPS_CONNECTED");
                if (states & (1 << dsFPD_LED_DEVICE_WPS_ERROR)) capabilities->supportedStates.emplace_back("WPS_ERROR");
                if (states & (1 << dsFPD_LED_DEVICE_FACTORY_RESET)) capabilities->supportedStates.emplace_back("FULL_SYSTEM_RESET");
                if (states & (1 << dsFPD_LED_DEVICE_USB_UPGRADE)) capabilities->supportedStates.emplace_back("USB_UPGRADE");
                if (states & (1 << dsFPD_LED_DEVICE_SOFTWARE_DOWNLOAD_ERROR)) capabilities->supportedStates.emplace_back("SOFTWARE_DOWNLOAD_ERROR");
            }
            return android::binder::Status::ok();
        } catch (...) {
            return android::binder::Status(false);
        }
#else
        if (capabilities) {
            *capabilities = Capabilities();
        }
        return android::binder::Status::ok();
#endif
    }

    virtual android::binder::Status get(android::String16* state)
    {
#ifdef RDK_SERVICE_L2_TEST
        try {
            dsFPDLedState_t dsState = dsFPD_LED_DEVICE_MAX;
            if (dsFPGetLEDState(&dsState) != dsERR_NONE) {
                return android::binder::Status(false);
            }
            if (state) {
                switch (dsState) {
                case dsFPD_LED_DEVICE_NONE: *state = android::String16("NONE"); break;
                case dsFPD_LED_DEVICE_ACTIVE: *state = android::String16("ACTIVE"); break;
                case dsFPD_LED_DEVICE_STANDBY: *state = android::String16("STANDBY"); break;
                case dsFPD_LED_DEVICE_WPS_CONNECTING: *state = android::String16("WPS_CONNECTING"); break;
                case dsFPD_LED_DEVICE_WPS_CONNECTED: *state = android::String16("WPS_CONNECTED"); break;
                case dsFPD_LED_DEVICE_WPS_ERROR: *state = android::String16("WPS_ERROR"); break;
                case dsFPD_LED_DEVICE_FACTORY_RESET: *state = android::String16("FULL_SYSTEM_RESET"); break;
                case dsFPD_LED_DEVICE_USB_UPGRADE: *state = android::String16("USB_UPGRADE"); break;
                case dsFPD_LED_DEVICE_SOFTWARE_DOWNLOAD_ERROR: *state = android::String16("SOFTWARE_DOWNLOAD_ERROR"); break;
                default: *state = android::String16("UNKNOWN"); break;
                }
            }
            return android::binder::Status::ok();
        } catch (...) {
            return android::binder::Status(false);
        }
#else
        if (state) {
            *state = android::String16("ACTIVE");
        }
        return android::binder::Status::ok();
#endif
    }

    virtual android::binder::Status set(const android::String16& state, bool* result)
    {
#ifdef RDK_SERVICE_L2_TEST
        try {
            dsFPDLedState_t dsState = dsFPD_LED_DEVICE_MAX;
            if (state == android::String16("ACTIVE")) dsState = dsFPD_LED_DEVICE_ACTIVE;
            else if (state == android::String16("STANDBY")) dsState = dsFPD_LED_DEVICE_STANDBY;
            else if (state == android::String16("WPS_CONNECTING")) dsState = dsFPD_LED_DEVICE_WPS_CONNECTING;
            else if (state == android::String16("WPS_CONNECTED")) dsState = dsFPD_LED_DEVICE_WPS_CONNECTED;
            else if (state == android::String16("WPS_ERROR")) dsState = dsFPD_LED_DEVICE_WPS_ERROR;
            else if (state == android::String16("FULL_SYSTEM_RESET")) dsState = dsFPD_LED_DEVICE_FACTORY_RESET;
            else if (state == android::String16("USB_UPGRADE")) dsState = dsFPD_LED_DEVICE_USB_UPGRADE;
            else if (state == android::String16("SOFTWARE_DOWNLOAD_ERROR")) dsState = dsFPD_LED_DEVICE_SOFTWARE_DOWNLOAD_ERROR;
            if (dsState == dsFPD_LED_DEVICE_MAX || dsFPSetLEDState(dsState) != dsERR_NONE) {
                if (result) *result = false;
                return android::binder::Status(false);
            }
            if (result) *result = true;
            return android::binder::Status::ok();
        } catch (...) {
            if (result) *result = false;
            return android::binder::Status(false);
        }
#else
        if (result) {
            *result = true;
        }
        return android::binder::Status::ok();
#endif
    }
};
}}}}

#endif
EOF

cat <<'EOF' > "${HEADER_ROOT}/com/rdk/hal/indicator/IIndicatorManager.h"
#ifndef STUB_COM_RDK_HAL_INDICATOR_IINDICATORMANAGER_H
#define STUB_COM_RDK_HAL_INDICATOR_IINDICATORMANAGER_H

#include <string>
#include <vector>

#include "com/rdk/hal/indicator/IIndicator.h"

namespace com { namespace rdk { namespace hal { namespace indicator {
class IIndicatorManager : public android::IBinder {
public:
    virtual ~IIndicatorManager() = default;

    static std::string serviceName()
    {
        return "com.rdk.hal.indicator.IIndicatorManager/default";
    }

    virtual android::binder::Status getIndicatorIds(std::vector<IIndicator::Id>* ids)
    {
        if (ids) {
            *ids = { "default" };
        }
        return android::binder::Status::ok();
    }

    virtual android::binder::Status getIndicator(
        const IIndicator::Id&, android::sp<IIndicator>* indicator)
    {
        if (indicator) {
            *indicator = new IIndicator();
        }
        return android::binder::Status::ok();
    }
};
}}}}

#endif
EOF

#!/bin/sh
set -eu

HEADER_ROOT="${1:?usage: generate_aidl_stub_headers.sh <header-root>}"
SOURCE_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
mkdir -p "${HEADER_ROOT}/binder" "${HEADER_ROOT}/utils" \
    "${HEADER_ROOT}/com/rdk/hal/indicator"

cp "${SOURCE_ROOT}/aidl/IndicatorMock.h" "${HEADER_ROOT}/IndicatorMock.h"
cp "${SOURCE_ROOT}/aidl/IIndicator.h" "${SOURCE_ROOT}/aidl/IIndicatorManager.h" \
    "${HEADER_ROOT}/com/rdk/hal/indicator/"

cat <<'EOF' > "${HEADER_ROOT}/utils/String16.h"
#pragma once
#include <string>
namespace android {
class String16 {
public:
    String16() = default;
    explicit String16(const char* value) : mValue(value ? value : "") {}
    explicit String16(const std::string& value) : mValue(value) {}
    const std::string& str() const { return mValue; }
    friend bool operator==(const String16& a, const String16& b) { return a.mValue == b.mValue; }
    friend bool operator!=(const String16& a, const String16& b) { return !(a == b); }
private:
    std::string mValue;
};
}
EOF

cat <<'EOF' > "${HEADER_ROOT}/utils/String8.h"
#pragma once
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
EOF

cat <<'EOF' > "${HEADER_ROOT}/utils/Vector.h"
#pragma once
#include <vector>
namespace android {
template <typename T> using Vector = std::vector<T>;
}
EOF

cat <<'EOF' > "${HEADER_ROOT}/utils/StrongPointer.h"
#pragma once
#include <memory>
namespace android {
template <typename T>
class sp {
public:
    sp() = default;
    sp(std::nullptr_t) : mPtr(nullptr) {}
    sp(T* ptr) : mPtr(ptr) {}
    T* get() const { return mPtr.get(); }
    T* operator->() const { return mPtr.get(); }
    operator bool() const { return static_cast<bool>(mPtr); }
    bool operator==(std::nullptr_t) const { return mPtr == nullptr; }
    bool operator!=(std::nullptr_t) const { return mPtr != nullptr; }
    sp& operator=(T* ptr) { mPtr.reset(ptr); return *this; }
    void clear() { mPtr.reset(); }
private:
    std::shared_ptr<T> mPtr;
};
}
EOF

cat <<'EOF' > "${HEADER_ROOT}/binder/Status.h"
#pragma once
#include <utility>
#include "utils/String8.h"
namespace android { namespace binder {
class Status {
public:
    Status() : mOk(true), mMessage("OK") {}
    explicit Status(bool ok, std::string message = "")
        : mOk(ok), mMessage(std::move(message)) {}
    static Status ok() { return Status(true, "OK"); }
    bool isOk() const { return mOk; }
    android::String8 toString8() const { return android::String8(mMessage.c_str()); }
private:
    bool mOk;
    std::string mMessage;
};
}}
EOF

cat <<'EOF' > "${HEADER_ROOT}/binder/IServiceManager.h"
#pragma once
#include "binder/Status.h"
#include "utils/StrongPointer.h"
#include "utils/Vector.h"
#include "IndicatorMock.h"
namespace android {
class IBinder {
public:
    virtual ~IBinder() = default;
};
class IServiceManager {
public:
    virtual ~IServiceManager() = default;
    virtual sp<IBinder> getService(const String16& name)
    {
        return LEDControlAidlMock::GetService(name.str()) ? sp<IBinder>(new IBinder()) : nullptr;
    }
    virtual Vector<String16> listServices() { return {}; }
};
inline sp<IServiceManager> defaultServiceManager()
{
    static sp<IServiceManager> manager(new IServiceManager());
    return manager;
}
template <typename T>
sp<T> interface_cast(const sp<IBinder>& binder)
{
    return binder && LEDControlAidlMock::Snapshot().managerAvailable ? sp<T>(new T()) : nullptr;
}
}
EOF

cat <<'EOF' > "${HEADER_ROOT}/binder/ProcessState.h"
#pragma once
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
EOF

cat <<'EOF' > "${HEADER_ROOT}/com/rdk/hal/indicator/Capabilities.h"
#pragma once
#include <vector>
#include "utils/String16.h"
namespace com { namespace rdk { namespace hal { namespace indicator {
struct Capabilities {
    std::vector<android::String16> supportedStates;
};
}}}}
EOF

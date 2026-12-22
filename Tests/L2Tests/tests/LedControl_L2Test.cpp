/*
* If not stated otherwise in this file or this component's LICENSE file the
* following copyright and licenses apply:
*
* Copyright 2025 RDK Management
*
* Licensed under the Apache License, Version 2.0 (the "License");
* you may not use this file except in compliance with the License.
* You may obtain a copy of the License at
*
* http://www.apache.org/licenses/LICENSE-2.0
*
* Unless required by applicable law or agreed to in writing, software
* distributed under the License is distributed on an "AS IS" BASIS,
* WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
* See the License for the specific language governing permissions and
* limitations under the License.
*/

#include "L2Tests.h"
#include "L2TestsMock.h"
#include <IndicatorMock.h>
#include <gtest/gtest.h>
#include <interfaces/ILEDControl.h>

using namespace WPEFramework;
using Exchange::ILEDControl;
namespace AidlMock = LEDControlAidlMock;

namespace {
struct StateMapping {
    ILEDControl::LEDControlState state;
    const char* json;
    const char* aidl;
};
const StateMapping mappings[] = {
    { ILEDControl::LEDSTATE_ACTIVE, "ACTIVE", "ACTIVE" },
    { ILEDControl::LEDSTATE_STANDBY, "STANDBY", "STANDBY" },
    { ILEDControl::LEDSTATE_WPS_CONNECTING, "WPS_CONNECTING", "WPS_CONNECTING" },
    { ILEDControl::LEDSTATE_WPS_CONNECTED, "WPS_CONNECTED", "WPS_CONNECTED" },
    { ILEDControl::LEDSTATE_WPS_ERROR, "WPS_ERROR", "WPS_ERROR" },
    { ILEDControl::LEDSTATE_FACTORY_RESET, "FACTORY_RESET", "FULL_SYSTEM_RESET" },
    { ILEDControl::LEDSTATE_USB_UPGRADE, "USB_UPGRADE", "USB_UPGRADE" },
    { ILEDControl::LEDSTATE_DOWNLOAD_ERROR, "DOWNLOAD_ERROR", "SOFTWARE_DOWNLOAD_ERROR" },
};
}

class LEDControl_L2test : public L2TestMocks {
protected:
    void SetUp() override { Start(AidlMock::State {}); }
    void TearDown() override
    {
        Stop();
        AidlMock::Reset();
    }

    void Start(const AidlMock::State& state)
    {
        AidlMock::Configure(state);
        ASSERT_EQ(Core::ERROR_NONE, ActivateService("org.rdk.LEDControl"));
        active = true;
        engine = Core::ProxyType<RPC::InvokeServerType<1, 0, 4>>::Create();
        client = Core::ProxyType<RPC::CommunicatorClient>::Create(
            Core::NodeId("/tmp/communicator"), Core::ProxyType<Core::IIPCServer>(engine));
        ASSERT_TRUE(client.IsValid());
#if ((THUNDER_VERSION == 2) || ((THUNDER_VERSION == 4) && (THUNDER_VERSION_MINOR == 2)))
        engine->Announcements(client->Announcement());
#endif
        shell = client->Open<PluginHost::IShell>(_T("org.rdk.LEDControl"), ~0, 3000);
        ASSERT_NE(nullptr, shell);
        led = shell->QueryInterface<ILEDControl>();
        ASSERT_NE(nullptr, led);
    }

    void Stop()
    {
        if (led) { led->Release(); led = nullptr; }
        if (shell) { shell->Release(); shell = nullptr; }
        if (client.IsValid()) client.Release();
        if (engine.IsValid()) engine.Release();
        if (active) {
            EXPECT_EQ(Core::ERROR_NONE, DeactivateService("org.rdk.LEDControl"));
            active = false;
        }
    }

    std::vector<std::string> Supported()
    {
        RPC::IStringIterator* iterator = nullptr;
        bool success = false;
        EXPECT_EQ(Core::ERROR_NONE, led->GetSupportedLEDStates(iterator, success));
        EXPECT_TRUE(success);
        std::vector<std::string> result;
        if (iterator) {
            std::string value;
            while (iterator->Next(value)) result.push_back(value);
            iterator->Release();
        } else {
            ADD_FAILURE() << "Missing supported-state iterator";
        }
        return result;
    }

    ILEDControl* led = nullptr;
    PluginHost::IShell* shell = nullptr;
    bool active = false;
    Core::ProxyType<RPC::InvokeServerType<1, 0, 4>> engine;
    Core::ProxyType<RPC::CommunicatorClient> client;
};

TEST_F(LEDControl_L2test, DiscoversIndicatorThroughBinder)
{
    EXPECT_EQ("com.rdk.hal.indicator.IIndicatorManager/default",
        AidlMock::Snapshot().requestedService);
    EXPECT_EQ("default", AidlMock::Snapshot().requestedId);
}

TEST_F(LEDControl_L2test, ComRpcStateMappingsAndRoundTrips)
{
    for (const auto& mapping : mappings) {
        SCOPED_TRACE(mapping.json);
        AidlMock::State mock;
        mock.supportedStates = { mapping.aidl };
        AidlMock::Configure(mock);
        EXPECT_EQ(std::vector<std::string> { mapping.json }, Supported());
        bool success = false;
        EXPECT_EQ(Core::ERROR_NONE, led->SetLEDState(mapping.state, success));
        EXPECT_TRUE(success);
        EXPECT_EQ(mapping.aidl, AidlMock::Snapshot().requestedState);
        ILEDControl::LEDState result {};
        EXPECT_EQ(Core::ERROR_NONE, led->GetLEDState(result));
        EXPECT_EQ(mapping.state, result.state);
        EXPECT_EQ(1u, AidlMock::Snapshot().capabilitiesCalls);
        EXPECT_EQ(1u, AidlMock::Snapshot().setCalls);
        EXPECT_EQ(1u, AidlMock::Snapshot().getCalls);
    }
}

TEST_F(LEDControl_L2test, JsonRpcStateMappingsAndRoundTrips)
{
    for (const auto& mapping : mappings) {
        SCOPED_TRACE(mapping.json);
        JsonObject params;
        Core::JSON::Boolean result;
        params["state"] = mapping.json;
        ASSERT_EQ(Core::ERROR_NONE,
            InvokeServiceMethod("org.rdk.LEDControl.1", "setLEDState", params, result));
        EXPECT_TRUE(result.Value());
        EXPECT_EQ(mapping.aidl, AidlMock::Snapshot().requestedState);
        JsonObject empty, current;
        ASSERT_EQ(Core::ERROR_NONE,
            InvokeServiceMethod("org.rdk.LEDControl.1", "getLEDState", empty, current));
        ASSERT_TRUE(current.HasLabel("state"));
        EXPECT_EQ(mapping.json, current["state"].String());
    }
}

TEST_F(LEDControl_L2test, JsonRpcCapabilitiesUseAidlNames)
{
    auto mock = AidlMock::Snapshot();
    mock.supportedStates = { "FULL_SYSTEM_RESET", "SOFTWARE_DOWNLOAD_ERROR" };
    AidlMock::Configure(mock);
    JsonObject params, result;
    ASSERT_EQ(Core::ERROR_NONE,
        InvokeServiceMethod("org.rdk.LEDControl.1", "getSupportedLEDStates", params, result));
    EXPECT_TRUE(result["success"].Boolean());
    ASSERT_TRUE(result.HasLabel("supportedLEDStates"));
    auto states = result["supportedLEDStates"].Array();
    ASSERT_EQ(2u, states.Length());
    EXPECT_EQ("FACTORY_RESET", states[0].String());
    EXPECT_EQ("DOWNLOAD_ERROR", states[1].String());
    EXPECT_EQ(1u, AidlMock::Snapshot().capabilitiesCalls);
}

TEST_F(LEDControl_L2test, AidlAliasesAndUnknownCapabilities)
{
    const StateMapping aliases[] = {
        { ILEDControl::LEDSTATE_NONE, "NONE", "NONE" },
        { ILEDControl::LEDSTATE_NONE, "NONE", "BOOT" },
        { ILEDControl::LEDSTATE_ACTIVE, "ACTIVE", "IP_ACQUIRED" },
        { ILEDControl::LEDSTATE_STANDBY, "STANDBY", "OFF" },
        { ILEDControl::LEDSTATE_STANDBY, "STANDBY", "DEEP_SLEEP" },
        { ILEDControl::LEDSTATE_NONE, "NONE", "NO_IP" },
        { ILEDControl::LEDSTATE_NONE, "NONE", "WIFI_ERROR" },
        { ILEDControl::LEDSTATE_NONE, "NONE", "WPS_SES_OVERLAP" },
        { ILEDControl::LEDSTATE_NONE, "NONE", "PSU_FAILURE" },
    };
    for (const auto& alias : aliases) {
        SCOPED_TRACE(alias.aidl);
        AidlMock::State mock;
        mock.currentState = alias.aidl;
        mock.supportedStates = { alias.aidl, "UNKNOWN_FUTURE_STATE" };
        AidlMock::Configure(mock);
        ILEDControl::LEDState result {};
        EXPECT_EQ(Core::ERROR_NONE, led->GetLEDState(result));
        EXPECT_EQ(alias.state, result.state);
        const std::vector<std::string> expected =
            alias.state == ILEDControl::LEDSTATE_NONE
                ? std::vector<std::string> {}
                : std::vector<std::string> { alias.json };
        EXPECT_EQ(expected, Supported());
    }
    AidlMock::State mock;
    mock.supportedStates.clear();
    AidlMock::Configure(mock);
    EXPECT_TRUE(Supported().empty());
}

TEST_F(LEDControl_L2test, UnknownGetStateReturnsReadError)
{
    auto mock = AidlMock::Snapshot();
    mock.currentState = "UNKNOWN_FUTURE_STATE";
    AidlMock::Configure(mock);
    ILEDControl::LEDState result {};
    EXPECT_EQ(Core::ERROR_READ_ERROR, led->GetLEDState(result));
}

TEST_F(LEDControl_L2test, InvalidSetStatesDoNotReachAidl)
{
    bool success = true;
    EXPECT_EQ(Core::ERROR_NOT_SUPPORTED, led->SetLEDState(ILEDControl::LEDSTATE_NONE, success));
    EXPECT_FALSE(success);
    for (auto state : { ILEDControl::LEDSTATE_MAX,
                       static_cast<ILEDControl::LEDControlState>(999) }) {
        success = true;
        EXPECT_EQ(Core::ERROR_BAD_REQUEST, led->SetLEDState(state, success));
        EXPECT_FALSE(success);
    }
    EXPECT_EQ(0u, AidlMock::Snapshot().setCalls);
}

TEST_F(LEDControl_L2test, BinderStatusFailuresPropagate)
{
    AidlMock::State mock;
    mock.capabilitiesOk = mock.getOk = mock.setOk = false;
    AidlMock::Configure(mock);
    RPC::IStringIterator* iterator = nullptr;
    bool success = false;
    EXPECT_EQ(Core::ERROR_GENERAL, led->GetSupportedLEDStates(iterator, success));
    EXPECT_FALSE(success);
    EXPECT_EQ(nullptr, iterator);
    if (iterator) iterator->Release();
    ILEDControl::LEDState result {};
    EXPECT_EQ(Core::ERROR_GENERAL, led->GetLEDState(result));
    success = true;
    EXPECT_EQ(Core::ERROR_GENERAL, led->SetLEDState(ILEDControl::LEDSTATE_ACTIVE, success));
    EXPECT_FALSE(success);
    EXPECT_EQ(1u, AidlMock::Snapshot().capabilitiesCalls);
    EXPECT_EQ(1u, AidlMock::Snapshot().getCalls);
    EXPECT_EQ(1u, AidlMock::Snapshot().setCalls);
}

TEST_F(LEDControl_L2test, SetRejectionIsNotTransportSuccess)
{
    auto mock = AidlMock::Snapshot();
    mock.setResult = false;
    AidlMock::Configure(mock);
    bool success = true;
    EXPECT_EQ(Core::ERROR_GENERAL, led->SetLEDState(ILEDControl::LEDSTATE_STANDBY, success));
    EXPECT_FALSE(success);
    EXPECT_EQ("ACTIVE", AidlMock::Snapshot().currentState);
}

TEST_F(LEDControl_L2test, InitializationFailuresLeaveInterfaceUnavailable)
{
    for (unsigned failure = 0; failure < 6; ++failure) {
        SCOPED_TRACE(failure);
        Stop();
        AidlMock::State mock;
        switch (failure) {
        case 0: mock.serviceAvailable = false; break;
        case 1: mock.managerAvailable = false; break;
        case 2: mock.idsOk = false; break;
        case 3: mock.ids.clear(); break;
        case 4: mock.indicatorOk = false; break;
        case 5: mock.indicatorAvailable = false; break;
        }
        Start(mock);
        ASSERT_FALSE(HasFatalFailure());
        ILEDControl::LEDState result {};
        EXPECT_EQ(Core::ERROR_NOT_SUPPORTED, led->GetLEDState(result));
        bool success = false;
        RPC::IStringIterator* iterator = nullptr;
        EXPECT_EQ(Core::ERROR_NOT_SUPPORTED, led->GetSupportedLEDStates(iterator, success));
        EXPECT_FALSE(success);
        EXPECT_EQ(nullptr, iterator);
        if (iterator) iterator->Release();
        success = true;
        EXPECT_EQ(Core::ERROR_NOT_SUPPORTED, led->SetLEDState(ILEDControl::LEDSTATE_ACTIVE, success));
        EXPECT_FALSE(success);
        EXPECT_EQ(0u, AidlMock::Snapshot().getCalls);
        EXPECT_EQ(0u, AidlMock::Snapshot().setCalls);
        EXPECT_EQ(0u, AidlMock::Snapshot().capabilitiesCalls);
    }
}

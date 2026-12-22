# If not stated otherwise in this file or this component's license file the
# following copyright and licenses apply:
#
# Copyright 2020 RDK Management
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

set(PLUGIN_NAME LEDControl)
set(MODULE_NAME ${NAMESPACE}${PLUGIN_NAME})
set(PLUGIN_IMPLEMENTATION ${MODULE_NAME}Implementation)

set(PLUGIN_LEDCONTROL_STARTUPORDER "" CACHE STRING "To configure startup order of LEDControl plugin")

list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")

find_package(${NAMESPACE}Plugins REQUIRED)
find_package(${NAMESPACE}Definitions REQUIRED)
find_package(CompileSettingsDebug CONFIG REQUIRED)
find_package(${NAMESPACE}Helpers CONFIG QUIET)
if (NOT TARGET ${NAMESPACE}::${NAMESPACE}Helpers)
    find_package(${NAMESPACE}Helpers REQUIRED)
endif()

add_library(${MODULE_NAME} SHARED
        LEDControl.cpp
        Module.cpp)

set_target_properties(${MODULE_NAME} PROPERTIES
        CXX_STANDARD 17
        CXX_STANDARD_REQUIRED YES)

target_link_libraries(${MODULE_NAME}
    PRIVATE
        ${NAMESPACE}::${NAMESPACE}Helpers
        CompileSettingsDebug::CompileSettingsDebug
        ${NAMESPACE}Plugins::${NAMESPACE}Plugins
        ${NAMESPACE}Definitions::${NAMESPACE}Definitions)

install(TARGETS ${MODULE_NAME}
        DESTINATION lib/${STORAGE_DIRECTORY}/plugins)

add_library(${PLUGIN_IMPLEMENTATION} SHARED
	LEDControlImplementation.cpp
        Module.cpp
)

set_target_properties(${PLUGIN_IMPLEMENTATION} PROPERTIES
        CXX_STANDARD 17
        CXX_STANDARD_REQUIRED YES)

if (RDK_SERVICE_L2_TEST)
   find_library(TESTMOCKLIB_LIBRARIES NAMES TestMocklib)
   if (TESTMOCKLIB_LIBRARIES)
       message ("linking mock libraries ${TESTMOCKLIB_LIBRARIES} library")
       target_link_libraries(${PLUGIN_IMPLEMENTATION} PRIVATE ${TESTMOCKLIB_LIBRARIES})
   else (TESTMOCKLIB_LIBRARIES)
       message ("Require ${TESTMOCKLIB_LIBRARIES} library")
   endif (TESTMOCKLIB_LIBRARIES)
endif (RDK_SERVICES_L2_TEST)

target_compile_definitions(${PLUGIN_IMPLEMENTATION} PRIVATE MODULE_NAME=Plugin_${PLUGIN_NAME})

if(RDK_SERVICES_L1_TEST OR RDK_SERVICE_L2_TEST)
    message(STATUS "Using AIDL stub headers without linking libbinder/libutils for test builds")
else()
    find_package(Binder QUIET)
    if (Binder_FOUND)
        target_include_directories(${PLUGIN_IMPLEMENTATION} PRIVATE ${Binder_INCLUDE_DIRS})
        target_link_libraries(${PLUGIN_IMPLEMENTATION} PRIVATE ${Binder_LIBRARIES})
    else()
        target_link_libraries(${PLUGIN_IMPLEMENTATION} PRIVATE libbinder.so libutils.so)
    endif()
endif()

set(AIDL_INDICATOR_VERSION "0.2.0.0" CACHE STRING
    "Version of the AIDL Indicator SDK headers to use")

# The Indicator SDK stages generated headers beneath include/indicator/<version>.
set(AIDL_INDICATOR_INCLUDE_HINTS
    "${CMAKE_INSTALL_PREFIX}/include/indicator/${AIDL_INDICATOR_VERSION}"
    "${CMAKE_INSTALL_PREFIX}/include/rdk-halif-aidl/indicator/${AIDL_INDICATOR_VERSION}/include"
    "/usr/include/indicator/${AIDL_INDICATOR_VERSION}"
    "/usr/include/rdk-halif-aidl/indicator/${AIDL_INDICATOR_VERSION}/include"
    "/usr/local/include/indicator/${AIDL_INDICATOR_VERSION}"
    "/usr/local/include/rdk-halif-aidl/indicator/${AIDL_INDICATOR_VERSION}/include")
if (HALIF_INCLUDE_DIR)
    list(APPEND AIDL_INDICATOR_INCLUDE_HINTS
        "${HALIF_INCLUDE_DIR}/indicator/${AIDL_INDICATOR_VERSION}/include"
        "${HALIF_INCLUDE_DIR}/indicator/${AIDL_INDICATOR_VERSION}")
endif()

find_path(AIDL_INDICATOR_INCLUDE_DIR
    NAMES com/rdk/hal/indicator/IIndicatorManager.h
    HINTS
        ${AIDL_INDICATOR_INCLUDE_HINTS}
        "${CMAKE_INSTALL_PREFIX}/include"
        /usr/include
        /usr/local/include)
if (AIDL_INDICATOR_INCLUDE_DIR)
    target_include_directories(${PLUGIN_IMPLEMENTATION} PRIVATE ${AIDL_INDICATOR_INCLUDE_DIR})
    file(GLOB AIDL_INDICATOR_STUBS
        "${AIDL_INDICATOR_INCLUDE_DIR}/com/rdk/hal/indicator/*.cpp")
    if (AIDL_INDICATOR_STUBS)
        target_sources(${PLUGIN_IMPLEMENTATION} PRIVATE ${AIDL_INDICATOR_STUBS})
    elseif (NOT RDK_SERVICES_L1_TEST AND NOT RDK_SERVICE_L2_TEST)
        set(AIDL_INDICATOR_LIBRARY_HINTS
            "${CMAKE_INSTALL_PREFIX}/lib/rdk-halif-aidl"
            /usr/lib/rdk-halif-aidl
            /usr/local/lib/rdk-halif-aidl)
        if (HALIF_LIB_DIR)
            list(APPEND AIDL_INDICATOR_LIBRARY_HINTS "${HALIF_LIB_DIR}")
        endif()
        find_library(AIDL_INDICATOR_LIBRARY
            NAMES
                "indicator-v${AIDL_INDICATOR_VERSION}-cpp"
                indicator-vcurrent-cpp
                indicator-cpp
            HINTS ${AIDL_INDICATOR_LIBRARY_HINTS})
        if (AIDL_INDICATOR_LIBRARY)
            target_link_libraries(${PLUGIN_IMPLEMENTATION} PRIVATE ${AIDL_INDICATOR_LIBRARY})
        else()
            message(FATAL_ERROR
                "Could not find the AIDL Indicator library for SDK version ${AIDL_INDICATOR_VERSION}")
        endif()
    endif()
else()
    message(FATAL_ERROR "Could not find AIDL Indicator headers - AIDL backend may fail to build")
endif()

target_link_libraries(${PLUGIN_IMPLEMENTATION} PRIVATE ${NAMESPACE}::${NAMESPACE}Helpers)
target_link_libraries(${PLUGIN_IMPLEMENTATION} PRIVATE ${NAMESPACE}Plugins::${NAMESPACE}Plugins -lpthread)

#target_link_libraries(${MODULE_NAME} PRIVATE ${NAMESPACE}Plugins::${NAMESPACE}Plugins)

install(TARGETS ${PLUGIN_IMPLEMENTATION}
        DESTINATION lib/${STORAGE_DIRECTORY}/plugins)

write_config(${PLUGIN_NAME})

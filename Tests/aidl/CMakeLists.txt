set(AIDL_TEST_HEADERS "${CMAKE_CURRENT_BINARY_DIR}/headers")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/../generate_aidl_stub_headers.sh"
    "${CMAKE_CURRENT_SOURCE_DIR}/IndicatorMock.h"
    "${CMAKE_CURRENT_SOURCE_DIR}/IIndicator.h"
    "${CMAKE_CURRENT_SOURCE_DIR}/IIndicatorManager.h")
execute_process(
    COMMAND sh "${CMAKE_CURRENT_SOURCE_DIR}/../generate_aidl_stub_headers.sh" "${AIDL_TEST_HEADERS}"
    RESULT_VARIABLE AIDL_STUB_RESULT)
if(NOT AIDL_STUB_RESULT EQUAL 0)
    message(FATAL_ERROR "Failed to generate AIDL test headers")
endif()

add_library(LEDControlAidlMock SHARED IndicatorMock.cpp)
set_target_properties(LEDControlAidlMock PROPERTIES
    CXX_STANDARD 14 CXX_STANDARD_REQUIRED YES)
target_include_directories(LEDControlAidlMock PUBLIC "${AIDL_TEST_HEADERS}")
target_link_libraries(LEDControlAidlMock PRIVATE pthread)
install(TARGETS LEDControlAidlMock DESTINATION lib)

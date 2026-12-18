cmake_minimum_required(VERSION 3.22.1)
project(zelo_native LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_C_STANDARD 11)

file(GLOB LUA_SOURCES CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/third_party/lua/*.c")

add_library(lua54 STATIC ${LUA_SOURCES})
target_include_directories(lua54 PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/third_party/lua")
target_compile_definitions(lua54 PRIVATE LUA_USE_POSIX)
target_compile_options(lua54 PRIVATE -O2)

add_library(zelo_native SHARED
    jni_bridge.cpp
    lua/LuaStateController.cpp
    renderer/GlRenderer.cpp
)

target_include_directories(zelo_native PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}"
    "${CMAKE_CURRENT_SOURCE_DIR}/third_party/lua"
    "${CMAKE_CURRENT_SOURCE_DIR}/third_party/cgltf"
    "${CMAKE_CURRENT_SOURCE_DIR}/third_party/stb"
)

target_compile_options(zelo_native PRIVATE
    $<$<CONFIG:Release>:-O3 -flto>
    -Wall -Wextra -Wno-unused-parameter
)

find_library(GLES3_LIB GLESv3)
find_library(ANDROID_LIB android)
find_library(LOG_LIB log)

target_link_libraries(zelo_native PRIVATE
    lua54
    ${GLES3_LIB}
    ${ANDROID_LIB}
    ${LOG_LIB}
)

cmake_minimum_required(VERSION 3.16)

project(Bloom C)

set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)

find_package(microxrcedds_client REQUIRED)

add_executable(bloom_runtime_smoke
    tests/runtime_smoke.c
    bloom/runtime/bloom_runtime.c
    bloom/runtime/bloom_transport_udp.c
    generated/wheel/Wheel.c
)

target_include_directories(bloom_runtime_smoke PRIVATE
    bloom/runtime
    generated/wheel
)

target_link_libraries(bloom_runtime_smoke
    microxrcedds_client
)
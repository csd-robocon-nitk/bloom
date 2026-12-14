#!/bin/bash

cd ~/projects/bloom || exit 1

source /opt/ros/humble/setup.bash
source ~/projects/ros2_ws/install/setup.bash

echo "=== Starting ROS 2 subscriber ==="
timeout 12s ros2 topic echo /wheel bloom_interfaces/msg/Wheel \
    > /tmp/bloom_ros_echo.log 2>&1 &
ECHO_PID=$!

sleep 2

echo "=== Starting Bloom runtime ==="
timeout 10s stdbuf -oL ./build/bloom_runtime_smoke \
    > /tmp/bloom_runtime.log 2>&1 &
BLOOM_PID=$!

sleep 3

echo "=== Publishing from ROS 2 ==="
timeout 6s ros2 topic pub /wheel bloom_interfaces/msg/Wheel \
    "{velocity: 9.9, steering_angle: 0.8, motor_enabled: false}" -r 2 \
    > /tmp/bloom_ros_pub.log 2>&1 &
PUB_PID=$!

wait $PUB_PID || true
wait $BLOOM_PID || true
wait $ECHO_PID || true

echo
echo "========== BLOOM RUNTIME OUTPUT =========="
cat /tmp/bloom_runtime.log

echo
echo "========== ROS 2 ECHO OUTPUT =========="
cat /tmp/bloom_ros_echo.log

echo
echo "========== TEST RESULTS =========="

if grep -q "velocity=9.90" /tmp/bloom_runtime.log; then
    echo "PASS: ROS 2 -> Bloom"
else
    echo "FAIL: ROS 2 -> Bloom"
fi

if grep -q "velocity: 2.5" /tmp/bloom_ros_echo.log; then
    echo "PASS: Bloom -> ROS 2"
else
    echo "FAIL: Bloom -> ROS 2"
fi
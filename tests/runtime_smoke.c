#include <stdio.h>
#include <unistd.h>

#include "Wheel.h"
#include "bloom_runtime.h"

static bool serialize_wheel(
    ucdrBuffer *buffer,
    const void *message
)
{
    return Wheel_serialize_topic(buffer, (const Wheel *)message);
}

static void on_wheel(
    uxrSession *session,
    uxrObjectId object_id,
    uint16_t request_id,
    uxrStreamId stream_id,
    struct ucdrBuffer *ub,
    uint16_t length,
    void *args
)
{
    (void)session;
    (void)object_id;
    (void)request_id;
    (void)stream_id;
    (void)length;
    (void)args;

    Wheel wheel;

    if (Wheel_deserialize_topic(ub, &wheel))
    {
        printf(
            "[Test] Received Wheel: velocity=%.2f, steering=%.2f, motor=%d\n",
            wheel.velocity,
            wheel.steering_angle,
            wheel.motor_enabled
        );
    }
}

int main(void)
{
    BloomRuntime runtime;

    if (!bloom_init(&runtime, "127.0.0.1", 8888, 0xAAAA))
        return 1;

    bloom_set_topic_callback(&runtime, on_wheel, NULL);

    if (!bloom_create_participant(&runtime, "bloom_participant"))
        goto cleanup;

    if (!bloom_create_topic(&runtime, "WheelTopic", "Wheel"))
        goto cleanup;

    if (!bloom_create_publisher(&runtime))
        goto cleanup;

    if (!bloom_create_datawriter(&runtime, "WheelTopic", "Wheel"))
        goto cleanup;

    if (!bloom_create_subscriber(&runtime))
        goto cleanup;

    if (!bloom_create_datareader(&runtime, "WheelTopic", "Wheel"))
        goto cleanup;

    if (!bloom_request_data(&runtime))
        goto cleanup;

    Wheel wheel = {
        .velocity = 2.5f,
        .steering_angle = 0.4f,
        .motor_enabled = true
    };

    uint32_t size = Wheel_size_of_topic(&wheel, 0);

    if (!bloom_publish(&runtime, &wheel, size, serialize_wheel))
    {
        printf("[Test] Wheel publishing failed\n");
        goto cleanup;
    }

    printf("[Test] Wheel message published\n");

    printf("[Test] Bloom runtime running...\n");

    while (1)
     bloom_spin(&runtime, 1000);

cleanup:
    bloom_shutdown(&runtime);
    return 0;
}
#define BLOOM_STREAM_HISTORY 8
#define BLOOM_BUFFER_SIZE \
    (UXR_CONFIG_UDP_TRANSPORT_MTU * BLOOM_STREAM_HISTORY)
#ifndef BLOOM_RUNTIME_H
#define BLOOM_RUNTIME_H


#include <stdbool.h>
#include <stdint.h>
#include <ucdr/microcdr.h>
#include <uxr/client/client.h>

#include "bloom_transport.h"

typedef struct
{
    BloomTransport transport;
    uxrSession session;
    bool session_created;
    uint8_t output_reliable_stream_buffer[BLOOM_BUFFER_SIZE];
    uint8_t input_reliable_stream_buffer[BLOOM_BUFFER_SIZE];
    uxrStreamId reliable_out;
    uxrObjectId participant_id;
    uxrObjectId publisher_id;
uxrObjectId datawriter_id;
uxrObjectId subscriber_id;
uxrObjectId datareader_id;

bool subscriber_created;
bool datareader_created;
uxrStreamId reliable_in;
bool publisher_created;
bool datawriter_created;
} BloomRuntime;
typedef bool (*BloomSerializer)(
    ucdrBuffer *buffer,
    const void *message
);
bool bloom_init(
    BloomRuntime *runtime,
    const char *agent_ip,
    uint16_t agent_port,
    uint32_t client_key
);
bool bloom_create_topic(
    BloomRuntime *runtime,
    const char *topic_name,
    const char *data_type
);
void bloom_spin(BloomRuntime *runtime, int timeout_ms);

void bloom_shutdown(BloomRuntime *runtime);
bool bloom_create_participant(
    BloomRuntime *runtime,
    const char *participant_name
);
bool bloom_create_publisher(BloomRuntime *runtime);

bool bloom_create_datawriter(
    BloomRuntime *runtime,
    const char *topic_name,
    const char *data_type
);
bool bloom_publish(
    BloomRuntime *runtime,
    const void *message,
    uint32_t message_size,
    BloomSerializer serializer
);
bool bloom_create_subscriber(BloomRuntime *runtime);

bool bloom_create_datareader(
    BloomRuntime *runtime,
    const char *topic_name,
    const char *data_type
);

bool bloom_request_data(BloomRuntime *runtime);
void bloom_set_topic_callback(
    BloomRuntime *runtime,
    uxrOnTopicFunc callback,
    void *args
);
#endif
#include "bloom_runtime.h"

#include <stdio.h>
#include <string.h>

bool bloom_init(
    BloomRuntime *runtime,
    const char *agent_ip,
    uint16_t agent_port,
    uint32_t client_key
)
{
    if (runtime == NULL)
        return false;

    memset(runtime, 0, sizeof(BloomRuntime));

    if (!bloom_transport_open(
            &runtime->transport,
            agent_ip,
            agent_port))
    {
        printf("[Bloom] UDP transport initialization failed\n");
        return false;
    }

    uxr_init_session(
        &runtime->session,
        &runtime->transport.transport.comm,
        client_key
    );

    runtime->session_created = uxr_create_session(&runtime->session);
    
    if (!runtime->session_created)
    {
        printf("[Bloom] XRCE session creation failed\n");
        bloom_transport_close(&runtime->transport);
        return false;
    }
    runtime->reliable_out = uxr_create_output_reliable_stream(
    &runtime->session,
    runtime->output_reliable_stream_buffer,
    BLOOM_BUFFER_SIZE,
    BLOOM_STREAM_HISTORY
);

runtime->reliable_in = uxr_create_input_reliable_stream(
    &runtime->session,
    runtime->input_reliable_stream_buffer,
    BLOOM_BUFFER_SIZE,
    BLOOM_STREAM_HISTORY
);
    printf("[Bloom] XRCE session established\n");

    return true;
}

void bloom_spin(BloomRuntime *runtime, int timeout_ms)
{
    if (runtime == NULL || !runtime->session_created)
        return;

    uxr_run_session_time(&runtime->session, timeout_ms);
}

void bloom_shutdown(BloomRuntime *runtime)
{
    if (runtime == NULL)
        return;

    if (runtime->session_created)
    {
        uxr_delete_session(&runtime->session);
        runtime->session_created = false;
    }

    bloom_transport_close(&runtime->transport);

    printf("[Bloom] Runtime stopped\n");
}
bool bloom_create_participant(
    BloomRuntime *runtime,
    const char *participant_name
)
{
    if (runtime == NULL || !runtime->session_created)
        return false;

    runtime->participant_id = uxr_object_id(0x01, UXR_PARTICIPANT_ID);

    char participant_xml[256];

    snprintf(
        participant_xml,
        sizeof(participant_xml),
        "<dds><participant><rtps><name>%s</name></rtps></participant></dds>",
        participant_name
    );

    uint16_t request = uxr_buffer_create_participant_xml(
        &runtime->session,
        runtime->reliable_out,
        runtime->participant_id,
        0,
        participant_xml,
        UXR_REPLACE
    );

    uint8_t status = 0;

    if (!uxr_run_session_until_all_status(
        &runtime->session, 1000, &request, &status, 1))
    {
        printf("[Bloom] Participant creation failed: %u\n", status);
        return false;
    }

    printf("[Bloom] Participant created: %s\n", participant_name);
    return true;
}
bool bloom_create_topic(
    BloomRuntime *runtime,
    const char *topic_name,
    const char *data_type
)
{
    if (runtime == NULL || !runtime->session_created)
        return false;

    uxrObjectId topic_id = uxr_object_id(0x01, UXR_TOPIC_ID);

    char topic_xml[256];

    snprintf(
        topic_xml,
        sizeof(topic_xml),
        "<dds><topic><name>%s</name><dataType>%s</dataType></topic></dds>",
        topic_name,
        data_type
    );

    uint16_t request = uxr_buffer_create_topic_xml(
        &runtime->session,
        runtime->reliable_out,
        topic_id,
        runtime->participant_id,
        topic_xml,
        UXR_REPLACE
    );

    uint8_t status = 0;

    if (!uxr_run_session_until_all_status(
        &runtime->session, 1000, &request, &status, 1))
    {
        printf("[Bloom] Topic creation failed: %u\n", status);
        return false;
    }

    printf("[Bloom] Topic created: %s\n", topic_name);
    return true;
}
bool bloom_create_publisher(BloomRuntime *runtime)
{
    if (runtime == NULL || !runtime->session_created)
        return false;

    runtime->publisher_id = uxr_object_id(0x01, UXR_PUBLISHER_ID);

    const char *publisher_xml = "";

    uint16_t request = uxr_buffer_create_publisher_xml(
        &runtime->session,
        runtime->reliable_out,
        runtime->publisher_id,
        runtime->participant_id,
        publisher_xml,
        UXR_REPLACE
    );

    uint8_t status = 0;

    if (!uxr_run_session_until_all_status(
        &runtime->session, 1000, &request, &status, 1))
    {
        printf("[Bloom] Publisher creation failed: %u\n", status);
        return false;
    }

    runtime->publisher_created = true;

    printf("[Bloom] Publisher created\n");
    return true;
}
bool bloom_create_datawriter(
    BloomRuntime *runtime,
    const char *topic_name,
    const char *data_type
)
{
    if (runtime == NULL ||
        !runtime->session_created ||
        !runtime->publisher_created ||
        topic_name == NULL ||
        data_type == NULL)
        return false;

    runtime->datawriter_id = uxr_object_id(0x01, UXR_DATAWRITER_ID);

    char datawriter_xml[512];

    snprintf(
        datawriter_xml,
        sizeof(datawriter_xml),
        "<dds><data_writer><topic>"
        "<kind>NO_KEY</kind>"
        "<name>%s</name>"
        "<dataType>%s</dataType>"
        "</topic></data_writer></dds>",
        topic_name,
        data_type
    );

    uint16_t request = uxr_buffer_create_datawriter_xml(
        &runtime->session,
        runtime->reliable_out,
        runtime->datawriter_id,
        runtime->publisher_id,
        datawriter_xml,
        UXR_REPLACE
    );

    uint8_t status = 0;

    if (!uxr_run_session_until_all_status(
        &runtime->session, 1000, &request, &status, 1))
    {
        printf("[Bloom] DataWriter creation failed: %u\n", status);
        return false;
    }

    runtime->datawriter_created = true;

    printf("[Bloom] DataWriter created for: %s\n", topic_name);
    return true;
}
bool bloom_publish(
    BloomRuntime *runtime,
    const void *message,
    uint32_t message_size,
    BloomSerializer serializer
)
{
    if (runtime == NULL ||
        !runtime->session_created ||
        !runtime->datawriter_created ||
        message == NULL ||
        serializer == NULL ||
        message_size == 0)
        return false;

    ucdrBuffer buffer;

    if (!uxr_prepare_output_stream(
        &runtime->session,
        runtime->reliable_out,
        runtime->datawriter_id,
        &buffer,
        message_size
    ))
        return false;

    if (!serializer(&buffer, message))
        return false;

    return uxr_run_session_time(&runtime->session, 1000);
}
bool bloom_create_subscriber(BloomRuntime *runtime)
{
    if (runtime == NULL || !runtime->session_created)
        return false;

    runtime->subscriber_id = uxr_object_id(0x01, UXR_SUBSCRIBER_ID);

    uint16_t request = uxr_buffer_create_subscriber_xml(
        &runtime->session,
        runtime->reliable_out,
        runtime->subscriber_id,
        runtime->participant_id,
        "",
        UXR_REPLACE
    );

    uint8_t status = 0;

    if (!uxr_run_session_until_all_status(
        &runtime->session, 1000, &request, &status, 1))
    {
        printf("[Bloom] Subscriber creation failed: %u\n", status);
        return false;
    }

    runtime->subscriber_created = true;

    printf("[Bloom] Subscriber created\n");
    return true;
}
bool bloom_create_datareader(
    BloomRuntime *runtime,
    const char *topic_name,
    const char *data_type
)
{
    if (runtime == NULL ||
        !runtime->session_created ||
        !runtime->subscriber_created ||
        topic_name == NULL ||
        data_type == NULL)
        return false;

    runtime->datareader_id = uxr_object_id(0x01, UXR_DATAREADER_ID);

    char xml[512];

    snprintf(
        xml,
        sizeof(xml),
        "<dds><data_reader><topic>"
        "<kind>NO_KEY</kind>"
        "<name>%s</name>"
        "<dataType>%s</dataType>"
        "</topic></data_reader></dds>",
        topic_name,
        data_type
    );

    uint16_t request = uxr_buffer_create_datareader_xml(
        &runtime->session,
        runtime->reliable_out,
        runtime->datareader_id,
        runtime->subscriber_id,
        xml,
        UXR_REPLACE
    );

    uint8_t status = 0;

    if (!uxr_run_session_until_all_status(
        &runtime->session, 1000, &request, &status, 1))
    {
        printf("[Bloom] DataReader creation failed: %u\n", status);
        return false;
    }

    runtime->datareader_created = true;

    printf("[Bloom] DataReader created for: %s\n", topic_name);
    return true;
}
bool bloom_request_data(BloomRuntime *runtime)
{
    if (runtime == NULL ||
        !runtime->session_created ||
        !runtime->datareader_created)
        return false;

    uxrDeliveryControl control = {0};
    control.max_samples = UXR_MAX_SAMPLES_UNLIMITED;

    uint16_t request = uxr_buffer_request_data(
        &runtime->session,
        runtime->reliable_out,
        runtime->datareader_id,
        runtime->reliable_in,
        &control
    );

    return request != UXR_INVALID_REQUEST_ID;
}
void bloom_set_topic_callback(
    BloomRuntime *runtime,
    uxrOnTopicFunc callback,
    void *args
)
{
    if (runtime != NULL && runtime->session_created)
        uxr_set_topic_callback(&runtime->session, callback, args);
}
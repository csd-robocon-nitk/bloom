#include "bloom_transport.h"

#include "bloom_transport.h"
#include <stdio.h>

bool bloom_transport_open(
    BloomTransport *transport,
    const char *agent_ip,
    uint16_t agent_port
)
{
    if (transport == NULL || agent_ip == NULL)
        return false;

    char port[6];
    snprintf(port, sizeof(port), "%u", agent_port);

    transport->initialized = uxr_init_udp_transport(
        &transport->transport,
        UXR_IPv4,
        agent_ip,
        port
    );

    return transport->initialized;
}

void bloom_transport_close(BloomTransport *transport)
{
    if (transport != NULL && transport->initialized)
    {
        uxr_close_udp_transport(&transport->transport);
        transport->initialized = false;
    }
}
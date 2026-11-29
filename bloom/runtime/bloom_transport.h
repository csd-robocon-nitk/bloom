#ifndef BLOOM_TRANSPORT_H
#define BLOOM_TRANSPORT_H

#include <stdbool.h>
#include <stdint.h>

#include <uxr/client/profile/transport/ip/udp/udp_transport.h>

typedef struct
{
    uxrUDPTransport transport;
    bool initialized;
} BloomTransport;

bool bloom_transport_open(
    BloomTransport *transport,
    const char *agent_ip,
    uint16_t agent_port
);

void bloom_transport_close(BloomTransport *transport);

#endif
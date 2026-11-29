# Bloom

**Configuration-driven C middleware and firmware generator for connecting microcontrollers to ROS 2 over Micro XRCE-DDS.**

Bloom turns ROS 2 `.msg` definitions and a YAML node description into C structs, CDR serialization, and MCU application scaffolding, so you do not write DDS communication code by hand.

> **Status: active development.** The C runtime and the Micro XRCE-DDS Client-to-Agent loop work. ROS 2 graph interoperability (IDL module namespacing) and ESP32 target builds are in progress. See [Status and limitations](#status-and-limitations).

---

## The problem

Getting a microcontroller to publish a ROS 2 message today means writing the transport, session, and DDS entity plumbing yourself, then keeping it in sync with your `.msg` files.

**Without Bloom:** an abridged view of what the application has to own with the raw Micro XRCE-DDS Client API:

```c
uxrUDPTransport transport;
uxr_init_udp_transport(&transport, UXR_IPv4, agent_ip, "8888");

uxrSession session;
uxr_init_session(&session, &transport.comm, client_key);
uxr_create_session(&session);

uxrStreamId out = uxr_create_output_reliable_stream(&session, out_buf, sizeof(out_buf), history);
uxrStreamId in  = uxr_create_input_reliable_stream(&session, in_buf,  sizeof(in_buf),  history);

/* participant -> topic -> publisher -> datawriter
   subscriber  -> datareader -> data request -> callback
   each request tracked and awaited via uxr_run_session_until_all_status() */

/* hand-maintained struct + serialization that must match the .msg */
```

**With Bloom:** the interface and the intent are declared, and the rest is generated.

```text
Wheel.msg  +  bloom.yaml   ──▶   Wheel.h / Wheel.c  +  MCU application  +  bloom_runtime
```

Three recurring costs this removes:

| Pain point | How Bloom addresses it |
|---|---|
| Boilerplate for session, streams, and DDS entities is repeated per project | A reusable C runtime owns the lifecycle; generated code only declares what to publish and subscribe |
| MCU message structs and CDR code drift from the ROS 2 `.msg` | `.msg` is the single source of truth; structs and serialization are regenerated from it |
| Serialization is easy to get subtly wrong | Serialization comes from upstream Micro XRCE-DDS-Gen; Bloom does not reimplement CDR or XRCE |

Intended users: robotics developers who want sensors, actuators, or controllers on an MCU to appear as ROS 2 topics without becoming DDS experts.

---

## Workflow

### 1. Define the interface

`examples/wheel_controller/interfaces/Wheel.msg`

```text
float32 velocity
float32 steering_angle
bool motor_enabled
```

### 2. Configure the node

`config/bloom.yaml`

```yaml
node:
  name: wheel_controller
  domain_id: 0

transport:
  type: udp4
  agent_ip: 127.0.0.1
  agent_port: "8888"

interfaces:
  - examples/wheel_controller/interfaces/Wheel.msg

publishers:
  - topic: WheelTopic
    msg: Wheel

subscribers:
  - topic: WheelCmdTopic
    msg: Wheel
```

### 3. Generate

```bash
python3 cli/main.py --config config/bloom.yaml
```

```text
Wheel.msg ──▶ Wheel.idl ──▶ Wheel.h / Wheel.c ──▶ MCU application + Bloom C runtime
```

### 4. Use the runtime API

```c
#include "bloom_runtime.h"
#include "Wheel.h"

Wheel wheel_msg = {
    .velocity = 2.5f,
    .steering_angle = 0.4f,
    .motor_enabled = true
};

uint8_t buffer[Wheel_max_cdr_typesize];
ucdrBuffer ub;
ucdr_init_buffer(&ub, buffer, sizeof(buffer));
Wheel_serialize_topic(&ub, &wheel_msg);

bloom_publish(&session, datawriter_id, stream_id, buffer, ucdr_buffer_length(&ub));
```

---

## Architecture

```mermaid
flowchart TD
    A[ROS 2 .msg files] --> B[Bloom Python CLI]
    C[bloom.yaml] --> B
    B --> D[.msg to IDL converter]
    D --> E[Micro XRCE-DDS-Gen]
    E --> F[C structs and CDR serialization]
    B --> G[Bloom code generator]
    F --> H[Generated MCU application]
    G --> H
    H --> I[Bloom C runtime]
    I --> J[Micro XRCE-DDS Client]
    J -- UDP --> K[Micro XRCE-DDS Agent]
    K --> L[DDS]
    L --> M[ROS 2]

    subgraph Host build time
      B
      D
      E
      G
    end
    subgraph Microcontroller target
      H
      I
      J
    end
    subgraph Host runtime
      K
      L
      M
    end
```

### Client and Agent

| | XRCE Client | XRCE Agent |
|---|---|---|
| Runs on | The microcontroller | The host (PC or SBC) |
| Role | Lightweight XRCE endpoint; speaks the XRCE protocol to the Agent | Creates the corresponding DDS entities and bridges them into the DDS network |
| In Bloom | Linked into the generated firmware | Used unmodified from upstream |

The MCU never speaks DDS directly. The Agent acts as its proxy on the DDS side.

### Design principles

- **Single source of truth.** ROS 2 `.msg` definitions drive type generation on host and MCU.
- **Decoupled runtime.** `bloom_runtime` has no compile-time dependency on generated message types. Serialized buffers are passed in from application code.
- **Transport abstraction.** Transport setup sits behind `bloom_transport.h`. IPv4 UDP is implemented; UART/serial is planned.
- **Upstream reuse.** Uses eProsima's Micro-XRCE-DDS-Client, -Agent, and -Gen as-is.

---

## Repository structure

```text
bloom/
├── config/
│   └── bloom.yaml               # Example node and transport configuration
├── cli/
│   └── main.py                  # CLI entry point
├── bloom/
│   ├── parser/                  # YAML config and .msg parsers
│   ├── interfaces/              # ROS type mapping and .msg-to-IDL translation
│   ├── generator/               # C application, publisher, and subscriber emitters
│   ├── build/                   # CMake and PlatformIO build file generators
│   └── runtime/                 # bloom_runtime.{c,h}, bloom_transport*
├── dependencies/
│   ├── xrce_gen/                # Micro-XRCE-DDS-Gen
│   ├── xrce_client/             # Micro-XRCE-DDS-Client
│   └── xrce_agent/              # Micro-XRCE-DDS-Agent
├── examples/
│   └── wheel_controller/        # Reference Wheel.msg
└── tests/
    └── runtime_smoke.c          # Client <-> Agent publish/subscribe smoke test
```

---

## Prerequisites

| Component | Version | Notes |
|---|---|---|
| OS | Ubuntu 22.04 LTS | Primary development environment |
| Python | 3.10+ | CLI and code generation |
| CMake / GCC | 3.16+ / 11+ | Host build of runtime and smoke test |
| Java | OpenJDK 11+ | Runs Micro-XRCE-DDS-Gen |
| XRCE Client | v3.0.2 | System-wide install or from `dependencies/` |
| XRCE Agent | v2.4.2 for ROS 2 Humble | See below |
| ROS 2 (optional) | Humble, `rmw_fastrtps_cpp` | Fast DDS 2.6.12, Fast CDR 1.0.29; only needed for graph testing |
| pytest (optional) | | Python tests |

### Agent version for ROS 2 Humble

Humble ships Fast DDS 2.6.x. Upstream Agent `main` (3.x) targets Fast DDS 3.x and will not link against Humble's system libraries. Build the v2.4.2 worktree against the system packages:

```bash
cd dependencies/xrce_agent/Micro-XRCE-DDS-Agent-humble
cmake -S . -B build \
    -DCMAKE_PREFIX_PATH=/opt/ros/humble \
    -DUAGENT_USE_SYSTEM_FASTDDS=ON \
    -DUAGENT_USE_SYSTEM_FASTCDR=ON
cmake --build build
```

---

## Build and run

**Install tooling**

```bash
git clone --recursive <repo-url> bloom
cd bloom
pip install -e .
```

**Build the runtime and smoke test** (Micro-XRCE-DDS-Client installed to `/usr/local`, or pass `-DCMAKE_PREFIX_PATH`)

```bash
cmake -S . -B build
cmake --build build
```

**Run the smoke test**

Terminal 1, Agent:

```bash
./dependencies/xrce_agent/Micro-XRCE-DDS-Agent-humble/build/MicroXRCEAgent udp4 -p 8888
```

Terminal 2, test:

```bash
./build/bloom_runtime_smoke
```

Expected output:

```text
[Bloom] XRCE session established
[Bloom] Participant created: bloom_participant
[Bloom] Topic created: WheelTopic
[Bloom] Publisher created
[Bloom] DataWriter created for: WheelTopic
[Bloom] Subscriber created
[Bloom] DataReader created for: WheelTopic
[Test] Received Wheel: velocity=2.50, steering=0.40, motor=1
[Test] Wheel message published
```

This verifies session establishment, entity creation, and a publish/subscribe round trip through the Agent. It does **not** verify visibility from a ROS 2 node.

**Standalone IDL-to-C generation**

```bash
dependencies/xrce_gen/Micro-XRCE-DDS-Gen/scripts/microxrceddsgen \
    -d /tmp/wheel_test generated/wheel/Wheel.idl
```

---

## Configuration reference

Fields used by `config/bloom.yaml`:

| Key | Example | Meaning |
|---|---|---|
| `node.name` | `wheel_controller` | Node name |
| `node.domain_id` | `0` | DDS domain ID |
| `transport.type` | `udp4` | Transport; only IPv4 UDP is implemented |
| `transport.agent_ip` | `127.0.0.1` | Agent address |
| `transport.agent_port` | `"8888"` | Agent port, a string because the Client API takes a string |
| `interfaces` | list of `.msg` paths | Interfaces to convert and generate |
| `publishers[].topic` / `.msg` | `WheelTopic` / `Wheel` | Topic the MCU publishes and its message type |
| `subscribers[].topic` / `.msg` | `WheelCmdTopic` / `Wheel` | Topic the MCU subscribes to and its message type |

---

## Runtime C API

| Stage | Function | Responsibility |
|---|---|---|
| Init | `bloom_init()` | UDP transport (`uxr_init_udp_transport`), XRCE session, reliable streams |
| Entities | `bloom_create_participant()`, `bloom_create_topic()`, `bloom_create_publisher()`, `bloom_create_datawriter()`, `bloom_create_subscriber()`, `bloom_create_datareader()` | Create DDS entities on the Agent via XRCE create requests |
| Subscribe | `bloom_request_data()`, `bloom_set_topic_callback()` | Request data from the Agent and bind a deserialization callback |
| Publish | `bloom_publish()` | Write a CDR-serialized payload to an XRCE stream |
| Run | `bloom_spin()` | Poll the session for incoming data and handle keep-alive |
| Teardown | `bloom_shutdown()` | Delete session state and close the transport |

---

## Status and limitations

| Area | State |
|---|---|
| `.msg` parsing and primitive type mapping (`bool`, `int8`-`int64`, `uint8`-`uint64`, `float32`, `float64`) | Implemented |
| `.msg` to IDL to C via Micro-XRCE-DDS-Gen | Implemented |
| C runtime over IPv4 UDP | Implemented; verified by `runtime_smoke.c` |
| ROS 2 graph interoperability | Not working yet |
| Arrays, strings, nested messages | Not mapped yet |
| ESP32 firmware generation | Planned |

**IDL module namespacing (blocks ROS 2 interop).** ROS 2 generates nested modules, for example `bloom_interfaces::msg::Wheel`. Bloom currently emits a flat `struct Wheel`, so a native ROS 2 node such as `ros2 topic echo` cannot match the type. Namespace generation is being implemented.

**Host-only validation.** Generated code is currently validated on a POSIX/Linux host. ESP-IDF and PlatformIO emitters, and FreeRTOS task wrappers for ESP32, are next.

---

## Roadmap

- [x] `.msg` parser and primitive type mapping
- [x] `.msg` to IDL to C generation pipeline
- [x] Core C runtime over IPv4 UDP
- [ ] ROS 2-compliant IDL module namespacing (`<pkg>::msg::<Type>`)
- [ ] End-to-end `ros2 topic pub/echo` verification against Agent v2.4.2
- [ ] Arrays, strings, and nested `.msg` dependencies
- [ ] ESP32 firmware generation (ESP-IDF / PlatformIO)
- [ ] End-to-end simulator testing

---

## Contributing

Particularly useful: IDL type-compatibility testing, transport backends (UART/serial), ESP-IDF integration.

- **Boundaries.** Keep `bloom/runtime/` independent of generated application headers, and `bloom/generator/` independent of transport-specific C code.
- **Testing.** Run `pytest` for parser/generator changes. For changes under `bloom/runtime/`, also run `./build/bloom_runtime_smoke` against a live Agent.
- **Bug reports.** Include OS, ROS 2 distribution, Micro XRCE-DDS Client/Agent versions or commits, and full terminal output.

---

## License

See the `LICENSE` file. <!-- TODO: state the license name once confirmed -->

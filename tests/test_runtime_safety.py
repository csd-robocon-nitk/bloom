from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RUNTIME_H = REPO_ROOT / "bloom/runtime/bloom_runtime.h"
RUNTIME_C = REPO_ROOT / "bloom/runtime/bloom_runtime.c"
TRANSPORT_UDP_C = REPO_ROOT / "bloom/runtime/bloom_transport_udp.c"


def test_runtime_header_guard_wraps_all_macros_and_includes_client_first():
    content = RUNTIME_H.read_text(encoding="utf-8")
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    assert lines[0] == "#ifndef BLOOM_RUNTIME_H"
    assert lines[1] == "#define BLOOM_RUNTIME_H"
    assert content.index("#include <uxr/client/client.h>") < content.index("#define BLOOM_BUFFER_SIZE")


def test_bloom_publish_checks_prepare_output_stream_return():
    source = RUNTIME_C.read_text(encoding="utf-8")
    publish_body = source.split("bool bloom_publish(", 1)[1].split("bool bloom_create_subscriber(", 1)[0]
    assert "if (!uxr_prepare_output_stream(" in publish_body


def test_transport_udp_has_no_duplicate_include():
    source = TRANSPORT_UDP_C.read_text(encoding="utf-8")
    assert source.count('#include "bloom_transport.h"') == 1

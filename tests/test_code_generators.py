from pathlib import Path
import shutil
import subprocess

import pytest

from bloom.generator.idl_generator import (
    collect_message_names,
    generate_interfaces,
    resolve_interfaces_dir,
)
from bloom.generator.main_generator import generate_main, render_main_c
from bloom.generator.publisher_generator import generate_publisher, render_publisher_c
from bloom.generator.subscriber_generator import generate_subscriber, render_subscriber_c
from bloom.parser.yaml_parser import TopicConfig, parse_bloom_config

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_YAML = REPO_ROOT / "examples/wheel_controller/bloom.yaml"
EXAMPLE_DIR = EXAMPLE_YAML.parent
REFERENCE_WHEEL_IDL = REPO_ROOT / "generated/wheel/Wheel.idl"
REFERENCE_WHEEL_H = REPO_ROOT / "generated/wheel/Wheel.h"


def test_collect_message_names_deduplicates_preserving_order():
    cfg = parse_bloom_config(EXAMPLE_YAML)
    cfg.publishers.append(TopicConfig(topic="/wheel_aux", msg="Wheel"))
    cfg.subscribers.append(TopicConfig(topic="/odom", msg="Odometry"))
    cfg.subscribers.append(TopicConfig(topic="/wheel_cmd", msg="Wheel"))

    assert collect_message_names(cfg) == ["Wheel", "Odometry"]


def test_generate_interfaces_writes_idl_for_wheel_example(tmp_path):
    cfg = parse_bloom_config(EXAMPLE_YAML)
    iface_dir = resolve_interfaces_dir(cfg, EXAMPLE_DIR)

    written = generate_interfaces(cfg, iface_dir, tmp_path, run_xrce_gen=False)

    assert written == [tmp_path / "Wheel.idl"]
    assert (tmp_path / "Wheel.idl").read_text(encoding="utf-8").strip() == REFERENCE_WHEEL_IDL.read_text(
        encoding="utf-8"
    ).strip()


def test_generate_interfaces_missing_msg_raises(tmp_path):
    cfg = parse_bloom_config(EXAMPLE_YAML)
    cfg.publishers.append(TopicConfig(topic="/missing", msg="DoesNotExist"))

    with pytest.raises(FileNotFoundError, match="DoesNotExist.msg"):
        generate_interfaces(cfg, EXAMPLE_DIR / "interfaces", tmp_path, run_xrce_gen=False)


def test_generate_publisher_renders_valid_c(tmp_path):
    cfg = parse_bloom_config(EXAMPLE_YAML)

    out_path = generate_publisher(cfg, tmp_path)
    content = out_path.read_text(encoding="utf-8")

    assert out_path == tmp_path / "publisher.c"
    assert '#include "Wheel.h"' in content
    assert "bloom_publish_wheel" in content
    assert "bloom_publishers_init" in content
    assert '"rt/wheel"' in content
    assert '"bloom_interfaces::msg::dds_::Wheel_"' in content


def test_generate_publisher_empty_is_noop():
    cfg = parse_bloom_config(EXAMPLE_YAML)
    cfg.publishers.clear()

    content = render_publisher_c(cfg)
    assert "bloom_publishers_init(BloomRuntime *runtime)" in content
    assert "bloom_create_publisher" not in content


def test_generate_subscriber_renders_callback_and_init(tmp_path):
    cfg = parse_bloom_config(EXAMPLE_YAML)
    cfg.subscribers.append(TopicConfig(topic="/wheel_cmd", msg="Wheel"))

    out_path = generate_subscriber(cfg, tmp_path)
    content = out_path.read_text(encoding="utf-8")

    assert out_path == tmp_path / "subscriber.c"
    assert '#include "Wheel.h"' in content
    assert "bloom_set_wheel_cmd_callback" in content
    assert "bloom_topic_callback" in content
    assert "bloom_subscribers_init" in content
    assert '"rt/wheel_cmd"' in content
    assert "bloom_create_datareader" in content
    assert "bloom_request_data" in content


def test_generate_subscriber_empty_is_noop():
    cfg = parse_bloom_config(EXAMPLE_YAML)

    content = render_subscriber_c(cfg)
    assert "bloom_subscribers_init(BloomRuntime *runtime)" in content
    assert "bloom_create_subscriber" not in content


def test_generate_main_espidf_and_non_espidf(tmp_path):
    cfg = parse_bloom_config(EXAMPLE_YAML)

    out_path = generate_main(cfg, tmp_path)
    espidf_content = out_path.read_text(encoding="utf-8")
    assert "void app_main(void)" in espidf_content
    assert '#define BLOOM_AGENT_IP "192.168.1.100"' in espidf_content
    assert "#define BLOOM_AGENT_PORT 8888" in espidf_content
    assert "bloom_pins_init()" in espidf_content
    assert "bloom_publishers_init(&runtime)" in espidf_content
    assert "bloom_subscribers_init(&runtime)" in espidf_content
    assert "bloom_spin(&runtime, 100);" in espidf_content

    cfg.target.framework = "native"
    native_content = render_main_c(cfg, client_key=0x1234ABCD)
    assert "int main(void)" in native_content
    assert "#define BLOOM_CLIENT_KEY 0x1234ABCD" in native_content


def test_generated_c_files_compile_syntax_if_gcc_available(tmp_path):
    gcc = shutil.which("gcc")
    if gcc is None:
        pytest.skip("gcc not installed")

    cfg = parse_bloom_config(EXAMPLE_YAML)
    cfg.subscribers.append(TopicConfig(topic="/wheel_cmd", msg="Wheel"))

    inc_dir = tmp_path / "include"
    src_dir = tmp_path / "src"
    inc_dir.mkdir()
    src_dir.mkdir()

    shutil.copy2(REFERENCE_WHEEL_H, inc_dir / "Wheel.h")
    (inc_dir / "bloom_pins.h").write_text(
        "#ifndef BLOOM_PINS_H\n#define BLOOM_PINS_H\n#include <stdbool.h>\n"
        "static inline bool bloom_pins_init(void) { return true; }\n#endif\n",
        encoding="utf-8",
    )
    (inc_dir / "bloom_runtime.h").write_text(
        "#ifndef BLOOM_RUNTIME_H\n#define BLOOM_RUNTIME_H\n"
        "#include <stdbool.h>\n#include <stdint.h>\n"
        "typedef struct ucdrBuffer { int dummy; } ucdrBuffer;\n"
        "typedef struct uxrSession { int dummy; } uxrSession;\n"
        "typedef uint16_t uxrObjectId;\n"
        "typedef uint8_t uxrStreamId;\n"
        "typedef void (*uxrOnTopicFunc)(uxrSession*, uxrObjectId, uint16_t, uxrStreamId, struct ucdrBuffer*, uint16_t, void*);\n"
        "typedef struct { int dummy; } BloomRuntime;\n"
        "typedef bool (*BloomSerializer)(ucdrBuffer*, const void*);\n"
        "bool bloom_init(BloomRuntime*, const char*, uint16_t, uint32_t);\n"
        "bool bloom_create_participant(BloomRuntime*, const char*);\n"
        "bool bloom_create_topic(BloomRuntime*, const char*, const char*);\n"
        "bool bloom_create_publisher(BloomRuntime*);\n"
        "bool bloom_create_datawriter(BloomRuntime*, const char*, const char*);\n"
        "bool bloom_publish(BloomRuntime*, const void*, uint32_t, BloomSerializer);\n"
        "bool bloom_create_subscriber(BloomRuntime*);\n"
        "bool bloom_create_datareader(BloomRuntime*, const char*, const char*);\n"
        "bool bloom_request_data(BloomRuntime*);\n"
        "void bloom_set_topic_callback(BloomRuntime*, uxrOnTopicFunc, void*);\n"
        "void bloom_spin(BloomRuntime*, int);\n"
        "void bloom_shutdown(BloomRuntime*);\n"
        "#endif\n",
        encoding="utf-8",
    )

    pub_c = generate_publisher(cfg, src_dir)
    sub_c = generate_subscriber(cfg, src_dir)
    main_c = generate_main(cfg, src_dir)

    for c_file in (pub_c, sub_c, main_c):
        result = subprocess.run(
            [gcc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-fsyntax-only", f"-I{inc_dir}", str(c_file)],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"{c_file.name}: {result.stderr}"

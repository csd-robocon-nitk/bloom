from pathlib import Path
import pytest
from bloom.parser.yaml_parser import AgentConfig, BloomConfig, GpioPinConfig, TargetConfig, TopicConfig
from bloom.build.platformio_generator import generate_platformio_project

REPO_ROOT = Path(__file__).resolve().parents[1]


def _cfg(platform="esp32", framework="espidf", transport="udp", board=None, gpio=None):
    return BloomConfig(
        project_name="wheel_controller",
        ros_package_name="bloom_interfaces",
        interfaces_dir="interfaces",
        target=TargetConfig(platform, framework, board, transport, AgentConfig("192.168.1.100", 8888)),
        publishers=[],
        subscribers=[],
        gpio=gpio if gpio is not None else [GpioPinConfig("motor_enable", 25, "output")],
    )


def test_generates_complete_platformio_espidf_project(tmp_path):
    out = generate_platformio_project(_cfg(), tmp_path / "fw")
    assert out == tmp_path / "fw"
    ini = (out / "platformio.ini").read_text(encoding="utf-8")
    assert "[env:esp32dev]" in ini
    assert "platform = espressif32" in ini
    assert "board = esp32dev" in ini
    assert "framework = espidf" in ini
    assert (out / "include/bloom_runtime.h").exists()
    assert (out / "include/bloom_transport.h").exists()
    assert (out / "src/bloom_runtime.c").exists()
    assert (out / "src/bloom_transport_udp.c").exists()
    assert (out / "include/bloom_gpio.h").exists()
    assert (out / "include/bloom_pins.h").exists()
    assert (out / "src/bloom_gpio.c").exists()
    root_cmake = (out / "CMakeLists.txt").read_text(encoding="utf-8")
    assert "project(wheel_controller)" in root_cmake
    src_cmake = (out / "src/CMakeLists.txt").read_text(encoding="utf-8")
    assert "idf_component_register" in src_cmake
    assert '"bloom_gpio.c"' in src_cmake
    assert '"bloom_runtime.c"' in src_cmake


def test_rerun_preserves_existing_main_c(tmp_path):
    out = tmp_path / "fw"
    (out / "src").mkdir(parents=True)
    main_c = out / "src/main.c"
    main_c.write_text("/* user main */", encoding="utf-8")
    generate_platformio_project(_cfg(), out)
    assert main_c.read_text(encoding="utf-8") == "/* user main */"
    assert '"main.c"' in (out / "src/CMakeLists.txt").read_text(encoding="utf-8")


@pytest.mark.parametrize("platform,framework", [
    ("stm32", "espidf"),
    ("esp32", "arduino"),
])
def test_unsupported_target_or_framework_raises(tmp_path, platform, framework):
    with pytest.raises(ValueError):
        generate_platformio_project(_cfg(platform=platform, framework=framework), tmp_path / "fw")


def test_empty_gpio_project_valid(tmp_path):
    out = generate_platformio_project(_cfg(gpio=[]), tmp_path / "fw")
    assert "return true;" in (out / "include/bloom_pins.h").read_text(encoding="utf-8")


def test_invalid_esp32_pin_rejected(tmp_path):
    with pytest.raises(ValueError, match="input-only"):
        generate_platformio_project(
            _cfg(gpio=[GpioPinConfig("bad_out", 34, "output")]),
            tmp_path / "fw",
        )


def test_unsupported_transport_rejected(tmp_path):
    with pytest.raises(ValueError, match="transport"):
        generate_platformio_project(_cfg(transport="uart"), tmp_path / "fw")


def test_generates_starter_main_c_when_missing(tmp_path):
    out = generate_platformio_project(_cfg(), tmp_path / "fw")
    main_c = (out / "src/main.c").read_text(encoding="utf-8")
    assert "void app_main(void)" in main_c
    assert "bloom_pins_init()" in main_c
    assert '"main.c"' in (out / "src/CMakeLists.txt").read_text(encoding="utf-8")


def test_stale_c_file_not_registered_in_src_cmake(tmp_path):
    out = tmp_path / "fw"
    (out / "src").mkdir(parents=True)
    (out / "src/old_removed_driver.c").write_text("/* stale */", encoding="utf-8")
    generate_platformio_project(_cfg(), out)
    src_cmake = (out / "src/CMakeLists.txt").read_text(encoding="utf-8")
    assert "old_removed_driver.c" not in src_cmake


def test_unsupported_esp32_board_rejected(tmp_path):
    with pytest.raises(ValueError, match="board"):
        generate_platformio_project(_cfg(board="esp32-c3-devkitm-1"), tmp_path / "fw")


def test_include_runtime_false_omits_xrce_runtime(tmp_path):
    out = generate_platformio_project(_cfg(), tmp_path / "fw", include_runtime=False)
    assert not (out / "src/bloom_runtime.c").exists()
    assert not (out / "src/bloom_transport_udp.c").exists()
    assert not (out / "src/publisher.c").exists()
    assert not (out / "src/subscriber.c").exists()
    src_cmake = (out / "src/CMakeLists.txt").read_text(encoding="utf-8")
    assert "bloom_runtime.c" not in src_cmake
    assert '"bloom_gpio.c"' in src_cmake
    assert '"main.c"' in src_cmake


def test_generates_ros_app_files_and_idl_when_interfaces_dir_given(tmp_path):
    cfg = _cfg()
    cfg.publishers = [TopicConfig("/wheel", "Wheel")]
    interfaces_dir = REPO_ROOT / "examples/wheel_controller/interfaces"

    out = generate_platformio_project(
        cfg,
        tmp_path / "fw",
        interfaces_dir=interfaces_dir,
        run_xrce_gen=False,
    )

    assert (out / "idl/Wheel.idl").exists()
    assert (out / "src/publisher.c").exists()
    assert (out / "src/subscriber.c").exists()
    main_c = (out / "src/main.c").read_text(encoding="utf-8")
    assert "bloom_init(" in main_c
    assert "bloom_publishers_init(&runtime)" in main_c
    assert "bloom_subscribers_init(&runtime)" in main_c

    src_cmake = (out / "src/CMakeLists.txt").read_text(encoding="utf-8")
    assert '"publisher.c"' in src_cmake
    assert '"subscriber.c"' in src_cmake
    assert '"main.c"' in src_cmake

from bloom.parser.yaml_parser import AgentConfig, BloomConfig, GpioPinConfig, TargetConfig
from bloom.targets.esp32.target_config import ESP32_TARGET
from bloom.build.hal_generator import generate_hal_files


def _cfg(gpio):
    return BloomConfig(
        project_name="wheel",
        ros_package_name="bloom_interfaces",
        interfaces_dir="interfaces",
        target=TargetConfig("esp32", "espidf", "esp32dev", "udp", AgentConfig("127.0.0.1", 8888)),
        publishers=[],
        subscribers=[],
        gpio=gpio,
    )


def test_generates_hal_files_and_pins_header(tmp_path):
    cfg = _cfg([
        GpioPinConfig("motor_enable", 25, "output", "none", 1),
        GpioPinConfig("limit_switch", 34, "input", "none", 0),
    ])
    written = generate_hal_files(cfg, ESP32_TARGET, tmp_path)
    assert (tmp_path / "include/bloom_gpio.h").exists()
    assert (tmp_path / "src/bloom_gpio.c").exists()
    pins_h = (tmp_path / "include/bloom_pins.h").read_text(encoding="utf-8")
    assert "#ifndef BLOOM_PINS_H" in pins_h
    assert "#define BLOOM_PIN_MOTOR_ENABLE 25" in pins_h
    assert "#define BLOOM_PIN_LIMIT_SWITCH 34" in pins_h
    assert "BLOOM_GPIO_MODE_OUTPUT" in pins_h
    assert "BLOOM_GPIO_MODE_INPUT" in pins_h
    assert ".initial_level = true" in pins_h
    assert "static inline bool bloom_pins_init(void)" in pins_h
    assert len(written) == 3


def test_empty_gpio_generates_valid_noop_init(tmp_path):
    written = generate_hal_files(_cfg([]), ESP32_TARGET, tmp_path)
    pins_h = (tmp_path / "include/bloom_pins.h").read_text(encoding="utf-8")
    assert "static inline bool bloom_pins_init(void)" in pins_h
    assert "return true;" in pins_h
    assert "bloom_gpio_init(" not in pins_h
    assert (tmp_path / "include/bloom_gpio.h").exists()
    assert not (tmp_path / "src/bloom_gpio.c").exists()
    assert len(written) == 2

import pytest
from bloom.parser.yaml_parser import GpioPinConfig
from bloom.targets.esp32.target_config import ESP32_TARGET, validate_esp32_gpio


def test_valid_esp32_pins_pass():
    validate_esp32_gpio([
        GpioPinConfig(name="motor_en", pin=25, mode="output"),
        GpioPinConfig(name="limit_sw", pin=34, mode="input", pull="none"),
    ])


@pytest.mark.parametrize("pin_cfg,match", [
    (GpioPinConfig(name="neg", pin=-1, mode="input"), "invalid"),
    (GpioPinConfig(name="high", pin=40, mode="input"), "invalid"),
    (GpioPinConfig(name="flash", pin=6, mode="output"), "flash"),
    (GpioPinConfig(name="flash11", pin=11, mode="input"), "flash"),
    (GpioPinConfig(name="in_only_out", pin=34, mode="output"), "input-only"),
    (GpioPinConfig(name="in_only_pu", pin=39, mode="input", pull="up"), "pull"),
    (GpioPinConfig(name="in_only_pd", pin=35, mode="input", pull="down"), "pull"),
    (GpioPinConfig(name="unexposed", pin=20, mode="output"), "invalid"),
    (GpioPinConfig(name="wroom_37", pin=37, mode="input"), "invalid"),
    (GpioPinConfig(name="wroom_38", pin=38, mode="input"), "invalid"),
])
def test_invalid_esp32_pins_raise(pin_cfg, match):
    with pytest.raises(ValueError, match=match):
        validate_esp32_gpio([pin_cfg])


def test_esp32_target_metadata():
    assert ESP32_TARGET.name == "esp32"
    assert ESP32_TARGET.default_board == "esp32dev"
    assert ESP32_TARGET.supported_boards == ("esp32dev",)
    assert ESP32_TARGET.platform == "espressif32"
    assert ESP32_TARGET.supported_frameworks == ("espidf",)
    assert ESP32_TARGET.supported_transports == ("udp",)
    assert 37 not in ESP32_TARGET.input_only_pins
    assert 38 not in ESP32_TARGET.input_only_pins
    assert (ESP32_TARGET.hal_include_dir / "bloom_gpio.h").exists()
    assert (ESP32_TARGET.hal_source_dir / "gpio.c").exists()

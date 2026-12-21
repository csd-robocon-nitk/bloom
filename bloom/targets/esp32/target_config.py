from dataclasses import dataclass
from pathlib import Path

from bloom.parser.yaml_parser import GpioPinConfig

REPO_ROOT = Path(__file__).resolve().parents[3]
FLASH_PINS = frozenset(range(6, 12))
INPUT_ONLY_PINS = frozenset({34, 35, 36, 39})
# Excludes flash pins (6-11) and pins not broken out on esp32dev / WROOM-32 (20, 24, 28-31, 37, 38).
VALID_GPIO_PINS = frozenset(range(0, 40)) - FLASH_PINS - frozenset({20, 24, 28, 29, 30, 31, 37, 38})


@dataclass(frozen=True)
class Esp32TargetConfig:
    name: str
    default_board: str
    supported_boards: tuple[str, ...]
    platform: str
    supported_frameworks: tuple[str, ...]
    supported_transports: tuple[str, ...]
    valid_gpio_pins: frozenset[int]
    input_only_pins: frozenset[int]
    hal_include_dir: Path
    hal_source_dir: Path


ESP32_TARGET = Esp32TargetConfig(
    name="esp32",
    default_board="esp32dev",
    supported_boards=("esp32dev",),
    platform="espressif32",
    supported_frameworks=("espidf",),
    supported_transports=("udp",),
    valid_gpio_pins=VALID_GPIO_PINS,
    input_only_pins=INPUT_ONLY_PINS,
    hal_include_dir=REPO_ROOT / "bloom/hal/include",
    hal_source_dir=REPO_ROOT / "bloom/hal/targets/esp32",
)


def validate_esp32_gpio(pins: list[GpioPinConfig]) -> None:
    for cfg in pins:
        if cfg.pin in FLASH_PINS:
            raise ValueError(
                f"GPIO '{cfg.name}' uses pin {cfg.pin}, which is reserved for SPI flash on ESP32"
            )
        if cfg.pin not in ESP32_TARGET.valid_gpio_pins:
            raise ValueError(f"GPIO '{cfg.name}' uses invalid ESP32 pin {cfg.pin}")
        if cfg.pin in ESP32_TARGET.input_only_pins:
            if cfg.mode == "output":
                raise ValueError(
                    f"GPIO '{cfg.name}' pin {cfg.pin} is input-only on ESP32 and cannot be output"
                )
            if cfg.pull != "none":
                raise ValueError(
                    f"GPIO '{cfg.name}' pin {cfg.pin} is input-only on ESP32 and has no internal pull resistors"
                )

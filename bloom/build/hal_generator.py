from pathlib import Path
import shutil

from bloom.parser.yaml_parser import BloomConfig, GpioPinConfig
from bloom.targets.esp32.target_config import Esp32TargetConfig

_MODE_MAP = {
    "input": "BLOOM_GPIO_MODE_INPUT",
    "output": "BLOOM_GPIO_MODE_OUTPUT",
}

_PULL_MAP = {
    "none": "BLOOM_GPIO_PULL_NONE",
    "up": "BLOOM_GPIO_PULL_UP",
    "down": "BLOOM_GPIO_PULL_DOWN",
}


def _pin_macro(name: str) -> str:
    return f"BLOOM_PIN_{name.upper()}"


def _render_pins_header(pins: list[GpioPinConfig]) -> str:
    lines = [
        "#ifndef BLOOM_PINS_H",
        "#define BLOOM_PINS_H",
        "",
        '#include "bloom_gpio.h"',
        "",
    ]

    for pin in pins:
        lines.append(f"#define {_pin_macro(pin.name)} {pin.pin}")

    if pins:
        lines.append("")

    lines.extend([
        "static inline bool bloom_pins_init(void)",
        "{",
    ])

    for pin in pins:
        macro = _pin_macro(pin.name)
        mode = _MODE_MAP[pin.mode]
        pull = _PULL_MAP[pin.pull]
        initial = "true" if pin.initial_level else "false"
        lines.extend([
            "    {",
            "        const BloomGpioConfig cfg = {",
            f"            .pin = {macro},",
            f"            .mode = {mode},",
            f"            .pull = {pull},",
            f"            .initial_level = {initial}",
            "        };",
            "        if (!bloom_gpio_init(&cfg))",
            "            return false;",
            "    }",
        ])

    lines.extend([
        "    return true;",
        "}",
        "",
        "#endif",
        "",
    ])

    return "\n".join(lines)


def generate_hal_files(
    config: BloomConfig,
    target: Esp32TargetConfig,
    output_dir: str | Path,
) -> list[Path]:
    out = Path(output_dir)
    include_dir = out / "include"
    src_dir = out / "src"
    include_dir.mkdir(parents=True, exist_ok=True)
    src_dir.mkdir(parents=True, exist_ok=True)

    gpio_header_dst = include_dir / "bloom_gpio.h"
    pins_header_dst = include_dir / "bloom_pins.h"

    shutil.copy2(target.hal_include_dir / "bloom_gpio.h", gpio_header_dst)
    pins_header_dst.write_text(_render_pins_header(config.gpio), encoding="utf-8")

    written = [gpio_header_dst, pins_header_dst]
    if config.gpio:
        gpio_source_dst = src_dir / "bloom_gpio.c"
        shutil.copy2(target.hal_source_dir / "gpio.c", gpio_source_dst)
        written.insert(1, gpio_source_dst)

    return written

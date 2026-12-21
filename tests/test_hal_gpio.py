from pathlib import Path
import re
import shutil
import subprocess
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
GPIO_HEADER = REPO_ROOT / "bloom/hal/include/bloom_gpio.h"
ESP32_GPIO_SRC = REPO_ROOT / "bloom/hal/targets/esp32/gpio.c"


def test_gpio_header_guard_wraps_all_code():
    lines = [line.strip() for line in GPIO_HEADER.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert lines[0] == "#ifndef BLOOM_GPIO_H"
    assert lines[1] == "#define BLOOM_GPIO_H"
    assert lines[-1] == "#endif"


def test_gpio_header_and_esp32_source_define_same_api():
    header = GPIO_HEADER.read_text(encoding="utf-8")
    source = ESP32_GPIO_SRC.read_text(encoding="utf-8")

    expected_sigs = [
        r"bool\s+bloom_gpio_init\s*\(\s*const\s+BloomGpioConfig\s*\*\s*config\s*\)",
        r"bool\s+bloom_gpio_write\s*\(\s*int\s+pin\s*,\s*bool\s+level\s*\)",
        r"bool\s+bloom_gpio_read\s*\(\s*int\s+pin\s*,\s*bool\s*\*\s*level_out\s*\)",
    ]
    for sig in expected_sigs:
        assert re.search(sig + r"\s*;", header), f"Missing declaration for {sig}"
        assert re.search(sig + r"\s*\{", source), f"Missing definition for {sig}"


def test_esp32_gpio_source_validates_inputs_and_idf_returns():
    source = ESP32_GPIO_SRC.read_text(encoding="utf-8")
    assert '#include "bloom_gpio.h"' in source
    assert '#include "driver/gpio.h"' in source
    assert "config == NULL" in source
    assert "level_out == NULL" in source
    assert "GPIO_IS_VALID_GPIO" in source
    assert "GPIO_IS_VALID_OUTPUT_GPIO" in source
    assert "ESP_OK" in source


def test_gpio_header_c99_syntax_if_gcc_available():
    gcc = shutil.which("gcc")
    if gcc is None:
        pytest.skip("gcc not installed")
    result = subprocess.run(
        [gcc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-fsyntax-only", "-x", "c", str(GPIO_HEADER)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr

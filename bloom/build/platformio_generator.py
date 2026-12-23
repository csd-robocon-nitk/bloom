from collections.abc import Callable
from pathlib import Path
import shutil

from bloom.build.hal_generator import generate_hal_files
from bloom.generator.idl_generator import generate_interfaces
from bloom.generator.main_generator import generate_main
from bloom.generator.publisher_generator import generate_publisher
from bloom.generator.subscriber_generator import generate_subscriber
from bloom.parser.yaml_parser import BloomConfig, GpioPinConfig
from bloom.targets.esp32.target_config import ESP32_TARGET, Esp32TargetConfig, validate_esp32_gpio

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNTIME_DIR = REPO_ROOT / "bloom/runtime"

_TARGETS: dict[str, tuple[Esp32TargetConfig, Callable[[list[GpioPinConfig]], None]]] = {
    "esp32": (ESP32_TARGET, validate_esp32_gpio),
}

_STARTER_MAIN_C = "\n".join([
    '#include "bloom_pins.h"',
    "",
    "void app_main(void)",
    "{",
    "    if (!bloom_pins_init())",
    "        return;",
    "}",
    "",
])


def _render_platformio_ini(
    board: str,
    platform: str,
    framework: str,
    include_runtime: bool,
) -> str:
    lines = []
    if include_runtime:
        lines.append("; Note: link Micro-XRCE-DDS-Client v3.0.2 as an ESP-IDF component before building.")
    lines.extend([
        f"[env:{board}]",
        f"platform = {platform}",
        f"board = {board}",
        f"framework = {framework}",
        "monitor_speed = 115200",
        "",
    ])
    return "\n".join(lines)


def _render_root_cmake(project_name: str) -> str:
    return "\n".join([
        "cmake_minimum_required(VERSION 3.16)",
        "include($ENV{IDF_PATH}/tools/cmake/project.cmake)",
        f"project({project_name})",
        "",
    ])


def _render_src_cmake(src_files: list[str]) -> str:
    sources = " ".join(f'"{name}"' for name in src_files)
    return "\n".join([
        "idf_component_register(",
        f"    SRCS {sources}",
        '    INCLUDE_DIRS "../include"',
        ")",
        "",
    ])


def generate_platformio_project(
    config: BloomConfig,
    output_dir: str | Path,
    *,
    include_runtime: bool = True,
    interfaces_dir: str | Path | None = None,
    run_xrce_gen: bool = True,
) -> Path:
    entry = _TARGETS.get(config.target.platform)
    if entry is None:
        supported = ", ".join(sorted(_TARGETS))
        raise ValueError(
            f"Unsupported target platform: {config.target.platform!r} (supported: {supported})"
        )

    target, validate_gpio = entry
    if config.target.framework not in target.supported_frameworks:
        raise ValueError(
            f"Unsupported framework {config.target.framework!r} for target {target.name!r} "
            f"(supported: {', '.join(target.supported_frameworks)})"
        )
    if config.target.transport not in target.supported_transports:
        raise ValueError(
            f"Unsupported transport {config.target.transport!r} for target {target.name!r} "
            f"(supported: {', '.join(target.supported_transports)})"
        )

    board = config.target.board or target.default_board
    if board not in target.supported_boards:
        raise ValueError(
            f"Unsupported board {board!r} for target {target.name!r} "
            f"(supported: {', '.join(target.supported_boards)})"
        )

    validate_gpio(config.gpio)

    out = Path(output_dir)
    include_dir = out / "include"
    src_dir = out / "src"
    include_dir.mkdir(parents=True, exist_ok=True)
    src_dir.mkdir(parents=True, exist_ok=True)

    (out / "platformio.ini").write_text(
        _render_platformio_ini(board, target.platform, config.target.framework, include_runtime),
        encoding="utf-8",
    )

    c_files: set[str] = set()
    if include_runtime:
        for header in sorted(RUNTIME_DIR.glob("*.h")):
            shutil.copy2(header, include_dir / header.name)
        for source in sorted(RUNTIME_DIR.glob("*.c")):
            shutil.copy2(source, src_dir / source.name)
            c_files.add(source.name)

        if interfaces_dir is not None and (config.publishers or config.subscribers):
            idl_dir = out / "idl"
            for path in generate_interfaces(config, interfaces_dir, idl_dir, run_xrce_gen=run_xrce_gen):
                if path.suffix == ".h":
                    shutil.copy2(path, include_dir / path.name)
                elif path.suffix == ".c":
                    shutil.copy2(path, src_dir / path.name)
                    c_files.add(path.name)

        c_files.add(generate_publisher(config, src_dir).name)
        c_files.add(generate_subscriber(config, src_dir).name)

    for path in generate_hal_files(config, target, out):
        if path.suffix == ".c":
            c_files.add(path.name)

    main_c = src_dir / "main.c"
    if not main_c.exists():
        if include_runtime:
            generate_main(config, src_dir)
        else:
            main_c.write_text(_STARTER_MAIN_C, encoding="utf-8")
    c_files.add("main.c")

    (out / "CMakeLists.txt").write_text(_render_root_cmake(config.project_name), encoding="utf-8")
    (src_dir / "CMakeLists.txt").write_text(_render_src_cmake(sorted(c_files)), encoding="utf-8")

    return out

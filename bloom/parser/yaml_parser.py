from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any, Literal

import yaml

C_IDENT_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
PROJECT_NAME_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")
BOARD_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
VALID_GPIO_MODES = ("input", "output")
VALID_GPIO_PULLS = ("none", "up", "down")


@dataclass
class AgentConfig:
    address: str
    port: int


@dataclass
class TargetConfig:
    platform: str
    framework: str
    board: str | None
    transport: str
    agent: AgentConfig


@dataclass
class TopicConfig:
    topic: str
    msg: str


@dataclass
class GpioPinConfig:
    name: str
    pin: int
    mode: Literal["input", "output"]
    pull: Literal["none", "up", "down"] = "none"
    initial_level: int = 0


@dataclass
class BloomConfig:
    project_name: str
    ros_package_name: str
    interfaces_dir: str
    target: TargetConfig
    publishers: list[TopicConfig]
    subscribers: list[TopicConfig]
    gpio: list[GpioPinConfig]


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_dict(mapping: dict[str, Any], key: str) -> dict[str, Any]:
    val = mapping.get(key)
    if not isinstance(val, dict):
        raise ValueError(f"Missing or invalid mapping section: {key}")
    return val


def _require_str(mapping: dict[str, Any], key: str, section: str) -> str:
    val = mapping.get(key)
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"Missing or invalid string '{section}.{key}'")
    return val.strip()


def _optional_str(mapping: dict[str, Any], key: str, section: str, default: str) -> str:
    if key not in mapping or mapping[key] is None:
        return default
    val = mapping[key]
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"Invalid string '{section}.{key}': {val!r}")
    return val.strip()


def _parse_topics(raw: Any, section: str) -> list[TopicConfig]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError(f"'{section}' must be a list")
    topics: list[TopicConfig] = []
    for entry in raw:
        if not isinstance(entry, dict):
            raise ValueError(f"Each item in '{section}' must be a mapping")
        topics.append(
            TopicConfig(
                topic=_require_str(entry, "topic", section),
                msg=_require_str(entry, "msg", section),
            )
        )
    return topics


def _parse_gpio(raw: Any) -> list[GpioPinConfig]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError("'hardware.gpio' must be a list")

    pins: list[GpioPinConfig] = []
    seen_pins: set[int] = set()
    seen_names: set[str] = set()

    for idx, entry in enumerate(raw):
        if not isinstance(entry, dict):
            raise ValueError(f"hardware.gpio[{idx}] must be a mapping")

        name = _require_str(entry, "name", f"hardware.gpio[{idx}]")
        if not C_IDENT_PATTERN.match(name):
            raise ValueError(f"Invalid C identifier for GPIO name: {name!r}")

        norm_name = name.upper()
        if norm_name in seen_names:
            raise ValueError(f"Duplicate GPIO name (case-insensitive): {name!r}")
        seen_names.add(norm_name)

        pin = entry.get("pin")
        if not _is_strict_int(pin) or pin < 0:
            raise ValueError(f"GPIO '{name}' pin must be a non-negative integer, got {pin!r}")
        if pin in seen_pins:
            raise ValueError(f"Duplicate GPIO pin: {pin}")
        seen_pins.add(pin)

        mode = entry.get("mode")
        if mode not in VALID_GPIO_MODES:
            raise ValueError(f"GPIO '{name}' mode must be one of {VALID_GPIO_MODES}, got {mode!r}")

        pull = entry.get("pull", "none")
        if pull not in VALID_GPIO_PULLS:
            raise ValueError(f"GPIO '{name}' pull must be one of {VALID_GPIO_PULLS}, got {pull!r}")

        if mode == "input" and "initial_level" in entry and entry["initial_level"] is not None:
            raise ValueError(f"GPIO '{name}' cannot set initial_level when mode is 'input'")

        initial_level = entry.get("initial_level", 0)
        if not _is_strict_int(initial_level) or initial_level not in (0, 1):
            raise ValueError(
                f"GPIO '{name}' initial_level must be 0 or 1, got {initial_level!r}"
            )

        pins.append(
            GpioPinConfig(
                name=name,
                pin=pin,
                mode=mode,
                pull=pull,
                initial_level=initial_level,
            )
        )

    return pins


def parse_bloom_config(file_path: str | Path) -> BloomConfig:
    path = Path(file_path)
    with path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)

    if not isinstance(raw, dict):
        raise ValueError(f"Config root in {path} must be a YAML mapping")

    project = _require_dict(raw, "project")
    ros = _require_dict(raw, "ros")
    interfaces = _require_dict(raw, "interfaces")
    target = _require_dict(raw, "target")
    agent = _require_dict(target, "agent")

    port = agent.get("port")
    if not _is_strict_int(port) or not (1 <= port <= 65535):
        raise ValueError(f"target.agent.port must be an integer in 1..65535, got {port!r}")

    project_name = _require_str(project, "name", "project")
    if not PROJECT_NAME_PATTERN.match(project_name):
        raise ValueError(f"Invalid 'project.name' identifier: {project_name!r}")

    board = target.get("board")
    if board is not None:
        if not isinstance(board, str) or not BOARD_PATTERN.match(board.strip()):
            raise ValueError(f"Invalid 'target.board': {board!r}")
        board = board.strip()

    hardware = raw.get("hardware")
    if hardware is not None and not isinstance(hardware, dict):
        raise ValueError("'hardware' must be a mapping")

    return BloomConfig(
        project_name=project_name,
        ros_package_name=_require_str(ros, "package_name", "ros"),
        interfaces_dir=_require_str(interfaces, "directory", "interfaces"),
        target=TargetConfig(
            platform=_require_str(target, "platform", "target"),
            framework=_optional_str(target, "framework", "target", "espidf"),
            board=board,
            transport=_optional_str(target, "transport", "target", "udp"),
            agent=AgentConfig(
                address=_require_str(agent, "address", "target.agent"),
                port=port,
            ),
        ),
        publishers=_parse_topics(raw.get("publishers"), "publishers"),
        subscribers=_parse_topics(raw.get("subscribers"), "subscribers"),
        gpio=_parse_gpio(hardware.get("gpio") if hardware else None),
    )

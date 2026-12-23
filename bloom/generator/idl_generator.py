from pathlib import Path

from bloom.interfaces.msg_to_idl import generate_idl
from bloom.parser.msg_parser import parse_msg_file
from bloom.parser.yaml_parser import BloomConfig
from tools.xrce_gen import generate_c_code


def collect_message_names(config: BloomConfig) -> list[str]:
    """Return unique message names referenced by publishers and subscribers, preserving order."""
    seen: set[str] = set()
    names: list[str] = []
    for topic_cfg in (*config.publishers, *config.subscribers):
        if topic_cfg.msg not in seen:
            seen.add(topic_cfg.msg)
            names.append(topic_cfg.msg)
    return names


def resolve_interfaces_dir(config: BloomConfig, base_dir: str | Path = ".") -> Path:
    """Resolve config.interfaces_dir relative to base_dir if it is not absolute."""
    interfaces_path = Path(config.interfaces_dir)
    if interfaces_path.is_absolute():
        return interfaces_path
    return Path(base_dir) / interfaces_path


def generate_interfaces(
    config: BloomConfig,
    interfaces_dir: str | Path,
    output_dir: str | Path,
    *,
    run_xrce_gen: bool = True,
) -> list[Path]:
    """Generate .idl files (and optionally XRCE .h/.c serialization code) for all configured messages."""
    msg_dir = Path(interfaces_dir)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    generated: list[Path] = []
    for msg_name in collect_message_names(config):
        msg_path = msg_dir / f"{msg_name}.msg"
        if not msg_path.is_file():
            raise FileNotFoundError(f"Message definition not found: {msg_path}")

        ros_msg = parse_msg_file(str(msg_path))
        idl_text = generate_idl(ros_msg, config.ros_package_name)

        idl_path = out_dir / f"{msg_name}.idl"
        idl_path.write_text(idl_text + "\n", encoding="utf-8")
        generated.append(idl_path)

        if run_xrce_gen:
            generate_c_code(str(idl_path), str(out_dir))
            for ext in (".h", ".c"):
                c_path = out_dir / f"{msg_name}{ext}"
                if c_path.exists():
                    generated.append(c_path)

    return generated


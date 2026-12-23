from pathlib import Path
import zlib

from bloom.generator.publisher_generator import get_template_env
from bloom.parser.yaml_parser import BloomConfig


def _default_client_key(project_name: str) -> int:
    key = zlib.crc32(project_name.encode("utf-8")) & 0xFFFFFFFF
    return key if key != 0 else 0x00000001


def render_main_c(config: BloomConfig, *, client_key: int | None = None) -> str:
    """Render main.c source code from BloomConfig."""
    key = _default_client_key(config.project_name) if client_key is None else client_key
    template = get_template_env().get_template("main.c.j2")
    return template.render(
        agent_address=config.target.agent.address,
        agent_port=config.target.agent.port,
        client_key=f"0x{key:08X}",
        participant_name=f"{config.project_name}_participant",
        is_espidf=(config.target.framework == "espidf"),
    )


def generate_main(
    config: BloomConfig,
    output_dir: str | Path,
    *,
    client_key: int | None = None,
) -> Path:
    """Write rendered main.c into output_dir and return its path."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "main.c"
    out_path.write_text(render_main_c(config, client_key=client_key), encoding="utf-8")
    return out_path


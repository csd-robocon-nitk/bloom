from pathlib import Path

from bloom.generator.publisher_generator import build_topic_entries, get_template_env
from bloom.parser.yaml_parser import BloomConfig


def render_subscriber_c(config: BloomConfig) -> str:
    """Render subscriber.c source code from BloomConfig."""
    subscribers, msg_headers = build_topic_entries(config.subscribers, config.ros_package_name)
    template = get_template_env().get_template("subscriber.c.j2")
    return template.render(subscribers=subscribers, msg_headers=msg_headers)


def generate_subscriber(config: BloomConfig, output_dir: str | Path) -> Path:
    """Write rendered subscriber.c into output_dir and return its path."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "subscriber.c"
    out_path.write_text(render_subscriber_c(config), encoding="utf-8")
    return out_path


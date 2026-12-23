from pathlib import Path
import re
from typing import Any

from jinja2 import Environment, FileSystemLoader

from bloom.parser.yaml_parser import BloomConfig, TopicConfig

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


def get_template_env() -> Environment:
    """Return a Jinja2 environment configured for Bloom C templates."""
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )


def topic_to_dds_name(topic: str) -> str:
    """Convert a ROS topic name (e.g. '/wheel') to its ROS 2 DDS topic name ('rt/wheel')."""
    normalized = topic if topic.startswith("/") else f"/{topic}"
    return f"rt{normalized}"


def topic_to_slug(topic: str) -> str:
    """Convert a ROS topic name into a valid C identifier suffix."""
    slug = re.sub(r"[^A-Za-z0-9_]+", "_", topic.strip("/")).strip("_").lower()
    if not slug or slug[0].isdigit():
        slug = f"topic_{slug}"
    return slug


def build_topic_entries(topics: list[TopicConfig], ros_package_name: str) -> tuple[list[dict[str, str]], list[str]]:
    """Build template context dictionaries and unique message header names for topics."""
    entries: list[dict[str, str]] = []
    headers: list[str] = []
    seen_headers: set[str] = set()
    seen_slugs: set[str] = set()

    for cfg in topics:
        base_slug = topic_to_slug(cfg.topic)
        slug = base_slug
        idx = 2
        while slug in seen_slugs:
            slug = f"{base_slug}_{idx}"
            idx += 1
        seen_slugs.add(slug)

        header = f"{cfg.msg}.h"
        if header not in seen_headers:
            seen_headers.add(header)
            headers.append(header)

        entries.append({
            "topic": cfg.topic,
            "msg": cfg.msg,
            "slug": slug,
            "dds_topic": topic_to_dds_name(cfg.topic),
            "dds_type": f"{ros_package_name}::msg::dds_::{cfg.msg}_",
            "c_type": f"{ros_package_name}_msg_{cfg.msg}",
        })

    return entries, headers


def render_publisher_c(config: BloomConfig) -> str:
    """Render publisher.c source code from BloomConfig."""
    publishers, msg_headers = build_topic_entries(config.publishers, config.ros_package_name)
    template = get_template_env().get_template("publisher.c.j2")
    return template.render(publishers=publishers, msg_headers=msg_headers)


def generate_publisher(config: BloomConfig, output_dir: str | Path) -> Path:
    """Write rendered publisher.c into output_dir and return its path."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "publisher.c"
    out_path.write_text(render_publisher_c(config), encoding="utf-8")
    return out_path


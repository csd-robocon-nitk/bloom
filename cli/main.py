import argparse
import os
import sys

from bloom.build.platformio_generator import generate_platformio_project
from bloom.parser.yaml_parser import parse_bloom_config

RED = "\033[91m"
CYAN = "\033[96m"
RESET = "\033[0m"
TAGLINE = "  ROS 2 <-> MCU Firmware Generator"

LOGO = r"""
    ____  __    ____  ____  __  ___
   / __ )/ /   / __ \/ __ \/  |/  /
  / __  / /   / / / / / / / /|_/ /
 / /_/ / /___/ /_/ / /_/ / /  / /
/_____/_____/\____/\____/_/  /_/
""".lstrip("\n").rstrip("\n")

CLOVER = r"""
 .###.   .###. 
####### #######
   '### ###'   
####### #######
 '###'   '###' 
""".lstrip("\n").rstrip("\n")

HELP = "\n".join([
    "  bloom --config <bloom.yaml> [--output <dir>] [--no-runtime]",
    "",
    "  --config      Path to bloom.yaml",
    "  --output      Output folder",
    "  --no-runtime  GPIO only (skip runtime)",
])


def _color_enabled(use_color: bool | None) -> bool:
    if use_color is None:
        return sys.stdout.isatty() and not os.environ.get("NO_COLOR")
    return use_color


def format_logo(use_color: bool | None = None) -> str:
    use_color = _color_enabled(use_color)

    logo_lines = LOGO.splitlines()
    clover_lines = CLOVER.splitlines()
    logo_width = max(len(line) for line in logo_lines)

    rows = [""]
    for left, right in zip(logo_lines, clover_lines):
        clover = f"{RED}{right}{RESET}" if use_color else right
        rows.append(f"{left.ljust(logo_width)}   {clover}".rstrip())

    rows.append("")
    rows.append(TAGLINE)
    rows.append("")
    return "\n".join(rows)


def format_help(use_color: bool | None = None) -> str:
    if not _color_enabled(use_color):
        return HELP
    out = HELP
    for flag in ("--config", "--output", "--no-runtime"):
        out = out.replace(flag, f"{CYAN}{flag}{RESET}")
    return out


def main(argv: list[str] | None = None) -> int:
    banner = format_logo()
    parser = argparse.ArgumentParser(prog="bloom", add_help=False)
    parser.add_argument("-h", "--help", action="store_true")
    parser.add_argument("--config")
    parser.add_argument("--output")
    parser.add_argument("--no-runtime", action="store_true")
    args = parser.parse_args(argv)

    print(banner)

    if args.help or not args.config:
        print(f"{format_help()}\n")
        return 0

    try:
        config = parse_bloom_config(args.config)
        out_dir = args.output or f"generated/{config.project_name}"
        generated = generate_platformio_project(
            config,
            out_dir,
            include_runtime=not args.no_runtime,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"  Generated: {generated}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

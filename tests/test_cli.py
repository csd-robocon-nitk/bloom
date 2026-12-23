from cli.main import CLOVER, CYAN, LOGO, RED, RESET, TAGLINE, format_help, format_logo, main


def test_cli_no_args_prints_ascii_logo(capsys):
    exit_code = main([])
    out = capsys.readouterr().out
    logo_lines = LOGO.splitlines()
    logo_width = max(len(line) for line in logo_lines)
    assert exit_code == 0
    assert not out.startswith("usage:")
    for left, right in zip(logo_lines, CLOVER.splitlines()):
        assert f"{left.ljust(logo_width)}   {right}".rstrip() in out
    assert TAGLINE in out
    assert "--config" in out
    assert out.isascii()


def test_format_logo_colors_clover_red():
    colored = format_logo(use_color=True)
    logo_lines = LOGO.splitlines()
    logo_width = max(len(line) for line in logo_lines)
    for left, right in zip(logo_lines, CLOVER.splitlines()):
        assert f"{left.ljust(logo_width)}   {RED}{right}{RESET}" in colored


def test_format_help_colors_flags_cyan():
    colored = format_help(use_color=True)
    for flag in ("--config", "--output", "--no-runtime"):
        assert f"{CYAN}{flag}{RESET}" in colored
    assert "\033[" not in format_help(use_color=False)


def test_cli_generates_project_from_config(tmp_path, capsys):
    out_dir = tmp_path / "wheel_fw"
    exit_code = main([
        "--config", "examples/wheel_controller/bloom.yaml",
        "--output", str(out_dir),
        "--no-runtime",
    ])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert TAGLINE in out
    assert (out_dir / "platformio.ini").exists()
    assert (out_dir / "include/bloom_pins.h").exists()
    assert not (out_dir / "src/bloom_runtime.c").exists()


def test_cli_missing_config_returns_nonzero(tmp_path, capsys):
    exit_code = main(["--config", str(tmp_path / "missing.yaml")])
    err = capsys.readouterr().err
    assert exit_code == 1
    assert "Error:" in err

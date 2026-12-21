import pytest
from bloom.parser.yaml_parser import parse_bloom_config


def test_parse_example_wheel_config():
    cfg = parse_bloom_config("examples/wheel_controller/bloom.yaml")
    assert cfg.project_name == "wheel_controller"
    assert cfg.ros_package_name == "bloom_interfaces"
    assert cfg.interfaces_dir == "interfaces"
    assert cfg.target.platform == "esp32"
    assert cfg.target.framework == "espidf"
    assert cfg.target.board == "esp32dev"
    assert cfg.target.transport == "udp"
    assert cfg.target.agent.address == "192.168.1.100"
    assert cfg.target.agent.port == 8888
    assert len(cfg.publishers) == 1
    assert cfg.publishers[0].topic == "/wheel"
    assert cfg.publishers[0].msg == "Wheel"
    assert len(cfg.gpio) == 1
    assert cfg.gpio[0].name == "motor_enable"
    assert cfg.gpio[0].pin == 25
    assert cfg.gpio[0].mode == "output"
    assert cfg.gpio[0].pull == "none"
    assert cfg.gpio[0].initial_level == 0


def test_missing_hardware_section_defaults_empty(tmp_path):
    p = tmp_path / "bloom.yaml"
    p.write_text(
        "project:\n  name: minimal\n"
        "ros:\n  package_name: pkg\n"
        "interfaces:\n  directory: interfaces\n"
        "target:\n  platform: esp32\n  agent:\n    address: 127.0.0.1\n    port: 8888\n"
    )
    cfg = parse_bloom_config(p)
    assert cfg.gpio == []
    assert cfg.publishers == []
    assert cfg.subscribers == []
    assert cfg.target.framework == "espidf"
    assert cfg.target.transport == "udp"
    assert cfg.target.board is None


@pytest.mark.parametrize("bad_gpio", [
    "name: motor-en\npin: 25\nmode: output",
    "name: 1pin\npin: 25\nmode: output",
    "name: led\npin: true\nmode: output",
    "name: led\npin: -1\nmode: output",
    "name: led\npin: 25\nmode: pwm",
    "name: led\npin: 25\nmode: input\npull: side",
    "name: led\npin: 25\nmode: output\ninitial_level: 2",
    "name: led\npin: 25\nmode: output\ninitial_level: true",
    "name: led\npin: 25\nmode: input\ninitial_level: 1",
    "name: led\npin: 25\nmode: input\ninitial_level: 0",
])
def test_invalid_gpio_entries_rejected(tmp_path, bad_gpio):
    p = tmp_path / "bloom.yaml"
    p.write_text(
        "project:\n  name: t\nros:\n  package_name: pkg\ninterfaces:\n  directory: interfaces\n"
        "target:\n  platform: esp32\n  agent:\n    address: 127.0.0.1\n    port: 8888\n"
        f"hardware:\n  gpio:\n    - {bad_gpio.replace(chr(10), chr(10) + '      ')}\n"
    )
    with pytest.raises(ValueError):
        parse_bloom_config(p)


def test_duplicate_pin_and_name_rejected(tmp_path):
    p = tmp_path / "bloom.yaml"
    p.write_text(
        "project:\n  name: t\nros:\n  package_name: pkg\ninterfaces:\n  directory: interfaces\n"
        "target:\n  platform: esp32\n  agent:\n    address: 127.0.0.1\n    port: 8888\n"
        "hardware:\n  gpio:\n"
        "    - {name: a, pin: 25, mode: output}\n"
        "    - {name: b, pin: 25, mode: output}\n"
    )
    with pytest.raises(ValueError, match="Duplicate GPIO pin"):
        parse_bloom_config(p)

    p.write_text(
        "project:\n  name: t\nros:\n  package_name: pkg\ninterfaces:\n  directory: interfaces\n"
        "target:\n  platform: esp32\n  agent:\n    address: 127.0.0.1\n    port: 8888\n"
        "hardware:\n  gpio:\n"
        "    - {name: dup, pin: 25, mode: output}\n"
        "    - {name: DUP, pin: 26, mode: output}\n"
    )
    with pytest.raises(ValueError, match="Duplicate GPIO name"):
        parse_bloom_config(p)


def test_invalid_port_rejected(tmp_path):
    p = tmp_path / "bloom.yaml"
    p.write_text(
        "project:\n  name: t\nros:\n  package_name: pkg\ninterfaces:\n  directory: interfaces\n"
        "target:\n  platform: esp32\n  agent:\n    address: 127.0.0.1\n    port: 70000\n"
    )
    with pytest.raises(ValueError, match="port"):
        parse_bloom_config(p)


def test_missing_required_sections_rejected(tmp_path):
    p = tmp_path / "bloom.yaml"
    p.write_text("project:\n  name: t\n")
    with pytest.raises(ValueError):
        parse_bloom_config(p)


@pytest.mark.parametrize("field,bad_value", [
    ("framework", "123"),
    ("framework", '""'),
    ("transport", "false"),
    ("transport", '""'),
    ("board", '"esp32dev\\nbuild_flags = -DX"'),
    ("board", '"esp32 dev"'),
])
def test_invalid_target_strings_rejected(tmp_path, field, bad_value):
    p = tmp_path / "bloom.yaml"
    p.write_text(
        "project:\n  name: t\nros:\n  package_name: pkg\ninterfaces:\n  directory: interfaces\n"
        f"target:\n  platform: esp32\n  {field}: {bad_value}\n  agent:\n    address: 127.0.0.1\n    port: 8888\n"
    )
    with pytest.raises(ValueError):
        parse_bloom_config(p)


@pytest.mark.parametrize("bad_name", ['"wheel controller"', '"wheel)"', '"1wheel"'])
def test_invalid_project_name_rejected(tmp_path, bad_name):
    p = tmp_path / "bloom.yaml"
    p.write_text(
        f"project:\n  name: {bad_name}\nros:\n  package_name: pkg\ninterfaces:\n  directory: interfaces\n"
        "target:\n  platform: esp32\n  agent:\n    address: 127.0.0.1\n    port: 8888\n"
    )
    with pytest.raises(ValueError, match="project.name"):
        parse_bloom_config(p)

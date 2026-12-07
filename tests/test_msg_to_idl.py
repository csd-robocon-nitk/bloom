from bloom.parser.msg_parser import parse_msg_file
from bloom.interfaces.msg_to_idl import generate_idl


def test_wheel_idl_generation():
    msg = parse_msg_file(
        "examples/wheel_controller/interfaces/Wheel.msg"
    )

    idl = generate_idl(msg, package_name="bloom_interfaces")

    assert "struct Wheel" in idl
    assert "float velocity;" in idl
    assert "float steering_angle;" in idl
    assert "boolean motor_enabled;" in idl
    assert "module bloom_interfaces" in idl
    assert "module msg" in idl
    assert "struct Wheel" in idl
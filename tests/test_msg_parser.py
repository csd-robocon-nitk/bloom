from bloom.parser.msg_parser import parse_msg_file


def test_parse_wheel_message():
    msg = parse_msg_file(
        "examples/wheel_controller/interfaces/Wheel.msg"
    )

    assert msg.name == "Wheel"
    assert len(msg.fields) == 3

    assert msg.fields[0].type == "float32"
    assert msg.fields[0].name == "velocity"

    assert msg.fields[1].type == "float32"
    assert msg.fields[1].name == "steering_angle"

    assert msg.fields[2].type == "bool"
    assert msg.fields[2].name == "motor_enabled"
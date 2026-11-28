from pathlib import Path
from tools.xrce_gen import generate_c_code


def test_xrce_code_generation(tmp_path):
    idl_file = tmp_path / "Wheel.idl"

    idl_file.write_text("""
struct Wheel
{
    float velocity;
    float steering_angle;
    boolean motor_enabled;
};
""")

    output_dir = tmp_path / "generated"

    generate_c_code(str(idl_file), str(output_dir))

    assert (output_dir / "Wheel.h").exists()
    assert (output_dir / "Wheel.c").exists()
import pytest
from tools.xrce_gen import GEN_SCRIPT, generate_c_code


@pytest.mark.skipif(
    not GEN_SCRIPT.exists(),
    reason="Micro-XRCE-DDS-Gen not installed under dependencies/xrce_gen/",
)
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

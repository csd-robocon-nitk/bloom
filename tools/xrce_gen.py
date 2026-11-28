import subprocess
from pathlib import Path


GEN_ROOT = (
    Path(__file__).resolve().parents[1]
    / "dependencies/xrce_gen/Micro-XRCE-DDS-Gen"
)

GEN_SCRIPT = GEN_ROOT / "scripts/microxrceddsgen"


def generate_c_code(idl_file: str, output_dir: str):
    idl_file = Path(idl_file).resolve()
    output_dir = Path(output_dir).resolve()

    output_dir.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        [
            str(GEN_SCRIPT),
            "-d",
            str(output_dir),
            str(idl_file),
        ],
        cwd=GEN_ROOT,
        check=True,
    )

    print(f"Generated C code in: {output_dir}")
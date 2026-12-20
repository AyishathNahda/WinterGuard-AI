"""Create an x86-64 Lambda archive from pinned wheels, never the host environment."""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
OUTPUT = ROOT / ".aws-sam"


def build() -> None:
    if sys.version_info[:2] != (3, 13):
        raise RuntimeError("Use Python 3.13 for dependency markers.")
    OUTPUT.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT) as temp:
        stage = Path(temp) / "package"
        subprocess.run([
            sys.executable, "-m", "pip", "install", "--target", str(stage),
            "--platform", "manylinux2014_x86_64", "--platform", "manylinux_2_17_x86_64",
            "--platform", "manylinux_2_28_x86_64", "--platform", "manylinux_2_34_x86_64",
            "--implementation", "cp", "--python-version", "3.13", "--abi", "cp313",
            "--only-binary=:all:", "--no-compile", "--ignore-installed",
            "-r", str(BACKEND / "requirements-lambda.txt"),
        ], check=True)
        archive = Path(temp) / "lambda.zip"
        with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
            for path in sorted(stage.rglob("*")):
                rel = path.relative_to(stage)
                if path.is_file() and rel.parts[0] not in ("bin", "Scripts"):
                    bundle.write(path, rel.as_posix())
            for path in sorted((BACKEND / "app").rglob("*.py")):
                bundle.write(path, path.relative_to(BACKEND).as_posix())
            for name in ("app/countries.json", "app/city_names.json", "lambda_entry.py"):
                bundle.write(BACKEND / name, name)
        with ZipFile(archive) as bundle:
            if bundle.testzip() or sum(f.file_size for f in bundle.infolist()) >= 250 * 1024**2:
                raise ValueError("Damaged or oversized package")
            native, = [n for n in bundle.namelist() if n.startswith("pydantic_core/") and n.endswith(".so")]
            header = bundle.read(native)[:20]
            if header[:6] != b"\x7fELF\x02\x01" or header[18:20] != b"\x3e\x00":
                raise ValueError("Expected Linux x86-64 pydantic-core")
            if any(n.endswith((".pyd", ".dll", ".exe", ".pyc", ".env")) for n in bundle.namelist()):
                raise ValueError("Unexpected host file")
            print(native, len(bundle.namelist()), "files,", archive.stat().st_size, "bytes")
        archive.replace(OUTPUT / "lambda.zip")


if __name__ == "__main__":
    build()

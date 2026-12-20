"""Stage the verified Lambda bundle plus a local-only handler outside the live ZIP."""
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
stage = ROOT / ".aws-sam"
with ZipFile(stage / "lambda.zip") as package:
    if package.testzip():
        raise SystemExit("Corrupt archive")
    for path in (ROOT / "backend/app").rglob("*"):
        if path.suffix in (".py", ".json"):
            name = path.relative_to(ROOT / "backend").as_posix()
            if package.read(name) != path.read_bytes():
                raise SystemExit("Backend changed. Rebuild with infra/build_lambda.py")
    package.extractall(stage / "demo")
copyfile(ROOT / "infra/demo_entry.py", stage / "demo/demo_entry.py")
print("Local synthetic handler staged with packaged RiskShield")

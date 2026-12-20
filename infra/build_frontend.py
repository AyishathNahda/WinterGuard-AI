"""Bundle the Vite build at the ZIP root, excluding unrelated files."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
dist = root / "frontend/dist"
output = root / ".aws-sam"
output.mkdir(exist_ok=True)
assets = list((dist / "assets").glob("*.js")) + list((dist / "assets").glob("*.css"))
if not assets or (dist / "localities.json").read_bytes() != (root / "frontend/public/localities.json").read_bytes():
    raise SystemExit("Rebuild the frontend first.")
with ZipFile(output / "frontend.zip", "w", ZIP_DEFLATED) as bundle:
    for path in [dist / "index.html", dist / "localities.json", *assets]:
        bundle.write(path, path.relative_to(dist).as_posix())
with ZipFile(output / "frontend.zip") as bundle:
    print(bundle.namelist())
    if bundle.testzip():
        raise SystemExit("Invalid archive")

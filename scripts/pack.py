from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "lambda" / "app.py"
out = ROOT / "dist" / "function.zip"
out.parent.mkdir(exist_ok=True)
with ZipFile(out, "w", ZIP_DEFLATED) as z:
    z.write(source, "app.py")
print(f"ZIP creado: {out}")
with ZipFile(out) as z:
    print("Contenido:", ", ".join(z.namelist()))

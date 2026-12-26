from zipfile import ZipFile
from pathlib import Path
p=Path(__file__).resolve().parents[1]/"dist/function.zip"
with ZipFile(p) as z:
    names=z.namelist()
    assert "app.py" in names and names[0]=="app.py", names
    print("ZIP válido; app.py está en la raíz:", names)

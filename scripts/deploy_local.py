"""Aplica Terraform contra FLOCI y genera URLs para host, Compose y Kubernetes."""
import json, os, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
INFRA = ROOT / "infra"

def run(args):
    subprocess.run(args, cwd=ROOT, check=True)

subprocess.run(["python", "scripts/pack.py"], cwd=ROOT, check=True)
if not (INFRA / ".terraform").exists():
    run(["terraform", "-chdir=infra", "init", "-input=false"])
run(["terraform", "-chdir=infra", "fmt", "-recursive"])
run(["terraform", "-chdir=infra", "validate"])
run(["terraform", "-chdir=infra", "apply", "-auto-approve", "-input=false"])
raw = subprocess.check_output(["terraform", "-chdir=infra", "output", "-json"], cwd=ROOT, text=True)
out = {k: v["value"] for k, v in json.loads(raw).items()}
(ROOT / "local-output.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
(ROOT / ".env").write_text(f"API_BASE_URL={out['api_url_container']}\n", encoding="utf-8")
print(json.dumps(out, indent=2))
print("Archivo .env generado para Docker Compose (no compartir ni versionar).")

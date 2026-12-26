"""Renderiza ConfigMap con URL del stage y despliega el frontend en Kubernetes local."""
import json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
out=json.loads((ROOT/"local-output.json").read_text())
url=out["api_url_kubernetes"]
template=(ROOT/"k8s/configmap.template.yaml").read_text()
generated=ROOT/"k8s/configmap.generated.yaml"
generated.write_text(template.replace("__API_BASE_URL__",url))
for cmd in (["kubectl","apply","-f",str(ROOT/"k8s/namespace.yaml")],
            ["kubectl","apply","-f",str(generated)],
            ["kubectl","apply","-f",str(ROOT/"k8s/deployment.yaml")],
            ["kubectl","apply","-f",str(ROOT/"k8s/service.yaml")],
            ["kubectl","-n","sise-equipos","rollout","status","deployment/sise-equipos-frontend","--timeout=180s"]):
    subprocess.run(cmd,check=True)
print("Frontend Kubernetes: http://localhost:30080")

# EA2 – SISE Equipos: automatización de préstamos

Solución de referencia construida sobre el código base entregado. Mantiene la Lambda y el frontend originales, y agrega infraestructura como código, contenedores, CI/CD y Kubernetes conforme a `EA2_Estudiante.pdf`.

## Requisitos del laboratorio

- Docker Desktop con Docker Compose y Kubernetes habilitado.
- Python 3.12, Git y Terraform >= 1.6.
- `kubectl` configurado para el contexto local de Docker Desktop.
- Para Jenkins: agente con Python 3, Terraform, Docker CLI/Compose y acceso al daemon Docker. El agente debe compartir la red `ea2-sise-equipos` con FLOCI para resolver `http://floci:4566`.

> FLOCI del Compose es LocalStack como emulador local de servicios AWS. La respuesta funcional local no acredita permisos ni seguridad de una cuenta AWS real. Credenciales `test/test` solo para el emulador.

## 1. Pruebas y ZIP Lambda

Desde la raíz del proyecto:

```bash
python -m unittest discover -s tests -v
python scripts/pack.py
python scripts/check_zip.py
```

El ZIP generado es `dist/function.zip` y contiene `app.py` directamente en la raíz, con handler `app.handler` y runtime Python 3.12.

## 2. Despliegue local con Docker y Terraform

```bash
docker compose up -d floci
# Esperar health en http://localhost:14566/_localstack/health
python scripts/deploy_local.py
docker compose up -d --build frontend
docker compose ps
```

`deploy_local.py` ejecuta pack, Terraform init/fmt/validate/apply y genera `local-output.json` y `.env`. El `.env` es local y no debe versionarse. El frontend queda en http://localhost:18088. FLOCI publica el puerto host 14566 hacia el 4566 del contenedor.

Para comprobar el API directamente:

```bash
python scripts/smoke.py "$(python -c "import json;print(json.load(open('local-output.json'))['api_url_host'])")"
```

Para verificar el proxy del frontend:

```bash
python scripts/smoke_frontend.py http://localhost:18088
```

La matriz comprueba 200, 201, 200, 409, 400 y 404, y vuelve a consultar el ID después del duplicado para verificar que no sobrescribió el dato.

## 3. GitHub Actions

El workflow `.github/workflows/ea2-ci.yml` ejecuta checkout, pruebas, ZIP, FLOCI, Terraform init/format/validate/plan/apply, build y despliegue Docker, smoke y publicación de artefactos. El runner hospedado crea su propio FLOCI temporal; no despliega sobre el Docker Desktop del estudiante. La ejecución remota de Actions es una evidencia distinta a la ejecución local.

Sube el proyecto a un repositorio GitHub propio y revisa la URL de la corrida, SHA, logs y artefactos. No añadas credenciales reales.

## 4. Jenkins

`Jenkinsfile` contiene checkout SCM, tests, package, Terraform, build, smoke y archivo del ZIP. Para un Jenkins dentro de Compose, inicia el emulador y Jenkins en la misma red:

```bash
docker compose up -d floci
docker compose -f compose.yaml -f compose.jenkins.yaml up -d jenkins
```

El Jenkinsfile asume un agente con `python3`, `terraform`, `docker` y `docker compose` instalados. Configura el job como **Pipeline script from SCM**, con el repositorio y rama correctos. El Jenkins debe poder alcanzar `floci:4566`; si el laboratorio institucional ya tiene Jenkins/agente preparado, usa ese entorno y no levantes un segundo Jenkins.

## 5. Kubernetes local

Construye la imagen en el mismo Docker Desktop que usa Kubernetes:

```bash
docker build -t sise-equipos-frontend:ea2 .
python scripts/deploy_k8s.py
kubectl -n sise-equipos get pods,svc
```

El script toma `api_url_kubernetes` de `local-output.json`, genera el ConfigMap y aplica Namespace, ConfigMap, Deployment (2 réplicas) y Service NodePort. Acceso: http://localhost:30080. `/healthz` verifica solo salud local; ejecuta la prueba de alta/consulta pasando por el frontend:

```bash
python scripts/smoke_frontend.py http://localhost:30080
```

El endpoint `host.docker.internal:14566` sigue el entorno local indicado en la evaluación; si tu clúster no resuelve ese host, registra el error y adapta la URL a la configuración real del Docker Desktop del laboratorio.

## 6. Archivos principales

- `lambda/app.py`: lógica de préstamos suministrada; no se reemplaza.
- `infra/`: tabla DynamoDB, rol/políticas, Lambda, API REST y stage dev.
- `Dockerfile`, `.dockerignore`, `compose.yaml`: frontend y emulador.
- `.github/workflows/ea2-ci.yml`: GitHub Actions.
- `Jenkinsfile`: pipeline Jenkins.
- `k8s/`: namespace, ConfigMap plantilla, Deployment y Service.
- `scripts/`: empaquetado, despliegue y pruebas HTTP.

## 7. Antes de entregar

1. Ejecuta en tu propio laboratorio todos los comandos y corrige cualquier diferencia de versiones/red.
2. Guarda capturas y logs auténticos en `evidencias/E01` ... `E10`.
3. Registra SHA de Git, URL/número de corrida Actions y número de build Jenkins.
4. Ejecuta y conserva `terraform init` para generar `.terraform.lock.hcl` con los checksums reales de tu plataforma.
5. Incluye `Respuestas_Teoria.pdf`, `Informe_EA2.pdf` y todo el código dentro de `EA2_Apellido_Nombre.zip`.
6. Excluye `.terraform/`, `*.tfstate*`, planes binarios, `.env`, credenciales, cachés e imágenes Docker exportadas.
7. No borres el volumen `ea2-floci-data` antes de la revisión.

No se incluyen evidencias de ejecución simuladas. Los logs, SHA, builds, URLs y capturas deben provenir de tus ejecuciones reales.

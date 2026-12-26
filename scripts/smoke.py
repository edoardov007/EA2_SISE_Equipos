"""Prueba el contrato HTTP y que el duplicado no sobrescriba el registro."""
import json, sys, urllib.error, urllib.request, uuid
base = sys.argv[1].rstrip("/")
uid = "PRE-" + uuid.uuid4().hex[:10].upper()
def request(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r: return r.status, r.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()
checks=[]
def check(label, expected, actual):
    ok=actual[0]==expected
    checks.append(ok)
    print(f"{'PASS' if ok else 'FAIL'} {label}: esperado {expected}, recibido {actual[0]} {actual[1]}")
check("GET /health",200,request("GET","/health"))
item={"id":uid,"equipo":"Tablet","responsable":"Alumno demo","dias":2}
check("POST /prestamos",201,request("POST","/prestamos",item))
check("GET /prestamos/{id}",200,request("GET","/prestamos/"+uid))
changed={**item,"equipo":"NO DEBE SOBRESCRIBIR"}
check("POST duplicado",409,request("POST","/prestamos",changed))
status, body=request("GET","/prestamos/"+uid)
try: preserved=status==200 and json.loads(body).get("equipo")=="Tablet"
except Exception: preserved=False
checks.append(preserved)
print(f"{'PASS' if preserved else 'FAIL'} duplicado conserva el dato original")
check("POST dias inválidos",400,request("POST","/prestamos",{**item,"id":uid+"X","dias":9}))
check("GET inexistente",404,request("GET","/prestamos/NO-EXISTE-"+uuid.uuid4().hex[:5]))
print(f"Resultado: {sum(checks)}/{len(checks)} comprobaciones correctas")
sys.exit(0 if all(checks) else 1)

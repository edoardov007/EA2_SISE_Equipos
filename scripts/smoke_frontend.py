"""Ejecuta la matriz HTTP pasando por el proxy del frontend."""
import json, sys, urllib.error, urllib.request, uuid
base=sys.argv[1].rstrip("/")
uid="PRE-"+uuid.uuid4().hex[:10].upper()
def req(method,path,body=None):
    data=None if body is None else json.dumps(body).encode()
    r=urllib.request.Request(base+"/api"+path,data=data,method=method,headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(r,timeout=15) as x:return x.status
    except urllib.error.HTTPError as e:return e.code
checks=[("health",200,req("GET","/health"))]
item={"id":uid,"equipo":"Proyector","responsable":"Alumno demo","dias":3}
checks += [("alta",201,req("POST","/prestamos",item)),("consulta",200,req("GET","/prestamos/"+uid)),("duplicado",409,req("POST","/prestamos",item)),("dias invalidos",400,req("POST","/prestamos",{**item,"id":uid+"X","dias":8})),("inexistente",404,req("GET","/prestamos/NO-"+uuid.uuid4().hex[:6]))]
for n,e,a in checks:print(("PASS" if e==a else "FAIL"),n,"esperado",e,"recibido",a)
sys.exit(0 if all(e==a for _,e,a in checks) else 1)

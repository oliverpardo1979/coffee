"""Reconstruye el libro de subastas con datos publicados por el IRC al cierre de octubre."""
from pathlib import Path
from datetime import datetime,date
import csv, hashlib, json, sys, urllib.request
import openpyxl,xlrd

out=Path(__file__).resolve().parent
folder=Path(sys.argv[1])
folder.mkdir(parents=True,exist_ok=True)
urls={k:"https://www.irc.gov.co/documents/d/guest/"+slug+"?download=true" for k,slug in {
    "hist":"historico-colocacion-espanol-publicar-irc-1",
    "largo":"publicarcronograma-de-subastas-de-largo-plazo-2026-2-1",
    "corto":"publicarcronograma-de-subastas-de-corto-plazo-2026-1"}.items()}
cut=date(2026,10,31)
files={}
manifest={}
for key,url in urls.items():
    f=folder/(key+".bin")
    if not f.exists():
        f.write_bytes(urllib.request.urlopen(url,timeout=60).read())
    files[key]=f
    manifest[key]=dict(url=url,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
book=openpyxl.load_workbook(files["largo"].open("rb"),data_only=True,read_only=True)
rows=[]
def add(d,group,tenor,approved,bid,y,operation,offer):
    if not isinstance(d,datetime) or d.year!=2026 or d.date()>cut or not approved:return
    rows.append(dict(fecha=d.date().isoformat(),instrumento=group,plazo=tenor,
        operacion=operation,aprobado=approved/1e6,recibido=(bid or 0)/1e6,
        corte_pct=y,oferta=offer/1e6 if offer else ""))
for group in ("COP","UVR"):
    for r in book[group].iter_rows(min_row=9,max_col=24,values_only=True):
        if r[3] not in ("SUBASTA","NO COMPETITIVA"):continue
        uv=group=="UVR"
        # Campo de cupo en unidades de UVR; convertir a millones COP.
        offer=(r[14] or 0)*(r[13] or 0)/1e6 if uv else r[13]
        add(r[4],group,r[5],r[19 if uv else 16],r[20 if uv else 17],r[11],r[3],offer)
b=xlrd.open_workbook(str(files["corto"]))
for r in list(b.sheet_by_name("COP").get_rows())[8:]:
    v=[c.value for c in r]
    if isinstance(v[4],float) and v[3] in ("FIJA","SUBASTA","ADICIONAL"):
        add(xlrd.xldate_as_datetime(v[4],b.datemode),"TCO",1,v[16],v[17],v[11],"SUBASTA",v[13])
# Comprobación independiente contra el histórico de colocaciones efectivas.
hist=openpyxl.load_workbook(files["hist"].open("rb"),data_only=True,read_only=True)
from collections import defaultdict
actual=defaultdict(float)
for r in hist["TES Total"].iter_rows(min_row=7,max_col=21,values_only=True):
    if isinstance(r[3],datetime) and r[3].year==2026 and r[3].date()<=cut:
        actual[("TCO" if r[15]=="CP" else r[6],r[14])]+=r[9]/1e6
computed=defaultdict(float)
for r in rows:computed[(r["instrumento"],r["operacion"])]+=r["aprobado"]
print("historic",dict(actual),"sheets",dict(computed),flush=True)
for group in ("TCO","UVR","COP"):
    assert abs(sum(a for (g,_),a in actual.items() if g==group)
               -sum(a for (g,_),a in computed.items() if g==group))<.00001
with (out/"subastas_observadas.csv").open("w",encoding="utf8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
manifest["control_total_billones"]={str(k):[a,computed[k]] for k,a in actual.items()}
(out/"fuentes_subastas.json").write_text(json.dumps(manifest,indent=2),encoding="utf8")

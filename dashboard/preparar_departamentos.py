"""Crea dashboard/data/peru_departamentos.geojson uniendo las provincias por departamento.

Lima se divide en Lima Metropolitana (provincia 1501) y Lima Provincias (el resto), y el
Callao va aparte: 26 unidades. Usa dashboard/data/peru_provincias.geojson.

Uso (requiere shapely): python dashboard/preparar_departamentos.py
"""

import json
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.ops import unary_union

DATOS = Path(__file__).resolve().parent / "data"
DEPARTAMENTOS = {
    "01": "Amazonas", "02": "Áncash", "03": "Apurímac", "04": "Arequipa", "05": "Ayacucho",
    "06": "Cajamarca", "07": "Callao", "08": "Cusco", "09": "Huancavelica", "10": "Huánuco",
    "11": "Ica", "12": "Junín", "13": "La Libertad", "14": "Lambayeque", "15": "Lima",
    "16": "Loreto", "17": "Madre de Dios", "18": "Moquegua", "19": "Pasco", "20": "Piura",
    "21": "Puno", "22": "San Martín", "23": "Tacna", "24": "Tumbes", "25": "Ucayali",
}


def region(cod_prov: str) -> str:
    if cod_prov[:2] == "15":
        return "Lima Metropolitana" if cod_prov == "1501" else "Lima Provincias"
    return DEPARTAMENTOS[cod_prov[:2]]


def redondear(o, n=4):
    if isinstance(o, float):
        return round(o, n)
    if isinstance(o, (list, tuple)):
        return [redondear(x, n) for x in o]
    if isinstance(o, dict):
        return {k: redondear(v, n) for k, v in o.items()}
    return o


provincias = json.loads((DATOS / "peru_provincias.geojson").read_text(encoding="utf-8"))
grupos = {}
for f in provincias["features"]:
    grupos.setdefault(region(f["properties"]["cod_prov"]), []).append(shape(f["geometry"]).buffer(0))

feats = []
for nombre, geoms in sorted(grupos.items()):
    g = unary_union(geoms).buffer(0.0005).buffer(-0.0005).simplify(0.004, preserve_topology=True)
    feats.append({"type": "Feature", "id": nombre, "properties": {"region": nombre},
                  "geometry": redondear(mapping(g))})
texto = json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":"),
                   ensure_ascii=False)
(DATOS / "peru_departamentos.geojson").write_text(texto, encoding="utf-8")
print(f"{len(feats)} departamentos, {len(texto.encode()) // 1024} KB")

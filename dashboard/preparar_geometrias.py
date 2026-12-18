"""Prepara los límites distritales del dashboard, uno por censo (2007, 2017, 2025).

Capa base: límites censales del INEI (ide.inei.gob.pe), 1.890 distritos con ubigeo, tomada
de github.com/swamperu/peru-ugel-geojson (data/peru-distritos.json).

Los distritos creados después de un censo no tienen dato ese año: su territorio era parte
de otro distrito. Para dibujar cada año con los distritos que existían entonces, se busca el
distrito "padre" de cada polígono por superposición con la capa distrital antigua (límites de
~2007, Geoservidor MINAM, github.com/juaneladio/peru-geojson) y se unen sus polígonos.

Uso (requiere shapely):
    python dashboard/preparar_geometrias.py <peru-distritos.json> <peru_distrital_simple.geojson>
Salida: dashboard/data/distritos_<año>.geojson
"""

import csv
import json
import sys
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "dashboard" / "data"
# 2007: códigos que cambiaron después de ese censo
# - Los distritos de Putumayo (provincia creada en 2014) tenían código de Maynas.
# - El 010201 se llamaba "La Peca" y abarcaba los actuales Bagua (010201) y La Peca (010206).
CODIGO_2007 = {"160801": "160109", "160802": "160109", "160804": "160109", "160803": "160114",
               "010206": "010201"}


def redondear(o, n=4):
    if isinstance(o, float):
        return round(o, n)
    if isinstance(o, (list, tuple)):
        return [redondear(x, n) for x in o]
    if isinstance(o, dict):
        return {k: redondear(v, n) for k, v in o.items()}
    return o


def main(capa_nueva: str, capa_antigua: str):
    nueva = {f["properties"]["ubigeo"]: shape(f["geometry"]).buffer(0)
             for f in json.load(open(capa_nueva, encoding="utf-8"))["features"]}
    antigua = [(f["properties"]["IDDIST"], shape(f["geometry"]).buffer(0))
               for f in json.load(open(capa_antigua, encoding="utf-8"))["features"] if f.get("geometry")]
    arbol = STRtree([g for _, g in antigua])

    def padre_antiguo(geom):
        """Código del distrito antiguo que contiene la mayor parte del polígono."""
        mejor, area = None, 0.0
        for i in arbol.query(geom):
            a = geom.intersection(antigua[i][1]).area
            if a > area:
                mejor, area = antigua[i][0], a
        return mejor

    for anio in ("2007", "2017", "2025"):
        with open(RAIZ / "outputs" / "tables" / f"censo_{anio}_distrital.csv", encoding="utf-8-sig") as f:
            datos = {r["ubigeo"]: r["distrito"] for r in csv.DictReader(f)}
        grupos, sin_dato, reasignados = {}, [], []
        for cod, geom in nueva.items():
            destino = CODIGO_2007.get(cod, cod) if anio == "2007" else cod
            if destino not in datos:
                p = padre_antiguo(geom)
                if p in datos:
                    reasignados.append((cod, p))
                    destino = p
                else:
                    sin_dato.append(cod)
                    destino = cod
            grupos.setdefault(destino, []).append(geom)
        feats = []
        for cod, geoms in sorted(grupos.items()):
            g = unary_union(geoms).simplify(0.002, preserve_topology=True)
            feats.append({"type": "Feature", "id": cod,
                          "properties": {"ubigeo": cod, "con_dato": cod in datos},
                          "geometry": redondear(mapping(g))})
        texto = json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":"))
        (SALIDA / f"distritos_{anio}.geojson").write_text(texto, encoding="utf-8")
        print(f"{anio}: {len(feats)} polígonos, {len(reasignados)} unidos a su distrito padre, "
              f"sin dato: {sin_dato}, distritos sin polígono: {sorted(set(datos) - set(grupos))}, "
              f"{len(texto) // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

"""Prepara los resultados de Fuerza Popular por distrito con ubigeo del INEI.

Entrada:
- data/reference/fp_resultados.xlsx: resultados de primera vuelta 2011, 2016 y 2021 por distrito,
  con ubigeo de RENIEC/ONPE (pestañas 3_distritos_comparacion y 14_base_distritos_analisis).
- data/reference/equivalencia_ubigeo_reniec_inei.csv: equivalencia de ubigeos RENIEC -> INEI
  (github.com/jmcastagnetto/ubigeo-peru-aumentado).

Salida: outputs/tables/fp_resultados_distrital.csv

Los nombres de departamento, provincia y distrito se toman de las tablas del censo (con tildes y
eñes correctas), porque en el archivo original la Ñ aparece dañada.

Uso: python dashboard/preparar_fp.py
"""

import re
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
REF = RAIZ / "data" / "reference"
TABLAS = RAIZ / "outputs" / "tables"


def normalizar(x) -> str:
    x = unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9]", "", x)


comp = pd.read_excel(REF / "fp_resultados.xlsx", "3_distritos_comparacion", dtype={"UBIGEO": str})
base = pd.read_excel(REF / "fp_resultados.xlsx", "14_base_distritos_analisis", dtype={"UBIGEO": str})
eq = pd.read_csv(REF / "equivalencia_ubigeo_reniec_inei.csv", dtype={"inei": str, "reniec": str})

d = comp.merge(base[["UBIGEO", "pct_validos_fp_2011", "pct_validos_fp_2016", "pct_validos_fp_2021"]],
               on="UBIGEO", how="left", validate="one_to_one")
d = d.merge(eq[["reniec", "inei", "distrito"]].rename(columns={"distrito": "distrito_eq"}),
            left_on="UBIGEO", right_on="reniec", how="left", validate="one_to_one")
if d["inei"].isna().any():
    raise SystemExit(f"Sin equivalencia INEI: {d.loc[d['inei'].isna(), 'UBIGEO'].tolist()}")

# Control: el nombre del distrito debe coincidir (salvo la Ñ dañada y variantes de escritura)
iguales = (d["DISTRITO"].map(normalizar) == d["distrito_eq"].map(normalizar)).sum()
print(f"{len(d)} distritos; nombre idéntico tras convertir el ubigeo: {iguales}")

# Nombres oficiales del censo (2025; para los códigos anteriores a 2014, 2007)
nombres = pd.concat([
    pd.read_csv(TABLAS / f"censo_{a}_distrital.csv", dtype={"ubigeo": str}, encoding="utf-8-sig")
    [["ubigeo", "departamento", "provincia", "distrito"]] for a in ("2025", "2017", "2007")
]).drop_duplicates("ubigeo")
d = d.merge(nombres, left_on="inei", right_on="ubigeo", how="left")

salida = pd.DataFrame({
    "ubigeo": d["inei"],
    "ubigeo_reniec": d["UBIGEO"],
    "departamento": d["departamento"],
    "provincia": d["provincia"],
    "distrito": d["distrito"],
    "fp_2011": d["fp_2011"],
    "fp_2016": d["fp_2016"],
    "fp_2021": d["fp_2021"],
    "pct_validos_fp_2011": d["pct_validos_fp_2011"].round(2),
    "pct_validos_fp_2016": d["pct_validos_fp_2016"].round(2),
    "pct_validos_fp_2021": d["pct_validos_fp_2021"].round(2),
    "n_victorias": d["n_victorias"],
    "gana_en_los_3": d["gana_en_los_3"],
}).sort_values("ubigeo")

sin_nombre = salida["distrito"].isna().sum()
salida.to_csv(TABLAS / "fp_resultados_distrital.csv", index=False, encoding="utf-8-sig")
print(f"Guardado: {len(salida)} filas, sin nombre de censo: {sin_nombre}")

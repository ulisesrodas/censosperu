"""Funciones comunes de las páginas del dashboard: límites, encuadre del mapa y formato."""

import json
import math
from pathlib import Path

import pandas as pd
import streamlit as st

DIR = Path(__file__).resolve().parent
DIR_TABLAS = DIR.parent / "outputs" / "tables"

DEPARTAMENTOS = {
    "01": "Amazonas", "02": "Áncash", "03": "Apurímac", "04": "Arequipa", "05": "Ayacucho",
    "06": "Cajamarca", "07": "Callao", "08": "Cusco", "09": "Huancavelica", "10": "Huánuco",
    "11": "Ica", "12": "Junín", "13": "La Libertad", "14": "Lambayeque", "15": "Lima",
    "16": "Loreto", "17": "Madre de Dios", "18": "Moquegua", "19": "Pasco", "20": "Piura",
    "21": "Puno", "22": "San Martín", "23": "Tacna", "24": "Tumbes", "25": "Ucayali",
}

# Distritos con código anterior a 2014 que hoy pertenecen a la provincia de Putumayo
PUTUMAYO_ANTIGUO = {"160109", "160114"}

# Propiedad del GeoJSON que identifica cada unidad
CLAVE = {"Departamentos": "region", "Provincias": "cod_prov", "Distritos": "ubigeo"}


def agregar_territorio(d: pd.DataFrame) -> pd.DataFrame:
    """Añade cod_prov y region (con Lima Metropolitana separada) a una tabla con ubigeo INEI."""
    d = d.copy()
    d["cod_prov"] = d["ubigeo"].str[:4]
    d.loc[d["ubigeo"].isin(PUTUMAYO_ANTIGUO), "cod_prov"] = "1608"
    d["region"] = d["ubigeo"].str[:2].map(DEPARTAMENTOS)
    lima = d["ubigeo"].str[:2] == "15"
    d.loc[lima & (d["cod_prov"] == "1501"), "region"] = "Lima Metropolitana"
    d.loc[lima & (d["cod_prov"] != "1501"), "region"] = "Lima Provincias"
    return d


@st.cache_data
def geo(nivel: str) -> dict:
    """Límites de departamentos, provincias o distritos (límites censales del INEI de 2017)."""
    archivo = DIR / "data" / {"Departamentos": "peru_departamentos.geojson",
                              "Provincias": "peru_provincias.geojson",
                              "Distritos": "peru_distritos.geojson"}[nivel]
    return json.loads(archivo.read_text(encoding="utf-8"))


@st.cache_data
def nombres_provincia() -> dict:
    """Nombres de provincia (196), tomados de la tabla de resultados por distrito."""
    d = pd.read_csv(DIR_TABLAS / "fp_resultados_distrital.csv", dtype={"ubigeo": str},
                    encoding="utf-8-sig")
    return d.groupby(d["ubigeo"].str[:4])["provincia"].first().to_dict()


def solo(g: dict, nivel: str, codigo: str) -> dict:
    """GeoJSON con una sola unidad (para resaltar la selección sin repetir todos los límites)."""
    return {"type": "FeatureCollection",
            "features": [f for f in g["features"] if f["properties"][CLAVE[nivel]] == codigo]}


def encuadre(g: dict, nivel: str, codigo: str | None) -> tuple[dict, float]:
    """Centro y zoom del mapa: todo el Perú, o acercado a la unidad seleccionada."""
    peru = ({"lat": -9.3, "lon": -74.9}, 4.55)
    if not codigo:
        return peru
    feat = next((f for f in g["features"] if f["properties"][CLAVE[nivel]] == codigo), None)
    if feat is None:
        return peru
    xs, ys = [], []

    def recorrer(c):
        if isinstance(c[0], (int, float)):
            xs.append(c[0])
            ys.append(c[1])
        else:
            for x in c:
                recorrer(x)
    recorrer(feat["geometry"]["coordinates"])
    ancho, alto = max(max(xs) - min(xs), 0.02), max(max(ys) - min(ys), 0.02)
    # MapLibre: el mundo mide 512 * 2^zoom píxeles; el mapa ~760 x 680 px
    zoom = min(math.log2(760 * 360 / (512 * ancho)), math.log2(680 * 170 / (512 * alto)))
    zoom -= {"Departamentos": 0.7, "Provincias": 1.5, "Distritos": 2.6}[nivel]
    return {"lat": (min(ys) + max(ys)) / 2, "lon": (min(xs) + max(xs)) / 2}, max(4.55, min(zoom, 11))


def fmt_num(x) -> str:
    return "—" if pd.isna(x) else f"{x:,.0f}".replace(",", ".")


def fmt_pct(x) -> str:
    return "—" if pd.isna(x) else f"{x:.1f}".replace(".", ",") + " %"

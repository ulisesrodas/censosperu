"""Dashboard de los censos de Perú 2007, 2017 y 2025.

Lee las tablas distritales de outputs/tables/ (generadas con R/07_tabla_distrital.R),
las agrega por departamento (con Lima Metropolitana separada) y por provincia, y
recalcula los porcentajes sumando numeradores y denominadores.

Ejecutar desde la raíz del proyecto:
    streamlit run dashboard/app.py
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DIR_TABLAS = Path(__file__).resolve().parent.parent / "outputs" / "tables"
ANIOS = ["2007", "2017", "2025"]

DEPARTAMENTOS = {
    "01": "Amazonas", "02": "Áncash", "03": "Apurímac", "04": "Arequipa", "05": "Ayacucho",
    "06": "Cajamarca", "07": "Callao", "08": "Cusco", "09": "Huancavelica", "10": "Huánuco",
    "11": "Ica", "12": "Junín", "13": "La Libertad", "14": "Lambayeque", "15": "Lima",
    "16": "Loreto", "17": "Madre de Dios", "18": "Moquegua", "19": "Pasco", "20": "Piura",
    "21": "Puno", "22": "San Martín", "23": "Tacna", "24": "Tumbes", "25": "Ucayali",
}

# Distritos de 2007 que hoy pertenecen a la provincia de Putumayo (creada en 2014 desde Maynas)
PUTUMAYO_2007 = {"160109", "160114"}

# Indicadores: etiqueta, numerador, denominador (None = valor absoluto)
INDICADORES = {
    "Población censada": ("pob_censada", None),
    "% población de 0 a 14 años": ("pob_0_14", "pob_censada"),
    "% población de 15 a 64 años": ("pob_15_64", "pob_censada"),
    "% población de 65 años y más": ("pob_65_mas", "pob_censada"),
    "% población rural": ("pob_rural", "pob_censada"),
    "% lengua materna indígena (3+ años)": ("pob_lengua_indigena", "pob_3_mas"),
    "% analfabetismo (15+ años)": ("pob_15_mas_analfabeta", "pob_15_mas"),
    "% con educación superior (25+ años)": ("pob_25_mas_superior", "pob_25_mas"),
    "% afiliados al SIS": ("pob_sis", "pob_censada"),
    "% afiliados a EsSalud": ("pob_essalud", "pob_censada"),
    "% viviendas sin agua por red pública": ("viv_sin_agua_red", "viv_particulares"),
    "% viviendas sin desagüe por red pública": ("viv_sin_desague_red", "viv_particulares"),
    "% viviendas sin electricidad por red pública": ("viv_sin_electricidad_red", "viv_particulares"),
    "% hogares con teléfono celular": ("hog_celular", "hogares"),
    "% hogares con internet": ("hog_internet", "hogares"),
}

CONTEOS = sorted({c for num, den in INDICADORES.values() for c in (num, den) if c}
                 | {"pob_total_con_omision"})

NOTAS_ANIO = {
    "2007": [
        "**Carmen Alto (Huamanga, Ayacucho) no se censó en 2007.** Las autoridades locales no "
        "permitieron el censo por un conflicto de límites con San Juan Bautista y el INEI lo "
        "suspendió por falta de garantías. El distrito no está en los datos de este año.",
        "Censo **de hecho**: se registró a cada persona donde durmió la noche anterior al censo.",
        "La población total con omisión de 2007 solo se publicó a nivel nacional (28.220.764) y "
        "departamental, no por distrito ni provincia.",
        "Putumayo (Loreto) se creó en 2014: aquí se reconstruye con sus distritos de 2007, que entonces "
        "pertenecían a Maynas.",
    ],
    "2017": [
        "Censo **de hecho**: se registró a cada persona donde durmió la noche anterior al censo.",
    ],
    "2025": [
        "Censo **de derecho**: se registró a cada persona donde vive habitualmente.",
        "Datos de los tabulados distritales del INEI (aún no hay microdatos).",
        "Lengua materna: en 2025 se podía marcar más de una lengua; el dato es una aproximación.",
        "Internet: se usa solo internet fijo, para que sea comparable con 2007 y 2017.",
        "El % rural sube respecto a 2017; falta confirmar si cambió la clasificación urbano/rural.",
    ],
}


def fmt_num(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


def fmt_pct(x: float) -> str:
    return f"{x:.1f}".replace(".", ",") + " %"


@st.cache_data
def cargar(anio: str) -> pd.DataFrame:
    d = pd.read_csv(DIR_TABLAS / f"censo_{anio}_distrital.csv", dtype={"ubigeo": str},
                    encoding="utf-8-sig")
    d["cod_dep"] = d["ubigeo"].str[:2]
    d["cod_prov"] = d["ubigeo"].str[:4]
    if anio == "2007":
        d.loc[d["ubigeo"].isin(PUTUMAYO_2007), "cod_prov"] = "1608"
    d["region"] = d["cod_dep"].map(DEPARTAMENTOS)
    lima = d["cod_dep"] == "15"
    d.loc[lima & (d["cod_prov"] == "1501"), "region"] = "Lima Metropolitana"
    d.loc[lima & (d["cod_prov"] != "1501"), "region"] = "Lima Provincias"
    return d


@st.cache_data
def nombres_provincia() -> dict:
    """Nombres de provincia de 2025 (los más recientes) para usarlos igual en los tres años."""
    d = cargar("2025")
    return d.groupby("cod_prov")["provincia"].first().to_dict()


def agregar(d: pd.DataFrame, claves: list) -> pd.DataFrame:
    g = d.groupby(claves, as_index=False)[CONTEOS].sum(min_count=1)
    for etiqueta, (num, den) in INDICADORES.items():
        g[etiqueta] = g[num] if den is None else 100 * g[num] / g[den]
    return g


def valor_nacional(d: pd.DataFrame, indicador: str) -> float:
    num, den = INDICADORES[indicador]
    return d[num].sum() if den is None else 100 * d[num].sum() / d[den].sum()


def grafico_barras(tabla: pd.DataFrame, etiqueta: str, indicador: str, referencia: float,
                   nombre_ref: str):
    t = tabla.sort_values(indicador)
    es_pct = INDICADORES[indicador][1] is not None
    texto = t[indicador].map(fmt_pct if es_pct else fmt_num)
    fig = px.bar(t, x=indicador, y=etiqueta, orientation="h", text=texto,
                 color_discrete_sequence=["#1F4E79"])
    fig.update_traces(textposition="outside", cliponaxis=False,
                      hovertemplate="%{y}: %{text}<extra></extra>")
    if es_pct:
        fig.add_vline(x=referencia, line_dash="dash", line_color="#B23A2E",
                      annotation_text=f"{nombre_ref}: {fmt_pct(referencia)}",
                      annotation_position="top")
    fig.update_layout(height=max(320, 26 * len(t) + 80), margin=dict(l=10, r=40, t=40, b=10),
                      xaxis_title=None, yaxis_title=None, separators=",.")
    return fig


def tabla_mostrar(tabla: pd.DataFrame, etiqueta: str) -> pd.DataFrame:
    cols = [etiqueta, "pob_censada", "pob_total_con_omision"] + \
           [k for k, (_, den) in INDICADORES.items() if den is not None]
    t = tabla[cols].rename(columns={"pob_censada": "Población censada",
                                    "pob_total_con_omision": "Población total (con omisión)"})
    return t.sort_values(etiqueta)


def nota_carmen_alto(anio: str, d: pd.DataFrame):
    if anio == "2007":
        st.warning(
            "**Huamanga sin Carmen Alto.** En 2007 no se censó el distrito de Carmen Alto, que en "
            "2017 tenía el 10 % de la población de Huamanga. Por eso la provincia aparece más pequeña "
            "este año: al comparar su crecimiento con 2017 o 2025, réstale Carmen Alto a esos años "
            "(con los datos tal cual Huamanga crece 27,5 % entre 2007 y 2017; sin Carmen Alto, 14,7 %)."
        )
    else:
        ca = d.loc[d["ubigeo"] == "050104", "pob_censada"].sum()
        hua = d.loc[d["cod_prov"] == "0501", "pob_censada"].sum()
        st.info(
            f"**Huamanga incluye Carmen Alto** ({fmt_num(ca)} habitantes, {fmt_pct(100 * ca / hua)} "
            "de la provincia), que no se censó en 2007. Para comparar el crecimiento de Huamanga con "
            "2007, réstale Carmen Alto."
        )


def pestania(anio: str, indicador: str):
    d = cargar(anio)

    with st.expander("Notas de este censo", expanded=(anio == "2007")):
        for n in NOTAS_ANIO[anio]:
            st.markdown(f"- {n}")

    c1, c2, c3 = st.columns(3)
    c1.metric("Población censada", fmt_num(d["pob_censada"].sum()))
    total = d["pob_total_con_omision"].sum(min_count=1)
    if anio == "2007":
        c2.metric("Población total con omisión (solo dato nacional)", "28.220.764")
    else:
        c2.metric("Población total con omisión", fmt_num(total))
    c3.metric("Provincias", d["cod_prov"].nunique())

    nacional = valor_nacional(d, indicador)

    st.subheader(f"{indicador} por departamento")
    st.caption("Lima Metropolitana (provincia de Lima) se muestra separada del resto del departamento de Lima.")
    reg = agregar(d, ["region"])
    st.plotly_chart(grafico_barras(reg, "region", indicador, nacional, "Perú"),
                    use_container_width=True, key=f"reg_{anio}")
    with st.expander("Ver tabla por departamento"):
        st.dataframe(tabla_mostrar(reg, "region").rename(columns={"region": "Departamento"}),
                     hide_index=True, use_container_width=True)

    st.subheader(f"{indicador} por provincia")
    regiones = sorted(reg["region"])
    region = st.selectbox("Departamento", regiones, key=f"sel_{anio}",
                          index=regiones.index("Ayacucho"))
    sub = d[d["region"] == region]
    prov = agregar(sub, ["cod_prov"])
    prov["Provincia"] = prov["cod_prov"].map(nombres_provincia())
    if region == "Ayacucho":
        nota_carmen_alto(anio, d)
    ref = valor_nacional(sub, indicador)
    st.plotly_chart(grafico_barras(prov, "Provincia", indicador, ref, region),
                    use_container_width=True, key=f"prov_{anio}")
    with st.expander("Ver tabla por provincia"):
        st.dataframe(tabla_mostrar(prov, "Provincia"), hide_index=True, use_container_width=True)


st.set_page_config(page_title="Censos del Perú 2007, 2017 y 2025", layout="wide")
st.title("Censos del Perú 2007, 2017 y 2025")
st.markdown(
    "Indicadores comparables por **departamento** y **provincia**. Los porcentajes se calculan "
    "sumando los conteos de los distritos. Elige el indicador en el panel lateral."
)

with st.sidebar:
    indicador = st.selectbox("Indicador", list(INDICADORES), index=4)
    st.markdown("---")
    st.markdown(
        "**Fuentes**\n\n"
        "- 2007 y 2017: bases REDATAM completas (CELADE/CEPAL, validadas por el INEI).\n"
        "- 2025: tabulados distritales del INEI.\n\n"
        "Detalle de variables y advertencias en el repositorio "
        "([docs](https://github.com/ulisesrodas/censosperu/tree/main/docs))."
    )

for tab, anio in zip(st.tabs(ANIOS), ANIOS):
    with tab:
        pestania(anio, indicador)

"""Dashboard de los censos de Perú 2007, 2017 y 2025.

Mapa interactivo por provincia: al hacer clic en una provincia se muestran sus indicadores
y los de sus distritos. Lee las tablas distritales de outputs/tables/ (R/07_tabla_distrital.R)
y los límites provinciales de dashboard/data/peru_provincias.geojson.

Ejecutar desde la raíz del proyecto:
    streamlit run dashboard/app.py
"""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
DIR_TABLAS = RAIZ / "outputs" / "tables"
GEOJSON = Path(__file__).resolve().parent / "data" / "peru_provincias.geojson"
ANIOS = ["2007", "2017", "2025"]
AZUL = "#1F4E79"

DEPARTAMENTOS = {
    "01": "Amazonas", "02": "Áncash", "03": "Apurímac", "04": "Arequipa", "05": "Ayacucho",
    "06": "Cajamarca", "07": "Callao", "08": "Cusco", "09": "Huancavelica", "10": "Huánuco",
    "11": "Ica", "12": "Junín", "13": "La Libertad", "14": "Lambayeque", "15": "Lima",
    "16": "Loreto", "17": "Madre de Dios", "18": "Moquegua", "19": "Pasco", "20": "Piura",
    "21": "Puno", "22": "San Martín", "23": "Tacna", "24": "Tumbes", "25": "Ucayali",
}

# Distritos de 2007 que hoy pertenecen a la provincia de Putumayo (creada en 2014 desde Maynas)
PUTUMAYO_2007 = {"160109", "160114"}

# Indicadores: etiqueta -> (numerador, denominador); denominador None = valor absoluto
INDICADORES = {
    "% población rural": ("pob_rural", "pob_censada"),
    "% población de 0 a 14 años": ("pob_0_14", "pob_censada"),
    "% población de 15 a 64 años": ("pob_15_64", "pob_censada"),
    "% población de 65 años y más": ("pob_65_mas", "pob_censada"),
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
    "Población censada": ("pob_censada", None),
}
CONTEOS = sorted({c for n, d in INDICADORES.values() for c in (n, d) if c} | {"pob_total_con_omision"})

NOTAS_ANIO = {
    "2007": [
        "**Carmen Alto (Huamanga, Ayacucho) no se censó en 2007.** Las autoridades locales no "
        "permitieron el censo por un conflicto de límites con San Juan Bautista y el INEI lo "
        "suspendió por falta de garantías. El distrito no está en los datos de este año.",
        "Censo **de hecho**: se registró a cada persona donde durmió la noche anterior al censo.",
        "La población total con omisión de 2007 solo se publicó a nivel nacional (28.220.764) y "
        "departamental.",
        "Putumayo (Loreto) se creó en 2014: aquí se reconstruye con sus distritos de 2007.",
    ],
    "2017": ["Censo **de hecho**: se registró a cada persona donde durmió la noche anterior al censo."],
    "2025": [
        "Censo **de derecho**: se registró a cada persona donde vive habitualmente.",
        "Datos de los tabulados distritales del INEI (aún no hay microdatos).",
        "Lengua materna: se podía marcar más de una lengua; el dato es una aproximación.",
        "Internet: solo internet fijo, para que sea comparable con 2007 y 2017.",
        "El % rural sube respecto a 2017; falta confirmar si cambió la clasificación urbano/rural.",
    ],
}


# ---------- Formato ----------
def es_pct(ind: str) -> bool:
    return INDICADORES[ind][1] is not None


def fmt_num(x) -> str:
    return "—" if pd.isna(x) else f"{x:,.0f}".replace(",", ".")


def fmt_pct(x) -> str:
    return "—" if pd.isna(x) else f"{x:.1f}".replace(".", ",") + " %"


def fmt(ind: str, x) -> str:
    return fmt_pct(x) if es_pct(ind) else fmt_num(x)


# ---------- Datos ----------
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
def geo() -> dict:
    return json.loads(GEOJSON.read_text(encoding="utf-8"))


@st.cache_data
def nombres_provincia() -> dict:
    """Nombres de provincia de 2025 para usarlos igual en los tres años."""
    return cargar("2025").groupby("cod_prov")["provincia"].first().to_dict()


def calcular(g: pd.DataFrame) -> pd.DataFrame:
    for ind, (num, den) in INDICADORES.items():
        g[ind] = g[num] if den is None else 100 * g[num] / g[den]
    return g


def agregar(d: pd.DataFrame, claves: list) -> pd.DataFrame:
    return calcular(d.groupby(claves, as_index=False)[CONTEOS].sum(min_count=1))


def total(d: pd.DataFrame) -> pd.Series:
    return calcular(d[CONTEOS].sum(min_count=1).to_frame().T).iloc[0]


# ---------- Componentes ----------
def mapa(prov: pd.DataFrame, ind: str, seleccion: str | None) -> go.Figure:
    # Mapa vectorial sin teselas externas: fondo blanco, solo los límites provinciales
    fig = px.choropleth_map(
        prov, geojson=geo(), locations="cod_prov", featureidkey="properties.cod_prov",
        color=ind, color_continuous_scale="Blues", hover_name="Provincia",
        custom_data=["texto", "region"], map_style="white-bg",
        center={"lat": -9.3, "lon": -74.9}, zoom=4.55, opacity=0.95,
    )
    fig.update_traces(marker_line_color="white", marker_line_width=0.5,
                      hovertemplate="<b>%{hovertext}</b> · %{customdata[1]}<br>%{customdata[0]}<extra></extra>")
    if seleccion:
        fila = prov[prov["cod_prov"] == seleccion]
        fig.add_trace(go.Choroplethmap(
            geojson=geo(), locations=fila["cod_prov"], featureidkey="properties.cod_prov",
            z=[1] * len(fila), colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
            showscale=False, marker_line_color="#B23A2E", marker_line_width=3, hoverinfo="skip",
        ))
    fig.update_layout(
        height=680, margin=dict(l=0, r=0, t=0, b=0), separators=",.",
        coloraxis_colorbar=dict(title=None, orientation="h", y=-0.02, x=0.5, xanchor="center",
                                len=0.6, thickness=10, ticksuffix=" %" if es_pct(ind) else ""),
    )
    return fig


def nota_carmen_alto(anio: str, d: pd.DataFrame):
    if anio == "2007":
        st.warning(
            "**Huamanga sin Carmen Alto.** En 2007 no se censó Carmen Alto, que en 2017 tenía el 10 % "
            "de la población de Huamanga. Al comparar con 2017 o 2025, réstale Carmen Alto a esos años "
            "(tal cual, Huamanga crece 27,5 % entre 2007 y 2017; sin Carmen Alto, 14,7 %)."
        )
    else:
        ca = d.loc[d["ubigeo"] == "050104", "pob_censada"].sum()
        hua = d.loc[d["cod_prov"] == "0501", "pob_censada"].sum()
        st.info(
            f"**Huamanga incluye Carmen Alto** ({fmt_num(ca)} hab., {fmt_pct(100 * ca / hua)} de la "
            "provincia), que no se censó en 2007. Para comparar con 2007, réstalo."
        )


def panel(anio: str, d: pd.DataFrame, prov: pd.DataFrame, ind: str, seleccion: str | None):
    peru = total(d)
    if seleccion:
        fila = prov[prov["cod_prov"] == seleccion].iloc[0]
        st.markdown(f"### {fila['Provincia']}")
        st.caption(f"Provincia · {fila['region']}")
        datos = fila
    else:
        st.markdown("### Perú")
        st.caption("Haz clic en una provincia del mapa o búscala abajo.")
        datos = peru

    c1, c2 = st.columns(2)
    delta = None
    if seleccion and es_pct(ind):
        delta = f"{datos[ind] - peru[ind]:+.1f} pp vs. Perú".replace(".", ",")
    c1.metric(ind, fmt(ind, datos[ind]), delta, delta_color="off")
    c2.metric("Población censada", fmt_num(datos["pob_censada"]))
    if seleccion == "0501":
        nota_carmen_alto(anio, d)

    comp = pd.DataFrame({
        "Indicador": [i for i in INDICADORES if es_pct(i)],
        "Selección" if seleccion else "Perú": [fmt_pct(datos[i]) for i in INDICADORES if es_pct(i)],
    })
    if seleccion:
        comp["Perú"] = [fmt_pct(peru[i]) for i in INDICADORES if es_pct(i)]
    st.dataframe(comp, hide_index=True, use_container_width=True, height=35 * (len(comp) + 1) + 2)

    if seleccion:
        dist = calcular(d[d["cod_prov"] == seleccion].copy())
        tabla = pd.DataFrame({"Distrito": dist["distrito"],
                              "Población": dist["pob_censada"].map(fmt_num),
                              ind: dist[ind].map(lambda x: fmt(ind, x))})
        st.markdown(f"**Distritos ({len(tabla)})**")
        st.dataframe(tabla.sort_values("Distrito"), hide_index=True, use_container_width=True)


def pestania(anio: str, ind: str):
    d = cargar(anio)
    prov = agregar(d, ["cod_prov", "region"])
    prov["Provincia"] = prov["cod_prov"].map(nombres_provincia())
    prov["texto"] = prov[ind].map(lambda x: fmt(ind, x))

    titulo_notas = "Notas de este censo" + (" · Carmen Alto no se censó" if anio == "2007" else "")
    with st.expander(titulo_notas):
        for n in NOTAS_ANIO[anio]:
            st.markdown(f"- {n}")

    clave_sel = f"sel_{anio}"
    clave_mapa_previa = f"mapa_previo_{anio}"
    opciones = ["Perú (todas)"] + sorted(
        prov["cod_prov"], key=lambda c: nombres_provincia().get(c, ""))
    etiquetas = {c: f"{nombres_provincia().get(c, c)} ({prov.set_index('cod_prov').at[c, 'region']})"
                 for c in opciones[1:]}

    izq, der = st.columns([3, 2], gap="large")
    with izq:
        seleccion = st.session_state.get(clave_sel)
        seleccion = None if seleccion in (None, "Perú (todas)") else seleccion
        evento = st.plotly_chart(mapa(prov, ind, seleccion), use_container_width=True,
                                 on_select="rerun", selection_mode="points", key=f"mapa_{anio}",
                                 config={"displayModeBar": False, "scrollZoom": True})
        puntos = evento.selection.points if evento and evento.selection else []
        clic = puntos[0].get("location") if puntos else None
        # Solo aplicar el clic si es nuevo (si no, el selector manda)
        if clic and clic != st.session_state.get(clave_mapa_previa):
            st.session_state[clave_mapa_previa] = clic
            st.session_state[clave_sel] = clic
            st.rerun()
    with der:
        st.selectbox("Buscar provincia", opciones, key=clave_sel,
                     format_func=lambda c: etiquetas.get(c, c))
        panel(anio, d, prov, ind, seleccion)

    with st.expander("Ranking por departamento (Lima Metropolitana separada)"):
        reg = agregar(d, ["region"]).sort_values(ind)
        fig = px.bar(reg, x=ind, y="region", orientation="h",
                     text=reg[ind].map(lambda x: fmt(ind, x)), color_discrete_sequence=[AZUL])
        fig.update_traces(textposition="outside", cliponaxis=False, hoverinfo="skip")
        fig.update_layout(height=26 * len(reg) + 60, margin=dict(l=0, r=40, t=10, b=0),
                          xaxis_title=None, yaxis_title=None, separators=",.")
        st.plotly_chart(fig, use_container_width=True, key=f"ranking_{anio}",
                        config={"displayModeBar": False})


# ---------- Página ----------
st.set_page_config(page_title="Censos del Perú", layout="wide", initial_sidebar_state="collapsed")
st.markdown(
    "<style>.block-container{padding-top:1.5rem;padding-bottom:1rem;max-width:1400px}"
    "h1{font-size:1.8rem !important}</style>", unsafe_allow_html=True)

st.title("Censos del Perú 2007 · 2017 · 2025")
indicador = st.selectbox("Indicador", list(INDICADORES), label_visibility="collapsed")

for tab, anio in zip(st.tabs(ANIOS), ANIOS):
    with tab:
        pestania(anio, indicador)

st.caption(
    "Fuentes: 2007 y 2017, bases REDATAM completas (CELADE/CEPAL, validadas por el INEI); 2025, "
    "tabulados distritales del INEI. Límites provinciales: Geoservidor MINAM (vía "
    "github.com/juaneladio/peru-geojson). Porcentajes calculados sumando los conteos de los distritos. "
    "[Documentación](https://github.com/ulisesrodas/censosperu/tree/main/docs)"
)

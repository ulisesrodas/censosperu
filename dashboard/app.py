"""Dashboard de los censos de Perú 2007, 2017 y 2025.

Mapa interactivo por provincia: al hacer clic en una provincia se muestran sus indicadores
y los de sus distritos. Lee las tablas distritales de outputs/tables/ (R/07_tabla_distrital.R)
y los límites provinciales de dashboard/data/peru_provincias.geojson.

Ejecutar desde la raíz del proyecto:
    streamlit run dashboard/app.py
"""

import json
import math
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
# Nombres cortos para la tabla de comparación
CORTOS = {
    "% población rural": "Rural", "% población de 0 a 14 años": "0 a 14 años",
    "% población de 15 a 64 años": "15 a 64 años", "% población de 65 años y más": "65 años y más",
    "% lengua materna indígena (3+ años)": "Lengua indígena", "% analfabetismo (15+ años)": "Analfabetismo",
    "% con educación superior (25+ años)": "Educación superior", "% afiliados al SIS": "SIS",
    "% afiliados a EsSalud": "EsSalud", "% viviendas sin agua por red pública": "Viviendas sin agua",
    "% viviendas sin desagüe por red pública": "Viviendas sin desagüe",
    "% viviendas sin electricidad por red pública": "Viviendas sin electricidad",
    "% hogares con teléfono celular": "Hogares con celular", "% hogares con internet": "Hogares con internet",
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


NOTAS_MAPA_DISTRITAL = {
    "2007": [
        "**Mapa distrital:** se usan los límites censales actuales del INEI. Los 54 distritos creados "
        "después de 2007 se dibujan unidos al distrito del que se separaron, que es como existían ese año.",
        "La zona de Satipo registrada como \"Temporal por límites\" (23.228 personas) no tiene polígono: "
        "cuenta en los totales, pero no aparece en el mapa.",
    ],
    "2017": ["**Mapa distrital:** los 16 distritos creados después de 2017 se dibujan unidos al "
             "distrito del que se separaron."],
    "2025": ["**Mapa distrital:** Sangani, Alto Trujillo y Santa Rosa de Loreto, creados muy "
             "recientemente, aún no tienen polígono: cuentan en los totales, pero no aparecen en el mapa."],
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
def geo(nivel: str, anio: str) -> dict:
    """Límites: departamentos y provincias (iguales en los tres años) o distritos del censo elegido."""
    archivo = {"Departamentos": GEOJSON.parent / "peru_departamentos.geojson", "Provincias": GEOJSON,
               "Distritos": GEOJSON.parent / f"distritos_{anio}.geojson"}[nivel]
    return json.loads(archivo.read_text(encoding="utf-8"))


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


# Propiedad del GeoJSON que identifica cada unidad
CLAVE = {"Departamentos": "region", "Provincias": "cod_prov", "Distritos": "ubigeo"}


def unidades(d: pd.DataFrame, nivel: str, ind: str) -> pd.DataFrame:
    """Tabla de departamentos, provincias o distritos con columnas comunes: codigo, nombre, contexto."""
    if nivel == "Departamentos":
        u = agregar(d, ["region"])
        u["codigo"] = u["region"]
        u["nombre"] = u["region"]
        u["contexto"] = "Perú"
    elif nivel == "Provincias":
        u = agregar(d, ["cod_prov", "region"])
        u["codigo"] = u["cod_prov"]
        u["nombre"] = u["cod_prov"].map(nombres_provincia())
        u["contexto"] = u["region"]
    else:
        u = calcular(d.copy())
        u["codigo"] = u["ubigeo"]
        u["nombre"] = u["distrito"]
        u["contexto"] = u["cod_prov"].map(nombres_provincia()) + ", " + u["region"]
    u["texto"] = u[ind].map(lambda x: fmt(ind, x))
    return u


def encuadre(g: dict, nivel: str, codigo: str | None) -> tuple[dict, float]:
    """Centro y zoom del mapa: todo el Perú, o acercado a la unidad seleccionada."""
    if not codigo:
        return {"lat": -9.3, "lon": -74.9}, 4.55
    feat = next((f for f in g["features"] if f["properties"][CLAVE[nivel]] == codigo), None)
    if feat is None:
        return {"lat": -9.3, "lon": -74.9}, 4.55
    xs, ys = [], []

    def recorrer(c):
        if isinstance(c[0], (int, float)):
            xs.append(c[0]); ys.append(c[1])
        else:
            for x in c:
                recorrer(x)
    recorrer(feat["geometry"]["coordinates"])
    ancho, alto = max(max(xs) - min(xs), 0.02), max(max(ys) - min(ys), 0.02)
    # MapLibre: el mundo mide 512 * 2^zoom píxeles; el mapa ~760 x 680 px
    zoom = min(math.log2(760 * 360 / (512 * ancho)), math.log2(680 * 170 / (512 * alto)))
    zoom -= 0.7 if nivel == "Departamentos" else 1.5
    return {"lat": (min(ys) + max(ys)) / 2, "lon": (min(xs) + max(xs)) / 2}, max(4.55, min(zoom, 11))


# ---------- Componentes ----------
def mapa(u: pd.DataFrame, nivel: str, anio: str, ind: str, seleccion: str | None) -> go.Figure:
    g = geo(nivel, anio)
    clave = f"properties.{CLAVE[nivel]}"
    centro, zoom = encuadre(g, nivel, seleccion)
    # Mapa vectorial sin teselas externas: fondo blanco, solo los límites
    fig = px.choropleth_map(
        u, geojson=g, locations="codigo", featureidkey=clave,
        color=ind, color_continuous_scale="Blues", hover_name="nombre",
        custom_data=["texto", "contexto"], map_style="white-bg",
        center=centro, zoom=zoom, opacity=0.95,
    )
    fig.update_traces(marker_line_color="white", marker_line_width={"Departamentos": 1, "Provincias": 0.5}.get(nivel, 0.2),
                      hovertemplate="<b>%{hovertext}</b> · %{customdata[1]}<br>%{customdata[0]}<extra></extra>")
    # Polígonos sin dato ese año (p. ej. Carmen Alto en 2007), en gris
    sin_dato = [f["properties"]["ubigeo"] for f in g["features"]
                if nivel == "Distritos" and not f["properties"].get("con_dato", True)]
    if sin_dato:
        fig.add_trace(go.Choroplethmap(
            geojson=g, locations=sin_dato, featureidkey=clave, z=[0] * len(sin_dato),
            colorscale=[[0, "#D9D9D9"], [1, "#D9D9D9"]], showscale=False, marker_line_width=0.2,
            hovertemplate="<b>Carmen Alto</b><br>No se censó en 2007<extra></extra>",
        ))
    if seleccion:
        fig.add_trace(go.Choroplethmap(
            geojson=g, locations=[seleccion], featureidkey=clave, z=[1],
            colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
            showscale=False, marker_line_color="#B23A2E", marker_line_width=3, hoverinfo="skip",
        ))
    fig.update_layout(
        height=720, margin=dict(l=0, r=0, t=0, b=64), separators=",.",
        coloraxis_colorbar=dict(title=None, orientation="h", y=-0.075, x=0.5, xanchor="center",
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


def panel(anio: str, d: pd.DataFrame, u: pd.DataFrame, nivel: str, ind: str, seleccion: str | None):
    peru = total(d)
    fila = u[u["codigo"] == seleccion].iloc[0] if seleccion else None
    if fila is not None:
        st.markdown(f"### {fila['nombre']}")
        st.caption({"Departamentos": "Departamento", "Provincias": "Provincia · " + fila["contexto"],
                    "Distritos": "Distrito · " + fila["contexto"]}[nivel])
        datos = fila
    else:
        st.markdown("### Perú")
        unidad = {"Departamentos": "un departamento", "Provincias": "una provincia",
                  "Distritos": "un distrito"}[nivel]
        st.caption(f"Haz clic en {unidad} del mapa o búscalo arriba.")
        datos = peru

    c1, c2 = st.columns(2)
    delta = None
    if fila is not None and es_pct(ind):
        delta = f"{datos[ind] - peru[ind]:+.1f} pp vs. Perú".replace(".", ",")
    c1.metric(ind, fmt(ind, datos[ind]), delta, delta_color="off")
    c2.metric("Población censada", fmt_num(datos["pob_censada"]))

    cod_prov = None
    if fila is not None and nivel != "Departamentos":
        cod_prov = fila["codigo"] if nivel == "Provincias" else fila["cod_prov"]
    if cod_prov == "0501" or (fila is not None and fila["codigo"] == "Ayacucho"):
        nota_carmen_alto(anio, d)

    pcts = [i for i in INDICADORES if es_pct(i)]
    comp = pd.DataFrame({"% de…": [CORTOS[i] for i in pcts]})
    if fila is not None:
        comp[fila["nombre"]] = [fmt_pct(datos[i]) for i in pcts]
        if nivel == "Distritos":
            provincia = total(d[d["cod_prov"] == cod_prov])
            comp["Provincia"] = [fmt_pct(provincia[i]) for i in pcts]
    comp["Perú"] = [fmt_pct(peru[i]) for i in pcts]
    st.dataframe(comp, hide_index=True, width="stretch", height=35 * (len(comp) + 1) + 2)

    if fila is not None and nivel == "Departamentos":
        pv = agregar(d[d["region"] == fila["codigo"]], ["cod_prov"])
        tabla = pd.DataFrame({"Provincia": pv["cod_prov"].map(nombres_provincia()),
                              "Población": pv["pob_censada"].map(fmt_num),
                              ind: pv[ind].map(lambda x: fmt(ind, x))})
        st.markdown(f"**Provincias ({len(tabla)})**")
        st.dataframe(tabla.sort_values("Provincia"), hide_index=True, width="stretch")

    if fila is not None and nivel == "Provincias":
        dist = calcular(d[d["cod_prov"] == cod_prov].copy())
        tabla = pd.DataFrame({"Distrito": dist["distrito"],
                              "Población": dist["pob_censada"].map(fmt_num),
                              ind: dist[ind].map(lambda x: fmt(ind, x))})
        st.markdown(f"**Distritos ({len(tabla)})**")
        st.dataframe(tabla.sort_values("Distrito"), hide_index=True, width="stretch")


def pestania(anio: str, ind: str, nivel: str):
    d = cargar(anio)
    u = unidades(d, nivel, ind)

    titulo_notas = "Notas de este censo" + (" · Carmen Alto no se censó" if anio == "2007" else "")
    with st.expander(titulo_notas):
        for n in NOTAS_ANIO[anio]:
            st.markdown(f"- {n}")
        if nivel == "Distritos":
            for n in NOTAS_MAPA_DISTRITAL[anio]:
                st.markdown(f"- {n}")

    clave_sel = f"sel_{nivel}_{anio}"
    clave_mapa_previa = f"mapa_previo_{nivel}_{anio}"
    singular = {"Departamentos": "departamento", "Provincias": "provincia", "Distritos": "distrito"}[nivel]
    u_orden = u.sort_values(["nombre", "contexto"])
    opciones = ["Perú (todo)"] + list(u_orden["codigo"])
    if nivel == "Departamentos":
        etiquetas = dict(zip(u_orden["codigo"], u_orden["nombre"]))
    else:
        etiquetas = dict(zip(u_orden["codigo"], u_orden["nombre"] + " (" + u_orden["contexto"] + ")"))

    izq, der = st.columns([3, 2], gap="large")
    with izq:
        seleccion = st.session_state.get(clave_sel)
        seleccion = None if seleccion in (None, "Perú (todo)") else seleccion
        evento = st.plotly_chart(mapa(u, nivel, anio, ind, seleccion), width="stretch",
                                 on_select="rerun", selection_mode="points",
                                 key=f"mapa_{nivel}_{anio}",
                                 config={"displayModeBar": False, "scrollZoom": True})
        puntos = evento.selection.points if evento and evento.selection else []
        clic = puntos[0].get("location") if puntos else None
        # Solo aplicar el clic si es nuevo y tiene datos (si no, el buscador manda)
        if clic and clic in etiquetas and clic != st.session_state.get(clave_mapa_previa):
            st.session_state[clave_mapa_previa] = clic
            st.session_state[clave_sel] = clic
            st.rerun()
    with der:
        st.selectbox(f"Buscar {singular}", opciones, key=clave_sel,
                     format_func=lambda c: etiquetas.get(c, c))
        panel(anio, d, u, nivel, ind, seleccion)

    with st.expander("Ranking por departamento (Lima Metropolitana separada)"):
        reg = agregar(d, ["region"]).sort_values(ind)
        fig = px.bar(reg, x=ind, y="region", orientation="h",
                     text=reg[ind].map(lambda x: fmt(ind, x)), color_discrete_sequence=[AZUL])
        fig.update_traces(textposition="outside", cliponaxis=False, hoverinfo="skip")
        fig.update_layout(height=26 * len(reg) + 60, margin=dict(l=0, r=40, t=10, b=0),
                          xaxis_title=None, yaxis_title=None, separators=",.")
        st.plotly_chart(fig, width="stretch", key=f"ranking_{nivel}_{anio}",
                        config={"displayModeBar": False})


# ---------- Página ----------
st.set_page_config(page_title="Censos del Perú", layout="wide", initial_sidebar_state="collapsed")
st.markdown(
    "<style>.block-container{padding-top:1.5rem;padding-bottom:1rem;max-width:1400px}"
    "h1{font-size:1.8rem !important}</style>", unsafe_allow_html=True)

st.title("Censos del Perú 2007 · 2017 · 2025")
c_ind, c_niv = st.columns([3, 2])
indicador = c_ind.selectbox("Indicador", list(INDICADORES), label_visibility="collapsed")
nivel = c_niv.segmented_control("Nivel", ["Departamentos", "Provincias", "Distritos"],
                                default="Departamentos", label_visibility="collapsed") or "Departamentos"

for tab, anio in zip(st.tabs(ANIOS), ANIOS):
    with tab:
        pestania(anio, indicador, nivel)

st.caption(
    "Fuentes: 2007 y 2017, bases REDATAM completas (CELADE/CEPAL, validadas por el INEI); 2025, "
    "tabulados distritales del INEI. Departamentos: Lima Metropolitana (provincia de Lima) separada "
    "del resto de Lima. Límites distritales: límites censales del INEI "
    "(vía github.com/swamperu/peru-ugel-geojson); provinciales: Geoservidor MINAM "
    "(vía github.com/juaneladio/peru-geojson). Porcentajes calculados sumando los conteos de los "
    "distritos. [Documentación](https://github.com/ulisesrodas/censosperu/tree/main/docs)"
)

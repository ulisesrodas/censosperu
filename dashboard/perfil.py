"""Página del dashboard: perfil censal de los distritos según el resultado de Fuerza Popular.

Cruza los resultados de Fuerza Popular por distrito (fp_resultados_distrital.csv) con los
indicadores de los censos 2007, 2017 y 2025 (censo_<año>_distrital.csv), usando el ubigeo del INEI.
"""

import plotly.colors as pc
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from comun import DIR_TABLAS, agregar_territorio, encuadre, fmt_pct, geo

# Cada elección se compara con el censo más cercano
PARES = [("2011", "2007"), ("2016", "2017"), ("2021", "2025")]
CENSOS = ["2007", "2017", "2025"]
NARANJA, GRIS = "#E8730C", "#94A3B8"
# En 2011 Putumayo tenía códigos de Maynas: sus datos se dibujan sobre los distritos actuales
PUTUMAYO_2007 = {"160109": ["160801", "160802", "160804"], "160114": ["160803"]}
FILTROS = ["Todos", "Donde ganó FP", "Donde no ganó"]
COLORES_GRUPO = {"Ganó las 3 veces": "#8C2D04", "Ganó 1 o 2 veces": "#F4A261", "Nunca ganó": GRIS}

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
}

NARRATIVA = """
**Qué muestra.** Esta página cruza los resultados de Fuerza Popular con los censos de población
para ver **cómo son los distritos donde ganó y donde no ganó**. Cada elección se compara con el
censo más cercano: 2011 con el censo de 2007, 2016 con el de 2017 y 2021 con el de 2025.

**Cómo recorrerla.** Elige un indicador y, si quieres, un departamento. El mapa muestra el
indicador en cada distrito según el censo de la elección elegida; con el filtro puedes ver solo
los distritos donde Fuerza Popular fue la lista más votada, o solo donde no lo fue, y debajo
aparece el valor de cada grupo. El gráfico de la derecha sigue a los mismos distritos en los tres
censos, separados según cuántas veces ganó (las tres, una o dos, o ninguna), para ver cómo
evolucionaron.

**Dos formas de resumir.** *Personas* calcula el porcentaje sobre toda la población del grupo, así
que los distritos más poblados (por ejemplo, los de Lima) pesan más. *Distrito típico* usa la
mediana de los distritos del grupo: cada distrito cuenta igual. Si ambas formas dan resultados
distintos, es señal de que unos pocos distritos grandes marcan la diferencia.

**Una precaución al leerla.** Estos datos describen distritos, no a los votantes: que un distrito
sea más rural y que ahí gane Fuerza Popular no significa que las personas rurales voten por ella.
Tampoco muestran causas, solo asociaciones.
"""

NOTAS = [
    "**Ganó** = Fuerza Popular fue la lista más votada del distrito en la primera vuelta. Los empates "
    "cuentan como no ganados.",
    "Los años no coinciden exactamente: 2011 se compara con un censo de 4 años antes y 2021 con uno de "
    "4 años después.",
    "La evolución usa solo los 1.830 distritos con resultados en las tres elecciones y datos en los "
    "tres censos. Algunos cambiaron de territorio al crearse distritos nuevos dentro de ellos.",
    "El censo 2025 es de derecho (residencia habitual) y los de 2007 y 2017 de hecho; en 2025 la "
    "lengua materna es una aproximación y el internet es solo fijo. Carmen Alto (Ayacucho) no se censó "
    "en 2007.",
]


# ---------- Datos ----------
@st.cache_data
def cargar() -> tuple[pd.DataFrame, dict]:
    fp = agregar_territorio(pd.read_csv(DIR_TABLAS / "fp_resultados_distrital.csv",
                                        dtype={"ubigeo": str}, encoding="utf-8-sig"))
    censos = {a: pd.read_csv(DIR_TABLAS / f"censo_{a}_distrital.csv", dtype={"ubigeo": str},
                             encoding="utf-8-sig") for a in CENSOS}
    # Grupo según cuántas veces ganó (solo distritos con resultados en las tres elecciones y en los tres censos)
    res = fp[["fp_2011", "fp_2016", "fp_2021"]]
    victorias = (res == "GANA").sum(axis=1)
    en_censos = fp["ubigeo"].isin(set.intersection(*(set(c["ubigeo"]) for c in censos.values())))
    fp["grupo"] = victorias.map({3: "Ganó las 3 veces", 2: "Ganó 1 o 2 veces", 1: "Ganó 1 o 2 veces",
                                 0: "Nunca ganó"}).where(res.notna().all(axis=1) & en_censos)
    return fp, censos


def resumir(df: pd.DataFrame, ind: str, modo: str) -> float:
    num, den = INDICADORES[ind]
    if df.empty:
        return float("nan")
    if modo == "Personas":
        return 100 * df[num].sum() / df[den].sum()
    return (100 * df[num] / df[den].where(df[den] > 0)).median()


# ---------- Página ----------
st.title("Perfil censal de los distritos")
st.caption("Cómo son los distritos donde ganó y donde no ganó Fuerza Popular, según los censos de "
           "2007, 2017 y 2025.")

fp, censos = cargar()
c1, c2, c3 = st.columns([3, 2, 2])
indicador = c1.selectbox("Indicador", list(INDICADORES), key="perfil_indicador")
ambito = c2.selectbox("Ámbito", ["Perú"] + sorted(fp["region"].dropna().unique()), key="perfil_ambito")
modo = c3.segmented_control("Resumir por", ["Personas", "Distrito típico"], default="Personas",
                            key="perfil_modo") or "Personas"

with st.expander("Cómo leer esta página"):
    st.markdown(NARRATIVA)
    st.markdown("**Notas técnicas**\n\n" + "\n".join(f"- {n}" for n in NOTAS))

base = fp if ambito == "Perú" else fp[fp["region"] == ambito]
sufijo = "" if ambito == "Perú" else f" · {ambito}"

# 1) Ganó vs. no ganó en cada elección
filas = []
for eleccion, censo in PARES:
    m = base[base[f"fp_{eleccion}"].notna()][["ubigeo", f"fp_{eleccion}"]].merge(censos[censo], on="ubigeo")
    gano = m[f"fp_{eleccion}"] == "GANA"
    for nombre, sub in (("Ganó", m[gano]), ("No ganó", m[~gano])):
        filas.append({"Elección": f"{eleccion}<br>(censo {censo})", "Resultado": nombre,
                      "valor": resumir(sub, indicador, modo), "distritos": len(sub)})
t1 = pd.DataFrame(filas)

def mapa_indicador(m: pd.DataFrame, ind: str, ambito: str) -> go.Figure:
    """Mapa distrital del indicador; los distritos sin dato o fuera del filtro van en gris."""
    g = geo("Distritos")
    validos = m["valor"].dropna()
    lo, hi = (validos.quantile(0.02), validos.quantile(0.98)) if len(validos) else (0, 100)
    hi = max(hi, lo + 1)
    gris = lo - (hi - lo) * 0.06            # valor reservado para "sin dato / fuera del filtro"
    z = m["valor"].clip(lo, hi).where(m["mostrar"]).fillna(gris)
    corte = (lo - gris) / (hi - gris)
    azules = pc.sample_colorscale(pc.get_colorscale("Blues"), [min(1.0, 0.08 + 0.92 * k / 10) for k in range(11)])
    escala = [[0, "#E5E7EB"], [corte * 0.999, "#E5E7EB"]] + \
             [[corte + (1 - corte) * k / 10, c] for k, c in enumerate(azules)]
    if ambito == "Perú":
        centro, zoom = encuadre(g, "Distritos", None)
    else:
        centro, zoom = encuadre(geo("Departamentos"), "Departamentos", ambito)
    marcas = [round(lo + (hi - lo) * k / 4, 1) for k in range(5)]
    fig = go.Figure(go.Choroplethmap(
        geojson=g, locations=m["codigo"], featureidkey="properties.ubigeo", z=z,
        zmin=gris, zmax=hi, colorscale=escala, marker_line_color="white", marker_line_width=0.2,
        marker_opacity=0.95, customdata=m[["distrito", "contexto", "texto"]],
        hovertemplate="<b>%{customdata[0]}</b> · %{customdata[1]}<br>%{customdata[2]}<extra></extra>",
        colorbar=dict(orientation="h", y=-0.06, x=0.5, xanchor="center", len=0.6, thickness=10,
                      tickvals=marcas, ticktext=[fmt_pct(v) for v in marcas]),
    ))
    fig.update_layout(height=560, margin=dict(l=0, r=0, t=0, b=40), separators=",.",
                      map=dict(style="white-bg", center=centro, zoom=zoom))
    return fig


izq, der = st.columns(2, gap="large")
with izq:
    st.markdown(f"**{indicador} por distrito{sufijo}**")
    k1, k2 = st.columns([2, 3])
    eleccion_mapa = k1.segmented_control("Elección", [e for e, _ in PARES], default="2016",
                                         key="perfil_mapa_eleccion") or "2016"
    filtro = k2.segmented_control("Distritos", FILTROS, default="Todos",
                                  key="perfil_mapa_filtro") or "Todos"
    censo_mapa = dict(PARES)[eleccion_mapa]
    num, den = INDICADORES[indicador]
    c = censos[censo_mapa].copy()
    c["codigo"] = c["ubigeo"]
    if censo_mapa == "2007":
        extra = [c[c["ubigeo"] == viejo].assign(codigo=n) for viejo, nuevos in PUTUMAYO_2007.items()
                 for n in nuevos]
        c = pd.concat([c[~c["ubigeo"].isin(PUTUMAYO_2007)]] + extra)
    c["valor"] = 100 * c[num] / c[den].where(c[den] > 0)
    m = c.merge(fp[["ubigeo", f"fp_{eleccion_mapa}", "region"]], on="ubigeo", how="left")
    m["contexto"] = m["provincia"] + ", " + m["region"].fillna(m["departamento"])
    resultado = m[f"fp_{eleccion_mapa}"].map({"GANA": "Ganó", "NO GANA": "No ganó", "EMPATE": "Empate"})
    m["texto"] = (indicador + ": " + m["valor"].map(fmt_pct) + "<br>Fuerza Popular " + eleccion_mapa
                  + ": " + resultado.fillna("sin resultados"))
    m["mostrar"] = {"Todos": True, "Donde ganó FP": resultado.eq("Ganó"),
                    "Donde no ganó": resultado.isin(["No ganó", "Empate"])}[filtro]
    if ambito != "Perú":  # solo se colorean los distritos del departamento elegido
        m["mostrar"] = m["mostrar"] & m["region"].eq(ambito)
    # Polígonos sin datos en este censo (distritos creados después): en gris, sin huecos
    ids = {f["properties"]["ubigeo"] for f in geo("Distritos")["features"]}
    faltan = fp[fp["ubigeo"].isin(ids - set(m["codigo"]))]
    if len(faltan):
        m = pd.concat([m, pd.DataFrame({
            "codigo": faltan["ubigeo"], "distrito": faltan["distrito"],
            "contexto": faltan["provincia"] + ", " + faltan["region"],
            "texto": f"Sin datos en el censo {censo_mapa}", "valor": float("nan"), "mostrar": False})])
    st.plotly_chart(mapa_indicador(m, indicador, ambito), width="stretch",
                    config={"displayModeBar": False, "scrollZoom": True}, key="perfil_mapa")
    fila = t1[t1["Elección"].str.startswith(eleccion_mapa)].set_index("Resultado")

    def grupo_txt(resultado: str, descripcion: str) -> str:
        n = int(fila.at[resultado, "distritos"])
        if n == 0:
            return f"no hay distritos {descripcion}"
        return f"{fmt_pct(fila.at[resultado, 'valor'])} en {'el' if n == 1 else 'los'} {n} " \
               f"distrito{'' if n == 1 else 's'} {descripcion}"
    st.caption(
        f"Censo {censo_mapa}. {indicador}{sufijo}: "
        f"{grupo_txt('Ganó', f'donde ganó Fuerza Popular en {eleccion_mapa}')} y "
        f"{grupo_txt('No ganó', 'donde no ganó')} "
        f"({'sobre toda la población' if modo == 'Personas' else 'distrito típico'}). "
        "En gris: distritos fuera del filtro, de otros departamentos o sin datos.")

# 2) Evolución en los tres censos según cuántas veces ganó
filas = []
comp = base[base["grupo"].notna()]
for censo in CENSOS:
    m = comp[["ubigeo", "grupo"]].merge(censos[censo], on="ubigeo")
    for grupo in COLORES_GRUPO:
        sub = m[m["grupo"] == grupo]
        filas.append({"Censo": censo, "Grupo": grupo, "valor": resumir(sub, indicador, modo),
                      "distritos": len(sub)})
t2 = pd.DataFrame(filas)

with der:
    st.markdown(f"**Evolución de {indicador[0].lower() + indicador[1:]} según cuántas veces ganó{sufijo}**")
    fig = px.line(t2.dropna(subset=["valor"]), x="Censo", y="valor", color="Grupo", markers=True,
                  color_discrete_map=COLORES_GRUPO, category_orders={"Grupo": list(COLORES_GRUPO)},
                  custom_data=["distritos"])
    fig.update_traces(line_width=3, marker_size=9,
                      hovertemplate="Censo %{x}<br>%{y:.1f} %<br>%{customdata[0]} distritos<extra></extra>")
    fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0), separators=",.",
                      yaxis=dict(title=None, ticksuffix=" %", rangemode="tozero"),
                      xaxis=dict(title=None, type="category"),
                      legend=dict(title=None, orientation="h", y=-0.15, x=0.5, xanchor="center"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key="perfil_lineas")
    n = t2[t2["Censo"] == "2007"].set_index("Grupo")["distritos"]
    st.caption("Distritos: " + " · ".join(f"{g.lower()}: {int(n.get(g, 0))}" for g in COLORES_GRUPO))

# Aviso si algún grupo tiene muy pocos distritos
pocos = pd.concat([t1[["distritos"]], t2[["distritos"]]])
if (pocos["distritos"].between(1, 4)).any() or (pocos["distritos"] == 0).any():
    st.warning("Algún grupo tiene menos de 5 distritos en este ámbito: sus porcentajes pueden variar "
               "mucho por un solo distrito. Interprétalos con cuidado.")

# 3) Todos los indicadores, para una elección
with st.expander("Ver todos los indicadores en una elección"):
    eleccion = st.segmented_control("Elección", [e for e, _ in PARES], default="2016",
                                    key="perfil_eleccion") or "2016"
    censo = dict(PARES)[eleccion]
    m = base[base[f"fp_{eleccion}"].notna()][["ubigeo", f"fp_{eleccion}"]].merge(censos[censo], on="ubigeo")
    gano = m[f"fp_{eleccion}"] == "GANA"
    tabla = pd.DataFrame({
        "Indicador (censo " + censo + ")": list(INDICADORES),
        "Ganó": [resumir(m[gano], i, modo) for i in INDICADORES],
        "No ganó": [resumir(m[~gano], i, modo) for i in INDICADORES],
    })
    tabla["Diferencia (pp)"] = (tabla["Ganó"] - tabla["No ganó"]).map(
        lambda x: "—" if pd.isna(x) else f"{x:+.1f}".replace(".", ","))
    tabla["Ganó"] = tabla["Ganó"].map(fmt_pct)
    tabla["No ganó"] = tabla["No ganó"].map(fmt_pct)
    st.dataframe(tabla, hide_index=True, width="stretch")
    st.caption(f"{int(gano.sum())} distritos donde ganó y {int((~gano).sum())} donde no ganó en {eleccion}. "
               "pp = puntos porcentuales.")

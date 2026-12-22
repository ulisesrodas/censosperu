"""Página del dashboard: perfil censal de los distritos según el resultado de Fuerza Popular.

Cruza los resultados de Fuerza Popular por distrito (fp_resultados_distrital.csv) con los
indicadores de los censos 2007, 2017 y 2025 (censo_<año>_distrital.csv), usando el ubigeo del INEI.
"""

import pandas as pd
import plotly.express as px
import streamlit as st

from comun import DIR_TABLAS, agregar_territorio, fmt_pct

# Cada elección se compara con el censo más cercano
PARES = [("2011", "2007"), ("2016", "2017"), ("2021", "2025")]
CENSOS = ["2007", "2017", "2025"]
NARANJA, GRIS = "#E8730C", "#94A3B8"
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

**Cómo recorrerla.** Elige un indicador y, si quieres, un departamento. El primer gráfico compara,
en cada elección, los distritos donde Fuerza Popular fue la lista más votada con el resto. El
segundo sigue a los mismos distritos en los tres censos, separados según cuántas veces ganó
(las tres, una o dos, o ninguna), para ver cómo evolucionaron.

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

izq, der = st.columns(2, gap="large")
with izq:
    st.markdown(f"**{indicador}: distritos donde ganó y donde no ganó{sufijo}**")
    fig = px.bar(t1, x="Elección", y="valor", color="Resultado", barmode="group",
                 text=t1["valor"].map(fmt_pct), color_discrete_map={"Ganó": NARANJA, "No ganó": GRIS},
                 custom_data=["distritos"])
    fig.update_traces(textposition="outside", cliponaxis=False,
                      hovertemplate="%{x}<br>%{y:.1f} %<br>%{customdata[0]} distritos<extra></extra>")
    fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0), separators=",.",
                      yaxis=dict(title=None, ticksuffix=" %", rangemode="tozero"), xaxis_title=None,
                      legend=dict(title=None, orientation="h", y=-0.15, x=0.5, xanchor="center"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key="perfil_barras")
    st.caption("Distritos: " + " · ".join(
        f"{e}: {int(t1[(t1['Elección'].str.startswith(e)) & (t1['Resultado'] == 'Ganó')]['distritos'].iloc[0])} "
        f"ganados de {int(t1[t1['Elección'].str.startswith(e)]['distritos'].sum())}" for e, _ in PARES))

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

"""Página del dashboard: resultados de Fuerza Popular por distrito (primera vuelta 2011, 2016 y 2021).

Lee outputs/tables/fp_resultados_distrital.csv (dashboard/preparar_fp.py). Para cada departamento o
provincia muestra el porcentaje de sus distritos donde Fuerza Popular fue la lista más votada.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from comun import (CLAVE, DIR_TABLAS, agregar_territorio, encuadre, fmt_pct, geo,
                   nombres_provincia)

ANIOS = ["2011", "2016", "2021"]
TRES = "Los 3 años"
NARANJA = "#E8730C"
ETIQUETA_RESULTADO = {"GANA": "Ganó", "NO GANA": "No ganó", "EMPATE": "Empate"}

NOTAS = [
    "**Ganó** = Fuerza Popular fue la lista más votada del distrito en la **primera vuelta** "
    "presidencial de ese año.",
    "El porcentaje de un departamento o provincia es la proporción de sus distritos donde ganó "
    "Fuerza Popular, entre los distritos con resultados. Los empates cuentan como no ganados.",
    "Distritos sin resultados: 40 en 2011, 22 en 2016 y 2 en 2021. **Los 3 años** considera solo "
    "los 1.834 distritos con resultados en las tres elecciones.",
    "El archivo original usa el ubigeo de RENIEC/ONPE; se convirtió al ubigeo del INEI con una tabla "
    "de equivalencias. Putumayo (Loreto) figura en 2011 con sus códigos anteriores a 2014.",
    "Los distritos creados después de 2021 no tienen resultados.",
]


# ---------- Datos ----------
@st.cache_data
def cargar() -> pd.DataFrame:
    d = pd.read_csv(DIR_TABLAS / "fp_resultados_distrital.csv", dtype={"ubigeo": str},
                    encoding="utf-8-sig")
    d = agregar_territorio(d)
    for a in ANIOS:
        d[f"dato_{a}"] = d[f"fp_{a}"].notna()
        d[f"gana_{a}"] = d[f"fp_{a}"] == "GANA"
    datos = d[[f"dato_{a}" for a in ANIOS]].all(axis=1)
    ganas = d[[f"gana_{a}" for a in ANIOS]]
    d["dato_3"] = datos
    d["gana_3"] = datos & ganas.all(axis=1)
    d["alguna_3"] = datos & ganas.any(axis=1)
    d["nunca_3"] = datos & ~ganas.any(axis=1)
    return d


def clave_tab(tab: str) -> str:
    return "3" if tab == TRES else tab


def resumir(d: pd.DataFrame, claves: list | None, tab: str) -> pd.DataFrame | pd.Series:
    """Distritos con dato, ganados y porcentaje, por unidad (o total si claves es None)."""
    k = clave_tab(tab)
    cols = [f"dato_{k}", f"gana_{k}"] + (["alguna_3", "nunca_3"] if tab == TRES else [])
    g = d[cols].sum() if claves is None else d.groupby(claves, as_index=False)[cols].sum()
    g = g.rename({f"dato_{k}": "con_dato", f"gana_{k}": "ganados"},
                 axis=0 if claves is None else 1)
    g["pct"] = 100 * g["ganados"] / g["con_dato"] if claves is None else \
        (100 * g["ganados"] / g["con_dato"]).where(g["con_dato"] > 0)
    return g


def unidades(d: pd.DataFrame, nivel: str, tab: str) -> pd.DataFrame:
    if nivel == "Departamentos":
        u = resumir(d, ["region"], tab)
        u["codigo"], u["nombre"], u["contexto"] = u["region"], u["region"], "Perú"
    else:
        u = resumir(d, ["cod_prov", "region"], tab)
        u["codigo"] = u["cod_prov"]
        u["nombre"] = u["cod_prov"].map(nombres_provincia())
        u["contexto"] = u["region"]
    u["texto"] = [f"{fmt_pct(p)} ({int(gan)} de {int(n)} distritos)"
                  for p, gan, n in zip(u["pct"], u["ganados"], u["con_dato"])]
    return u


def subconjunto(d: pd.DataFrame, nivel: str, codigo: str) -> pd.DataFrame:
    return d[d["region"] == codigo] if nivel == "Departamentos" else d[d["cod_prov"] == codigo]


# ---------- Componentes ----------
def titulo_indicador(tab: str) -> str:
    if tab == TRES:
        return "% de distritos donde Fuerza Popular ganó en 2011, 2016 y 2021"
    return f"% de distritos donde ganó Fuerza Popular · {tab}"


def mapa(u: pd.DataFrame, nivel: str, seleccion: str | None) -> go.Figure:
    g = geo(nivel)
    clave = f"properties.{CLAVE[nivel]}"
    centro, zoom = encuadre(g, nivel, seleccion)
    fig = px.choropleth_map(
        u, geojson=g, locations="codigo", featureidkey=clave, color="pct",
        color_continuous_scale="Oranges", range_color=[0, 100], hover_name="nombre",
        custom_data=["texto", "contexto"], map_style="white-bg", center=centro, zoom=zoom,
        opacity=0.95,
    )
    fig.update_traces(marker_line_color="white", marker_line_width=1 if nivel == "Departamentos" else 0.5,
                      hovertemplate="<b>%{hovertext}</b> · %{customdata[1]}<br>%{customdata[0]}<extra></extra>")
    if seleccion:
        fig.add_trace(go.Choroplethmap(
            geojson=g, locations=[seleccion], featureidkey=clave, z=[1],
            colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
            showscale=False, marker_line_color="#1F2937", marker_line_width=3, hoverinfo="skip",
        ))
    fig.update_layout(
        height=720, margin=dict(l=0, r=0, t=0, b=64), separators=",.",
        coloraxis_colorbar=dict(title=None, orientation="h", y=-0.075, x=0.5, xanchor="center",
                                len=0.6, thickness=10, ticksuffix=" %"),
    )
    return fig


def panel(d: pd.DataFrame, u: pd.DataFrame, nivel: str, tab: str, seleccion: str | None):
    fila = u[u["codigo"] == seleccion].iloc[0] if seleccion else None
    sub = subconjunto(d, nivel, seleccion) if fila is not None else d
    if fila is not None:
        st.markdown(f"### {fila['nombre']}")
        st.caption("Departamento" if nivel == "Departamentos" else "Provincia · " + fila["contexto"])
    else:
        st.markdown("### Perú")
        unidad = "un departamento" if nivel == "Departamentos" else "una provincia"
        st.caption(f"Haz clic en {unidad} del mapa o búscalo arriba.")

    r = resumir(sub, None, tab)
    c1, c2 = st.columns(2)
    if tab == TRES:
        c1.metric("Ganó en los 3 años", fmt_pct(r["pct"]))
        c2.metric("Distritos", f"{int(r['ganados'])} de {int(r['con_dato'])}")
        st.caption(f"Ganó al menos una vez en {int(r['alguna_3'])} distritos y nunca en "
                   f"{int(r['nunca_3'])}.")
    else:
        c1.metric("Distritos donde ganó", fmt_pct(r["pct"]))
        c2.metric("Distritos", f"{int(r['ganados'])} de {int(r['con_dato'])}")

    # Evolución: selección y Perú en las tres elecciones
    filas_ev = ANIOS + [TRES]
    ev = pd.DataFrame({"Elección": [("● " if t == tab else "") + t for t in filas_ev]})
    if fila is not None:
        ev[fila["nombre"]] = [fmt_pct(resumir(sub, None, t)["pct"]) for t in filas_ev]
    ev["Perú"] = [fmt_pct(resumir(d, None, t)["pct"]) for t in filas_ev]
    st.markdown("**% de distritos donde ganó**")
    st.dataframe(ev, hide_index=True, width="stretch")

    if fila is None:
        return
    if nivel == "Departamentos":
        pv = resumir(sub, ["cod_prov"], tab)
        tabla = pd.DataFrame({
            "Provincia": pv["cod_prov"].map(nombres_provincia()),
            "% ganados": pv["pct"].map(fmt_pct),
            "Distritos": [f"{int(a)} de {int(b)}" for a, b in zip(pv["ganados"], pv["con_dato"])],
        }).sort_values("Provincia")
        st.markdown(f"**Provincias ({len(tabla)})**")
    else:
        tabla = pd.DataFrame({"Distrito": sub["distrito"]})
        for a in ANIOS:
            tabla[a] = sub[f"fp_{a}"].map(ETIQUETA_RESULTADO).fillna("—")
        if tab != TRES:
            tabla[f"% votos FP {tab}"] = sub[f"pct_validos_fp_{tab}"].map(fmt_pct)
        tabla = tabla.sort_values("Distrito")
        st.markdown(f"**Distritos ({len(tabla)})**")
    st.dataframe(tabla, hide_index=True, width="stretch")


def pestania(d: pd.DataFrame, tab: str, nivel: str):
    u = unidades(d, nivel, tab)
    clave_sel = f"fp_sel_{nivel}_{tab}"
    clave_previa = f"fp_mapa_previo_{nivel}_{tab}"
    singular = "departamento" if nivel == "Departamentos" else "provincia"
    u_orden = u.sort_values(["nombre", "contexto"])
    opciones = ["Perú (todo)"] + list(u_orden["codigo"])
    if nivel == "Departamentos":
        etiquetas = dict(zip(u_orden["codigo"], u_orden["nombre"]))
    else:
        etiquetas = dict(zip(u_orden["codigo"], u_orden["nombre"] + " (" + u_orden["contexto"] + ")"))

    izq, der = st.columns([3, 2], gap="large")
    with izq:
        st.markdown(f"**{titulo_indicador(tab)}**")
        seleccion = st.session_state.get(clave_sel)
        seleccion = None if seleccion in (None, "Perú (todo)") else seleccion
        evento = st.plotly_chart(mapa(u, nivel, seleccion), width="stretch", on_select="rerun",
                                 selection_mode="points", key=f"fp_mapa_{nivel}_{tab}",
                                 config={"displayModeBar": False, "scrollZoom": True})
        puntos = evento.selection.points if evento and evento.selection else []
        clic = puntos[0].get("location") if puntos else None
        if clic and clic in etiquetas and clic != st.session_state.get(clave_previa):
            st.session_state[clave_previa] = clic
            st.session_state[clave_sel] = clic
            st.rerun()
    with der:
        st.selectbox(f"Buscar {singular}", opciones, key=clave_sel,
                     format_func=lambda c: etiquetas.get(c, c))
        panel(d, u, nivel, tab, seleccion)

    with st.expander("Ranking por departamento (Lima Metropolitana separada)"):
        reg = resumir(d, ["region"], tab).sort_values("pct")
        fig = px.bar(reg, x="pct", y="region", orientation="h", text=reg["pct"].map(fmt_pct),
                     color_discrete_sequence=[NARANJA], range_x=[0, 105])
        fig.update_traces(textposition="outside", cliponaxis=False, hoverinfo="skip")
        fig.update_layout(height=26 * len(reg) + 60, margin=dict(l=0, r=40, t=10, b=0),
                          xaxis_title=None, yaxis_title=None, separators=",.")
        st.plotly_chart(fig, width="stretch", key=f"fp_ranking_{nivel}_{tab}",
                        config={"displayModeBar": False})


# ---------- Página ----------
st.title("Fuerza Popular · primera vuelta 2011 · 2016 · 2021")
c_txt, c_niv = st.columns([3, 2])
c_txt.caption("Distritos donde Fuerza Popular fue la lista más votada en la primera vuelta presidencial.")
nivel = c_niv.segmented_control("Nivel", ["Departamentos", "Provincias"], default="Departamentos",
                                label_visibility="collapsed", key="fp_nivel") or "Departamentos"

datos = cargar()
with st.expander("Cómo leer este mapa"):
    for n in NOTAS:
        st.markdown(f"- {n}")

for pestana, tab in zip(st.tabs(ANIOS + [TRES]), ANIOS + [TRES]):
    with pestana:
        pestania(datos, tab, nivel)

st.caption("Fuente: resultados de primera vuelta por distrito (archivo fp_resultados, ONPE), con "
           "ubigeo convertido de RENIEC a INEI. Límites: Geoservidor MINAM (vía "
           "github.com/juaneladio/peru-geojson). "
           "[Documentación](https://github.com/ulisesrodas/censosperu)")

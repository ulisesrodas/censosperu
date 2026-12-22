"""Página del dashboard: resultados de Fuerza Popular por distrito (primera vuelta 2011, 2016 y 2021).

Lee outputs/tables/fp_resultados_distrital.csv (dashboard/preparar_fp.py). Para cada departamento o
provincia muestra el porcentaje de sus distritos donde Fuerza Popular fue la lista más votada.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from comun import (CLAVE, DIR_TABLAS, agregar_territorio, encuadre, fmt_pct, geo,
                   nombres_provincia, solo)

ANIOS = ["2011", "2016", "2021"]
TRES = "Los 3 años"
NARANJA = "#E8730C"
ETIQUETA_RESULTADO = {"GANA": "Ganó", "NO GANA": "No ganó", "EMPATE": "Empate"}

# Mapa distrital: categorías (código -> etiqueta, color)
CATEGORIAS_ANIO = {0: ("Sin resultados", "#EEEEEE"), 1: ("No ganó", "#C9D3DF"),
                   2: ("Empate", "#F5C04E"), 3: ("Ganó", NARANJA)}
CATEGORIAS_TRES = {0: ("Sin resultados en las tres", "#EEEEEE"), 1: ("Nunca ganó", "#C9D3DF"),
                   2: ("Ganó 1 vez", "#FDD0A2"), 3: ("Ganó 2 veces", "#F4862A"),
                   4: ("Ganó las 3 veces", "#8C2D04")}
# En 2011 Putumayo tenía códigos de Maynas: se dibujan sobre los distritos actuales
PUTUMAYO_2011 = {"160109": ["160801", "160802", "160804"], "160114": ["160803"]}

NARRATIVA = """
**Qué muestra.** Este mapa recorre tres elecciones presidenciales, las de 2011, 2016 y 2021,
desde la mirada de un solo partido: Fuerza Popular. Para cada elección indica en cuántos
distritos del país fue la lista más votada en la primera vuelta, y lo resume por departamento y
por provincia como el porcentaje de sus distritos donde ganó. Cuanto más intenso el naranja, en
más distritos ganó.

**Cómo recorrerlo.** Las pestañas de arriba cambian de elección; **Los 3 años** muestra dónde
Fuerza Popular ganó en las tres. Los botones **Departamentos**, **Provincias** y **Distritos**
cambian el nivel del mapa: en el nivel distrital cada distrito se colorea según su resultado.
Al hacer clic en el mapa, o al buscar un lugar en el panel de la derecha, el mapa se acerca y el
panel muestra sus resultados en las tres elecciones frente al promedio del Perú, junto con la
lista de sus provincias o distritos.

**Lo que se ve a primera vista.** En 2011 Fuerza Popular fue la más votada en el 26,7 % de los
distritos (490 de 1.836). En 2016 alcanzó su mayor extensión: más de la mitad, el 55,7 % (1.033
de 1.854). En 2021 retrocedió al 19,3 % (361 de 1.874). Solo en 266 distritos, el 14,5 % de los
que votaron en las tres elecciones, ganó todas las veces. Ese voto más constante se concentra en
el norte y el centro de la costa: en Lima Provincias ganó las tres veces en el 60,2 % de los
distritos y en Tumbes en el 53,8 %, seguidos de Lambayeque y Piura (alrededor del 39 %). En el
sur ocurre lo contrario: en Puno, Tacna, Moquegua, Cusco, Apurímac y Madre de Dios no hay ningún
distrito donde haya ganado las tres veces, y en 2016, su mejor elección, Tacna fue el único
departamento donde no ganó en ningún distrito.

**Una precaución al leerlo.** El mapa cuenta distritos, no votos: un distrito de pocos cientos
de electores pesa lo mismo que uno de cientos de miles. Por eso un departamento puede verse muy
naranja aunque Fuerza Popular no haya obtenido ahí la mayoría de los votos. El porcentaje de votos
de cada distrito aparece en el panel al seleccionarlo.
"""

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
    "**Distritos:** límites censales del INEI de 2017, que coinciden con los distritos de estas "
    "elecciones. Los distritos sin resultados en un año (porque aún no existían) se ven en gris.",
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


def unidades_distritos(d: pd.DataFrame, tab: str) -> pd.DataFrame:
    """Una fila por polígono distrital, con su categoría de resultado (cat) y texto."""
    if tab == "2011":
        base = d[~d["cod_prov"].eq("1608") | d["ubigeo"].isin(PUTUMAYO_2011)].copy()
        base = base[~base["ubigeo"].str.startswith("1608")]
        base["codigo"] = base["ubigeo"]
        extra = [base[base["ubigeo"] == viejo].assign(codigo=n)
                 for viejo, nuevos in PUTUMAYO_2011.items() for n in nuevos]
        base = pd.concat([base[~base["ubigeo"].isin(PUTUMAYO_2011)]] + extra)
    else:
        base = d[~d["ubigeo"].isin(PUTUMAYO_2011)].copy()
        base["codigo"] = base["ubigeo"]
    base["nombre"] = base["distrito"]
    base["contexto"] = base["provincia"] + ", " + base["region"]
    if tab == TRES:
        victorias = base[[f"gana_{a}" for a in ANIOS]].sum(axis=1)
        base["cat"] = (victorias + 1).where(base["dato_3"], 0).astype(int)
        base["texto"] = base["cat"].map(lambda c: CATEGORIAS_TRES[c][0])
    else:
        base["cat"] = base[f"fp_{tab}"].map({"GANA": 3, "EMPATE": 2, "NO GANA": 1}).fillna(0).astype(int)
        votos = base[f"pct_validos_fp_{tab}"].map(lambda x: "" if pd.isna(x) else
                                                  f" · {fmt_pct(x)} de votos válidos")
        base["texto"] = base["cat"].map(lambda c: CATEGORIAS_ANIO[c][0]) + votos
    return base


def mapa_distritos(u: pd.DataFrame, tab: str, seleccion: str | None) -> go.Figure:
    g = geo("Distritos")
    cats = CATEGORIAS_TRES if tab == TRES else CATEGORIAS_ANIO
    n = len(cats)
    # Escala de colores escalonada: un color por categoría
    escala = []
    for i in range(n):
        escala += [[i / n, cats[i][1]], [(i + 1) / n, cats[i][1]]]
    centro, zoom = encuadre(g, "Distritos", seleccion)
    fig = go.Figure(go.Choroplethmap(
        geojson=g, locations=u["codigo"], featureidkey="properties.ubigeo", z=u["cat"],
        zmin=-0.5, zmax=n - 0.5, colorscale=escala, showscale=False,
        marker_line_color="white", marker_line_width=0.2, marker_opacity=0.95,
        customdata=u[["nombre", "contexto", "texto"]],
        hovertemplate="<b>%{customdata[0]}</b> · %{customdata[1]}<br>%{customdata[2]}<extra></extra>",
    ))
    if seleccion:
        fig.add_trace(go.Choroplethmap(
            geojson=solo(g, "Distritos", seleccion), locations=[seleccion],
            featureidkey="properties.ubigeo", z=[1], showscale=False,
            colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
            marker_line_color="#1F2937", marker_line_width=3, hoverinfo="skip",
        ))
    fig.update_layout(height=720, margin=dict(l=0, r=0, t=0, b=0),
                      map=dict(style="white-bg", center=centro, zoom=zoom))
    return fig


def leyenda(tab: str):
    cats = CATEGORIAS_TRES if tab == TRES else CATEGORIAS_ANIO
    chips = "".join(
        f"<span style='display:inline-flex;align-items:center;margin:0 14px 4px 0;font-size:0.85rem'>"
        f"<span style='width:14px;height:14px;background:{color};border-radius:3px;"
        f"margin-right:6px;border:1px solid #d1d5db'></span>{nombre}</span>"
        for nombre, color in reversed(list(cats.values())))
    st.markdown(f"<div style='text-align:center'>{chips}</div>", unsafe_allow_html=True)


def panel_distrito(d: pd.DataFrame, u: pd.DataFrame, tab: str, seleccion: str | None):
    if not seleccion:
        st.markdown("### Perú")
        st.caption("Haz clic en un distrito del mapa o búscalo arriba.")
        r = resumir(d, None, tab)
        c1, c2 = st.columns(2)
        c1.metric("Ganó en los 3 años" if tab == TRES else "Distritos donde ganó", fmt_pct(r["pct"]))
        c2.metric("Distritos", f"{int(r['ganados'])} de {int(r['con_dato'])}")
        return
    fila = u[u["codigo"] == seleccion].iloc[0]
    st.markdown(f"### {fila['nombre']}")
    st.caption("Distrito · " + fila["contexto"])
    c1, c2 = st.columns(2)
    if tab == TRES:
        c1.metric("Resultado", CATEGORIAS_TRES[int(fila["cat"])][0])
        c2.metric("% votos FP (promedio)",
                  fmt_pct(fila[[f"pct_validos_fp_{a}" for a in ANIOS]].astype(float).mean()))
    else:
        c1.metric(f"Resultado {tab}", CATEGORIAS_ANIO[int(fila["cat"])][0])
        c2.metric("Votos válidos de FP", fmt_pct(fila[f"pct_validos_fp_{tab}"]))
    hist = pd.DataFrame({
        "Elección": [("● " if a == tab else "") + a for a in ANIOS],
        "Resultado": [ETIQUETA_RESULTADO.get(fila[f"fp_{a}"], "Sin resultados") for a in ANIOS],
        "% votos FP": [fmt_pct(fila[f"pct_validos_fp_{a}"]) for a in ANIOS],
    })
    st.dataframe(hist, hide_index=True, width="stretch")
    if fila["ubigeo"] in PUTUMAYO_2011 and tab == "2011":
        st.caption("En 2011 este territorio formaba parte de Maynas; hoy es la provincia de Putumayo.")


# ---------- Componentes ----------
def titulo_indicador(tab: str, nivel: str = "") -> str:
    if nivel == "Distritos":
        return ("Cuántas veces ganó Fuerza Popular en 2011, 2016 y 2021" if tab == TRES
                else f"Resultado de Fuerza Popular por distrito · {tab}")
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
            geojson=solo(g, nivel, seleccion), locations=[seleccion], featureidkey=clave, z=[1],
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
    distrital = nivel == "Distritos"
    u = unidades_distritos(d, tab) if distrital else unidades(d, nivel, tab)
    clave_sel = f"fp_sel_{nivel}_{tab}"
    clave_previa = f"fp_mapa_previo_{nivel}_{tab}"
    singular = {"Departamentos": "departamento", "Provincias": "provincia", "Distritos": "distrito"}[nivel]
    # En 2011, Putumayo se dibuja en varios polígonos: el buscador usa uno por distrito
    canonico = u.groupby("ubigeo")["codigo"].first().to_dict() if distrital else {}
    u_orden = u.sort_values(["nombre", "contexto"])
    if distrital:
        u_orden = u_orden.drop_duplicates("ubigeo")
    opciones = ["Perú (todo)"] + list(u_orden["codigo"])
    if nivel == "Departamentos":
        etiquetas = dict(zip(u_orden["codigo"], u_orden["nombre"]))
    else:
        etiquetas = dict(zip(u_orden["codigo"], u_orden["nombre"] + " (" + u_orden["contexto"] + ")"))

    izq, der = st.columns([3, 2], gap="large")
    with izq:
        st.markdown(f"**{titulo_indicador(tab, nivel)}**")
        seleccion = st.session_state.get(clave_sel)
        seleccion = None if seleccion in (None, "Perú (todo)") else seleccion
        figura = mapa_distritos(u, tab, seleccion) if distrital else mapa(u, nivel, seleccion)
        evento = st.plotly_chart(figura, width="stretch", on_select="rerun",
                                 selection_mode="points", key=f"fp_mapa_{nivel}_{tab}",
                                 config={"displayModeBar": False, "scrollZoom": True})
        if distrital:
            leyenda(tab)
        puntos = evento.selection.points if evento and evento.selection else []
        clic = puntos[0].get("location") if puntos else None
        if distrital and clic is not None:
            fila_clic = u[u["codigo"] == clic]
            clic = canonico.get(fila_clic["ubigeo"].iloc[0]) if len(fila_clic) else None
        if clic and clic in etiquetas and clic != st.session_state.get(clave_previa):
            st.session_state[clave_previa] = clic
            st.session_state[clave_sel] = clic
            st.rerun()
    with der:
        st.selectbox(f"Buscar {singular}", opciones, key=clave_sel,
                     format_func=lambda c: etiquetas.get(c, c))
        if distrital:
            panel_distrito(d, u, tab, seleccion)
        else:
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
c_txt, c_niv = st.columns([5, 4])
c_txt.caption("Distritos donde Fuerza Popular fue la lista más votada en la primera vuelta presidencial.")
nivel = c_niv.segmented_control("Nivel", ["Departamentos", "Provincias", "Distritos"],
                                default="Departamentos",
                                label_visibility="collapsed", key="fp_nivel") or "Departamentos"

datos = cargar()
with st.expander("Cómo leer este mapa"):
    st.markdown(NARRATIVA)
    st.markdown("**Notas técnicas**")
    for n in NOTAS:
        st.markdown(f"- {n}")

for pestana, tab in zip(st.tabs(ANIOS + [TRES]), ANIOS + [TRES]):
    with pestana:
        pestania(datos, tab, nivel)

st.caption("Fuente: resultados de primera vuelta por distrito (archivo fp_resultados, ONPE), con "
           "ubigeo convertido de RENIEC a INEI. Límites distritales: límites censales del INEI (vía "
           "github.com/swamperu/peru-ugel-geojson); provinciales: Geoservidor MINAM (vía "
           "github.com/juaneladio/peru-geojson). "
           "[Documentación](https://github.com/ulisesrodas/censosperu)")

"""Dashboard del proyecto: resultados de Fuerza Popular (primera vuelta 2011, 2016 y 2021).

- Mapa (fp.py): resultados por departamento, provincia y distrito.
- Perfil censal (perfil.py): cómo son, según los censos, los distritos donde ganó y donde no ganó.

Ejecutar desde la raíz del proyecto:
    streamlit run dashboard/app.py
"""

import streamlit as st

st.set_page_config(page_title="Fuerza Popular · Perú 2011–2021", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(
    "<style>.block-container{padding-top:1.5rem;padding-bottom:1rem;max-width:1400px}"
    "h1{font-size:1.8rem !important}</style>", unsafe_allow_html=True)

st.navigation([st.Page("fp.py", title="Mapa", default=True),
               st.Page("perfil.py", title="Perfil censal")], position="top").run()

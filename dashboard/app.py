"""Dashboard del proyecto: punto de entrada con dos páginas.

- Fuerza Popular (fp.py): resultados de primera vuelta 2011, 2016 y 2021 por departamento y provincia.
- Censos (censos.py): indicadores de los censos 2007, 2017 y 2025.

Ejecutar desde la raíz del proyecto:
    streamlit run dashboard/app.py
"""

import streamlit as st

st.set_page_config(page_title="Perú: Fuerza Popular y censos", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(
    "<style>.block-container{padding-top:1.5rem;padding-bottom:1rem;max-width:1400px}"
    "h1{font-size:1.8rem !important}</style>", unsafe_allow_html=True)

paginas = st.navigation(
    [st.Page("fp.py", title="Fuerza Popular", default=True),
     st.Page("censos.py", title="Censos")],
    position="top",
)
paginas.run()

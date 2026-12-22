# Censos de Perú: 2007, 2017 y 2025

Análisis comparativo de los censos nacionales de población y vivienda de Perú
realizados por el INEI:

| Censo | Nombre oficial | Fecha de empadronamiento |
|-------|----------------|--------------------------|
| 2007 | XI Censo de Población y VI de Vivienda | 21 de octubre de 2007 |
| 2017 | XII Censo de Población, VII de Vivienda y III de Comunidades Indígenas | 22 de octubre de 2017 |
| 2025 | XIII Censo de Población, VIII de Vivienda y IV de Comunidades Indígenas | 2025 (primeros resultados: 29 de mayo de 2026) |

## Estructura

```
R/                               Scripts de R (descarga, limpieza, funciones)
analisis/                        Documentos de análisis (Quarto / R Markdown)
data/
  raw/2007, raw/2017, raw/2025   Bases originales (no se suben a git)
  processed/                     Tablas limpias y armonizadas por distrito
  reference/                     Tablas de apoyo: ubigeos, equivalencias de distritos
docs/                            Documentación (comparabilidad de variables, etc.)
outputs/figures, outputs/tables  Gráficos y tablas finales
dashboard/                       Página web con los resultados
```

## Instalación

Requiere R 4.3 o superior.

```bash
Rscript R/00_paquetes.R          # instala los paquetes
Rscript R/01_descargar_datos.R   # descarga las bases 2007 y 2017 (~1,2 GB)
```

O abre `censosperu.Rproj` en RStudio y ejecuta los mismos scripts.

## Dashboard (Streamlit)

**En línea:** https://censosperu.streamlit.app/

Mapa interactivo del Perú con dos páginas:

- **Fuerza Popular** (principal): porcentaje de distritos donde Fuerza Popular fue la lista más
  votada en la primera vuelta de 2011, 2016 y 2021, más una pestaña con los distritos donde ganó
  en las tres. Datos: `outputs/tables/fp_resultados_distrital.csv`, generado con
  `dashboard/preparar_fp.py` a partir de `data/reference/fp_resultados.xlsx` (ubigeo de RENIEC
  convertido al del INEI).
- **Censos**: indicadores comparables de los censos 2007, 2017 y 2025.

Ambas se ven por **departamento** (26 unidades: Lima Metropolitana separada del resto de Lima y el
Callao aparte) o por **provincia**; al elegir una unidad el mapa se acerca y se muestra el detalle
de sus provincias o distritos. Los límites departamentales se generan con
`dashboard/preparar_departamentos.py` (ver `data/raw/FUENTES.md`).

```bash
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

Para publicarlo gratis: en https://share.streamlit.io, conectar este repositorio y elegir
`dashboard/app.py` como archivo principal.

## Trabajar en R desde el navegador (Posit Cloud)

Posit Cloud (https://posit.cloud) ofrece RStudio en el navegador, así que el proyecto se puede
trabajar desde cualquier dispositivo sin instalar nada.

1. Entrar a https://posit.cloud (se puede usar la cuenta de GitHub).
2. **New Project → New Project from Git Repository** y pegar
   `https://github.com/ulisesrodas/censosperu`.
3. En la consola de R:
   ```r
   source("R/08_cargar_datos.R")
   fp  <- cargar_fp()           # Fuerza Popular por distrito (2011, 2016, 2021)
   c25 <- cargar_censo(2025)    # censo por distrito (2007, 2017 o 2025)
   resumen_fp(fp, region)       # % de distritos donde ganó FP, por departamento
   ```

`R/08_cargar_datos.R` solo usa las tablas finales que ya están en el repositorio (pocos MB). No
conviene ejecutar `R/01_descargar_datos.R` en el plan gratuito: las bases originales ocupan unos
3,8 GB y el plan tiene poca memoria y unas 25 horas de uso al mes.

**Para subir cambios a GitHub desde Posit Cloud** hace falta un token personal (una sola vez):
```r
install.packages(c("usethis", "gitcreds"))
usethis::create_github_token()   # abre GitHub para crear el token; copiarlo
gitcreds::gitcreds_set()         # pegar el token cuando lo pida
```
Después se usa la pestaña **Git** de RStudio (Commit y Push). Cada cambio que llega a la rama
`main` actualiza también el dashboard publicado.

## Fuentes de datos

- **2007 y 2017:** bases completas (todo el universo censado) en formato REDATAM,
  distribuidas por CELADE/CEPAL en [redatam.org](https://redatam.org/en/microdatos)
  y validadas por el INEI. Se leen en R con el paquete `redatamx`.
- **2025:** resultados por departamento, provincia y distrito publicados por el INEI.
  Falta confirmar si ya hay microdatos disponibles.

Las bases pesadas están excluidas de git (ver `.gitignore`). Cada archivo se anota en
`data/raw/FUENTES.md` con su origen y fecha de descarga.

La comparabilidad de cada variable entre los tres censos está documentada en
[`docs/comparabilidad_variables.md`](docs/comparabilidad_variables.md).

## Puntos de cuidado al comparar censos

1. **Límites distritales:** se crearon distritos entre un censo y otro. Hay que
   usar una tabla de equivalencias de ubigeo (`data/reference/`) para comparar
   el mismo territorio.
2. **Preguntas distintas:** algunas variables solo existen en ciertos censos
   (p. ej. autoidentificación étnica desde 2017) o cambian de categorías.
3. **Población censada vs. total:** 2025 publica población censada y población
   total con omisión estimada. Hay que comparar siempre la misma medida.

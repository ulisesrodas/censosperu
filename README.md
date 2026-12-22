# Fuerza Popular en el Perú: primera vuelta 2011, 2016 y 2021

Mapa interactivo de los resultados de **Fuerza Popular** por distrito en la primera vuelta
presidencial de 2011, 2016 y 2021, y su cruce con los censos de población de 2007, 2017 y 2025.

**En línea:** https://fuerzapopular-2011-2021.streamlit.app/

## Qué muestra

- **Pestañas 2011, 2016, 2021 y "Los 3 años".** En cada año, el porcentaje de distritos donde
  Fuerza Popular fue la lista más votada; en "Los 3 años", el porcentaje donde ganó en las tres
  elecciones.
- **Tres niveles:** **departamento** (26 unidades: Lima Metropolitana separada del resto de Lima y
  el Callao aparte), **provincia** y **distrito**. En el nivel distrital cada distrito se colorea
  por su resultado (o por cuántas veces ganó).
- Al hacer clic en una unidad, o buscarla, el mapa se acerca y se muestra su detalle: resultados
  de los tres años frente al Perú y la lista de sus provincias o distritos.

Los empates cuentan como no ganados y los distritos sin resultados en un año (porque aún no
existían) no se cuentan.

La página **Perfil censal** cruza esos resultados con los censos: un mapa de distritos muestra el
indicador elegido según el censo de cada elección (2011 con el censo 2007, 2016 con el de 2017 y
2021 con el de 2025), con un filtro para ver solo los distritos donde ganó o donde no ganó, y un
gráfico sigue en los tres censos a los distritos según cuántas veces ganó. Se puede resumir por
personas (porcentaje sobre toda la población del grupo) o por distrito típico (mediana), y filtrar
por departamento.

## Estructura

```
dashboard/
  app.py                     Punto de entrada de Streamlit
  fp.py                      Página «Mapa»: resultados de Fuerza Popular
  perfil.py                  Página «Perfil censal»: cruce con los censos
  comun.py                   Funciones comunes (límites, encuadre del mapa, formato)
  preparar_fp.py             Genera la tabla de resultados con ubigeo del INEI
  preparar_departamentos.py  Genera los límites departamentales
  data/                      Límites de departamentos, provincias y distritos (GeoJSON)
R/                           Scripts de R que generan las tablas de los censos
data/reference/              Archivo de resultados, equivalencia de ubigeos y nombres (ver FUENTES.md)
outputs/tables/              fp_resultados_distrital.csv: resultados por distrito con ubigeo INEI
                             censo_<año>_distrital.csv: indicadores de los censos 2007, 2017 y 2025
```

## Cómo ejecutarlo

```bash
pip install -r dashboard/requirements.txt
```

```bash
streamlit run dashboard/app.py
```

Para regenerar la tabla de resultados (por ejemplo, si cambia `data/reference/fp_resultados.xlsx`):

```bash
python dashboard/preparar_fp.py
```

## Tablas de los censos (scripts de R)

Las tablas `outputs/tables/censo_<año>_distrital.csv` que usa la página **Perfil censal** se generan
con los scripts de `R/`. Requieren R 4.5 o superior y descargan unos 4 GB de bases (en `data/raw/`,
que no se sube al repositorio):

```r
source("R/00_paquetes.R")           # instala los paquetes
source("R/01_descargar_datos.R")    # descarga las bases 2007 y 2017 (REDATAM) y los tabulados 2025
source("R/02_verificar_bases.R")    # compara los totales con las cifras oficiales del INEI
source("R/07_tabla_distrital.R")    # genera las tablas por distrito
```

| Script | Qué hace |
|--------|----------|
| `00_paquetes.R` | Instala los paquetes de R del proyecto |
| `01_descargar_datos.R` | Descarga las bases REDATAM 2007 y 2017 (CELADE/CEPAL) y los tabulados 2025 |
| `02_verificar_bases.R` | Verifica la población censada total frente al INEI |
| `03_descargar_2025.R` | Descarga los tabulados distritales del Censo 2025 (lo llama `01`) |
| `04_ubigeos_2025.R` | Obtiene el ubigeo de los distritos de 2025 |
| `05_indicadores_redatam.R` | Calcula los indicadores de 2007 y 2017 desde las bases REDATAM |
| `06_indicadores_2025.R` | Extrae los indicadores de 2025 de los tabulados del INEI |
| `07_tabla_distrital.R` | Une todo y escribe una tabla por censo |
| `utils_redatam.R`, `utils_ubigeo.R` | Funciones de apoyo |

## Nota sobre el ubigeo

El archivo de resultados usa el ubigeo de RENIEC/ONPE, que no coincide con el del INEI (por
ejemplo, Cusco es 07 en RENIEC y 08 en el INEI). `preparar_fp.py` lo convierte con una tabla de
equivalencias y corrige los nombres, que en el archivo original tienen la Ñ dañada. Detalle de
fuentes en [`data/reference/FUENTES.md`](data/reference/FUENTES.md).

## Publicación

El dashboard está publicado en Streamlit Community Cloud (https://share.streamlit.io) con
`dashboard/app.py` como archivo principal. Cada cambio en la rama `main` lo actualiza solo.

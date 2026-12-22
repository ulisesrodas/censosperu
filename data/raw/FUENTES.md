# Registro de fuentes

Los archivos de datos no se suben a git. Para obtenerlos: `Rscript R/01_descargar_datos.R`.

| Archivo | Censo | Fuente (URL) | Fecha de descarga | Notas |
|---------|-------|--------------|-------------------|-------|
| CP2007PER.zip (568 MB) | 2007 | https://prod.redatam.org/cdr/descargas/censos/poblacion/CP2007PER.zip | 2026-11-18 | Base REDATAM completa (universo), CELADE/CEPAL. Niveles: departamento, provincia, distrito, vivienda, hogar, persona. Incluye cédula y fichas técnicas en `Docs/`. |
| CP2017PER.zip (679 MB) | 2017 | https://prod.redatam.org/cdr/descargas/censos/poblacion/CP2017PER.zip | 2026-11-18 | Base REDATAM completa (universo), versión distrital, CELADE/CEPAL. Niveles: departamento, provincia, distrito, vivienda, hogar, persona. |
| `2025/tabulados/<región>/<tema>/*.xlsx` (286 archivos, 565 MB) | 2025 | https://censos2025.inei.gob.pe/descarga-de-datos | 2026-11-18 | Tabulados oficiales del INEI por departamento (26 regiones: Lima Metropolitana = 27, Región Lima = 26) y tema (7 de población, 2 de vivienda, 2 de hogar). Cuadros a nivel de provincia y distrito. No son microdatos. Se descargan con `R/03_descargar_2025.R`. |

## Otras fuentes (guardadas en `data/reference/`)

| Archivo | Fuente | Notas |
|---------|--------|-------|
| `poblacion_total_2017_inei.csv` | INEI, *Perú: Crecimiento y distribución de la población total, 2017*, anexo: https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib1673/libro.pdf | Población censada y total (con omisión) por ubigeo. Extraída del PDF con `pdftotext`; 1.874 distritos; suma 29.381.884 censada y 31.237.385 total. |
| `dashboard/data/peru_provincias.geojson` | Límites provinciales del Geoservidor MINAM, vía https://github.com/juaneladio/peru-geojson (`peru_provincial_simple.geojson` y `peru_distrital_simple.geojson`) | 196 provincias. Putumayo (creada en 2014) no estaba en la capa: se construyó con sus distritos 160109 y 160114 y se recortó de Maynas. Geometría simplificada (230 KB). |
| `dashboard/data/peru_departamentos.geojson` | Unión de `peru_provincias.geojson` (`dashboard/preparar_departamentos.py`) | 26 unidades: 24 departamentos, Callao, y Lima dividida en Lima Metropolitana (provincia 1501) y Lima Provincias. |
| `dashboard/data/peru_distritos.geojson` | Límites censales del INEI (ide.inei.gob.pe), vía https://github.com/swamperu/peru-ugel-geojson (`data/peru-distritos.json`, uso libre citando la fuente) | 1.874 distritos de 2017, que coinciden con los de las elecciones 2011–2021; los 16 distritos creados después se unieron a su distrito de origen. Geometría simplificada (1,2 MB). |
| `nombres_ubigeo_inei.csv` | Nombres de departamento, provincia y distrito de las tablas de los censos 2007, 2017 y 2025 | 1.896 ubigeos INEI con su nombre oficial (con tildes y eñes). Lo usa `dashboard/preparar_fp.py` para corregir los nombres del archivo de resultados. |
| `fp_resultados.xlsx` | Archivo entregado por el usuario: resultados de Fuerza Popular por distrito, primera vuelta 2011, 2016 y 2021 (ONPE), con ubigeo de RENIEC | 1.876 distritos. La Ñ aparece dañada en los nombres ("BRE¿¿A"). |
| `equivalencia_ubigeo_reniec_inei.csv` | https://github.com/jmcastagnetto/ubigeo-peru-aumentado (`ubigeo_distrito.csv`) | Equivalencia ubigeo RENIEC ↔ INEI y superficie (km²) de 1.892 distritos. Con ella se convirtieron los 1.876 distritos de `fp_resultados.xlsx` (1.823 con nombre idéntico; los 53 restantes difieren solo por la Ñ dañada o variantes de escritura). |
| `ubigeo_2025.csv` | API de geografía de censos2025.inei.gob.pe (`R/04_ubigeos_2025.R`) | 1.893 distritos con ubigeo. |

Catálogo REDATAM 2007/2017: https://redatam.org/en/microdatos

## Verificación

`Rscript R/02_verificar_bases.R` compara la población censada total con las cifras oficiales del INEI:

| Censo | Total en la base | Oficial INEI |
|-------|------------------|--------------|
| 2007 | 27.412.157 | 27.412.157 |
| 2017 | 29.381.884 | 29.381.884 |
| 2025 (suma de regiones, censada) | 32.706.028 | 32.706.028 |
| 2025 (suma de regiones, total con omisión) | 34.157.732 | 34.157.732 |

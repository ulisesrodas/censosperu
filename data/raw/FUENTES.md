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
| `dashboard/data/distritos_<año>.geojson` | Límites censales del INEI (ide.inei.gob.pe), 1.890 distritos con ubigeo, vía https://github.com/swamperu/peru-ugel-geojson (`data/peru-distritos.json`, uso libre citando la fuente) | Un archivo por censo, generado con `dashboard/preparar_geometrias.py`. Los distritos creados después de cada censo se unen a su distrito de origen, identificado por superposición con la capa distrital antigua (MINAM). 2007: 1.833 polígonos (Carmen Alto sin dato; la zona "Temporal por Límites" de Satipo sin polígono). 2017: 1.874 (completo). 2025: 1.890 (Sangani, Alto Trujillo y Santa Rosa de Loreto aún sin polígono). |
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

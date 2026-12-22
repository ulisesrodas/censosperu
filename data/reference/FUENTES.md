# Fuentes de datos

| Archivo | Fuente | Notas |
|---------|--------|-------|
| `fp_resultados.xlsx` | Archivo de resultados de Fuerza Popular por distrito, primera vuelta presidencial 2011, 2016 y 2021 (ONPE), con ubigeo de RENIEC | 1.876 distritos. La Ñ aparece dañada en los nombres ("BRE¿¿A"). |
| `equivalencia_ubigeo_reniec_inei.csv` | https://github.com/jmcastagnetto/ubigeo-peru-aumentado (`ubigeo_distrito.csv`) | Equivalencia ubigeo RENIEC ↔ INEI de 1.892 distritos. Con ella se convirtieron los 1.876 distritos de `fp_resultados.xlsx` (1.823 con nombre idéntico; los 53 restantes difieren solo por la Ñ dañada o variantes de escritura). |
| `nombres_ubigeo_inei.csv` | Nombres oficiales del INEI (censos 2007, 2017 y 2025) | 1.896 ubigeos INEI con su nombre de departamento, provincia y distrito, con tildes y eñes. Se usa para corregir los nombres del archivo de resultados. |
| `../../dashboard/data/peru_distritos.geojson` | Límites censales del INEI (ide.inei.gob.pe), vía https://github.com/swamperu/peru-ugel-geojson (`data/peru-distritos.json`, uso libre citando la fuente) | 1.874 distritos, que coinciden con los de las elecciones 2011–2021. Los distritos creados después de 2017 se unieron a su distrito de origen. Geometría simplificada (1,2 MB). |
| `../../dashboard/data/peru_provincias.geojson` | Límites provinciales del Geoservidor MINAM, vía https://github.com/juaneladio/peru-geojson | 196 provincias. Putumayo (creada en 2014) se construyó con sus distritos y se recortó de Maynas. Geometría simplificada. |
| `../../dashboard/data/peru_departamentos.geojson` | Unión de las provincias (`dashboard/preparar_departamentos.py`) | 26 unidades: 24 departamentos, Callao, y Lima dividida en Lima Metropolitana (provincia 1501) y Lima Provincias. |

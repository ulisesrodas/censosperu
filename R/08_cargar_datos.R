# Carga las tablas finales del proyecto para analizarlas en R, sin descargar las bases pesadas.
# Pensado para trabajar en Posit Cloud (o en cualquier computadora) con el repositorio clonado.
#
# Uso, desde la raíz del proyecto:
#   source("R/08_cargar_datos.R")
#   fp <- cargar_fp()                  # resultados de Fuerza Popular por distrito (2011, 2016, 2021)
#   c17 <- cargar_censo(2017)          # indicadores del censo por distrito (2007, 2017 o 2025)
#   resumen_fp(fp, region)             # % de distritos donde ganó FP, por departamento
#   resumen_fp(fp, region, cod_prov)   # ... por provincia

paquetes <- c("dplyr", "readr")
faltantes <- setdiff(paquetes, rownames(installed.packages()))
if (length(faltantes) > 0) install.packages(faltantes)

suppressPackageStartupMessages(library(dplyr))
library(readr)

DEPARTAMENTOS <- c(
  "01" = "Amazonas", "02" = "Áncash", "03" = "Apurímac", "04" = "Arequipa", "05" = "Ayacucho",
  "06" = "Cajamarca", "07" = "Callao", "08" = "Cusco", "09" = "Huancavelica", "10" = "Huánuco",
  "11" = "Ica", "12" = "Junín", "13" = "La Libertad", "14" = "Lambayeque", "15" = "Lima",
  "16" = "Loreto", "17" = "Madre de Dios", "18" = "Moquegua", "19" = "Pasco", "20" = "Piura",
  "21" = "Puno", "22" = "San Martín", "23" = "Tacna", "24" = "Tumbes", "25" = "Ucayali"
)

#' Añade cod_prov y region (Lima Metropolitana separada del resto de Lima), como en el dashboard.
#' Los distritos con código anterior a 2014 (160109, 160114) se asignan a Putumayo (1608).
agregar_territorio <- function(d) {
  d |>
    mutate(
      cod_prov = if_else(ubigeo %in% c("160109", "160114"), "1608", substr(ubigeo, 1, 4)),
      region = unname(DEPARTAMENTOS[substr(ubigeo, 1, 2)]),
      region = case_when(
        substr(ubigeo, 1, 2) == "15" & cod_prov == "1501" ~ "Lima Metropolitana",
        substr(ubigeo, 1, 2) == "15" ~ "Lima Provincias",
        TRUE ~ region
      )
    )
}

#' Resultados de Fuerza Popular por distrito, con ubigeo INEI (texto de 6 dígitos).
#' fp_2011, fp_2016, fp_2021: "GANA", "NO GANA", "EMPATE" o NA (sin resultados).
cargar_fp <- function() {
  read_csv("outputs/tables/fp_resultados_distrital.csv",
           col_types = cols(ubigeo = "c", ubigeo_reniec = "c", .default = col_guess()),
           show_col_types = FALSE) |>
    agregar_territorio()
}

#' Indicadores de un censo (2007, 2017 o 2025) por distrito.
cargar_censo <- function(anio) {
  read_csv(sprintf("outputs/tables/censo_%s_distrital.csv", anio),
           col_types = cols(ubigeo = "c", .default = col_guess()), show_col_types = FALSE) |>
    agregar_territorio()
}

#' % de distritos donde ganó Fuerza Popular, por los grupos indicados (sin grupos = Perú).
#' Los empates cuentan como no ganados; los distritos sin resultados no se cuentan.
resumen_fp <- function(fp, ...) {
  fp |>
    group_by(...) |>
    summarise(
      across(c(fp_2011, fp_2016, fp_2021),
             list(distritos = ~ sum(!is.na(.x)), ganados = ~ sum(.x == "GANA", na.rm = TRUE)),
             .names = "{.fn}_{.col}"),
      comparables_3 = sum(!is.na(fp_2011) & !is.na(fp_2016) & !is.na(fp_2021)),
      ganados_3 = sum(fp_2011 == "GANA" & fp_2016 == "GANA" & fp_2021 == "GANA", na.rm = TRUE),
      .groups = "drop"
    ) |>
    mutate(
      pct_2011 = round(100 * ganados_fp_2011 / distritos_fp_2011, 1),
      pct_2016 = round(100 * ganados_fp_2016 / distritos_fp_2016, 1),
      pct_2021 = round(100 * ganados_fp_2021 / distritos_fp_2021, 1),
      pct_3 = round(100 * ganados_3 / comparables_3, 1)
    )
}

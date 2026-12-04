# Fase 2 · Análisis exploratorio

El rendimiento se explora con las **582 observaciones de
50 regiones en 12 años de entrenamiento
(2003–2014)**. La inspección del test se limita
a calidad del registro y disponibilidad de las fuentes. Los intervalos son
percentiles del **bootstrap por año completo**, con 1000 réplicas y
semilla 42. Cada réplica conserva todas las regiones disponibles de los
años remuestreados, incluidas sus repeticiones.

![Gráficos del análisis exploratorio](fase_2_graficos.png)

## 1. Distribución y atípicos

| Estadístico (t/ha) | Estimación [IC 95 %] |
| --- | --- |
| Media | 8.51 [8.26, 8.76] |
| Mediana | 9.45 [8.99, 9.83] |
| Rango intercuartílico (RIC) | 5.00 [4.35, 5.72] |

La regla descriptiva de Tukey marca valores fuera de **-1.49 a
18.50 t/ha**. Hay **0 observaciones marcadas**
(0 por debajo y
0 por encima), de
0 regiones y 0 años.
Es una señal para revisar la distribución. Se conservan las cosechas bajas
y los demás valores válidos.

Si se calculan los umbrales por región, quedan **29
cosechas marcadas** de 15 regiones en
10 años
(15 bajas y
14 altas).
Con pocas cosechas por región, la lista es orientativa.

| Región | Año | Rendimiento (t/ha) | Lado |
| --- | --- | --- | --- |
| ES212 | 2003 | 2.508 | Bajo |
| ES213 | 2003 | 2.503 | Bajo |
| ES213 | 2005 | 2.5 | Bajo |
| ES230 | 2014 | 11.302 | Alto |
| ES243 | 2003 | 6.498 | Bajo |
| ES413 | 2007 | 8.2 | Bajo |
| ES413 | 2008 | 8.6 | Bajo |
| ES414 | 2007 | 7.5 | Bajo |
| ES414 | 2008 | 7.0 | Bajo |
| ES414 | 2013 | 10.0 | Alto |
| ES414 | 2014 | 10.0 | Alto |
| ES416 | 2003 | 8.5 | Alto |
| ES416 | 2004 | 7.902 | Bajo |
| ES416 | 2005 | 5.96 | Bajo |
| ES416 | 2014 | 9.0 | Alto |
| ES421 | 2003 | 11.094 | Bajo |
| ES421 | 2013 | 13.8 | Alto |
| ES424 | 2007 | 14.886 | Alto |
| ES512 | 2003 | 7.86 | Bajo |
| ES512 | 2013 | 12.909 | Alto |
| ES513 | 2009 | 8.496 | Bajo |
| ES613 | 2003 | 12.711 | Alto |
| ES613 | 2004 | 12.955 | Alto |
| ES613 | 2005 | 12.686 | Alto |
| ES705 | 2008 | 2.915 | Alto |
| ES707 | 2010 | 2.343 | Alto |
| ES707 | 2012 | 1.927 | Bajo |
| ES709 | 2010 | 2.343 | Alto |
| ES709 | 2012 | 1.927 | Bajo |

## 2. Tendencia anual y variabilidad regional

Pendiente del ajuste sobre las medianas de cada año, con el mismo peso por año:
**0.191 [0.137, 0.237] t/ha/año**.
Las medianas anuales resumen cada año observado. La banda del gráfico
corresponde a la recta ajustada en el bootstrap. La composición de regiones
puede cambiar entre años.

| Año | Muestras | Mediana observada (t/ha) |
| --- | --- | --- |
| 2003 | 48 | 8.32 |
| 2004 | 48 | 8.69 |
| 2005 | 48 | 8.51 |
| 2006 | 48 | 9.22 |
| 2007 | 47 | 8.99 |
| 2008 | 47 | 9.49 |
| 2009 | 48 | 9.49 |
| 2010 | 50 | 9.67 |
| 2011 | 49 | 10.40 |
| 2012 | 49 | 9.50 |
| 2013 | 50 | 10.14 |
| 2014 | 50 | 10.75 |

El RIC regional mide la distancia entre los percentiles 25 y 75 de las
cosechas observadas de cada región. El gráfico muestra las diez estimaciones
puntuales más altas. Los intervalos se solapan y el orden es descriptivo. Mediana del rendiment més alta.

| Región | Años | Mediana [IC 95 %] | RIC [IC 95 %] | Réplicas válidas del RIC |
| --- | --- | --- | --- | --- |
| ES523 | 12 | 9.28 [7.95, 11.71] | 3.59 [1.11, 7.28] | 1000 |
| ES614 | 12 | 8.75 [7.50, 10.58] | 3.21 [1.04, 4.16] | 1000 |
| ES521 | 11 | 6.80 [4.81, 8.30] | 3.13 [1.17, 7.00] | 1000 |
| ES411 | 12 | 8.14 [7.98, 11.32] | 2.99 [0.21, 5.84] | 1000 |
| ES511 | 12 | 4.17 [3.62, 6.66] | 2.94 [0.37, 4.63] | 1000 |
| ES113 | 12 | 6.14 [4.85, 7.60] | 2.67 [0.15, 3.36] | 1000 |
| ES611 | 12 | 3.23 [1.51, 4.09] | 2.60 [0.69, 2.97] | 1000 |
| ES111 | 12 | 6.28 [4.88, 7.52] | 2.59 [0.33, 2.87] | 1000 |
| ES112 | 12 | 6.33 [4.96, 7.55] | 2.53 [0.95, 4.88] | 1000 |
| ES130 | 10 | 4.16 [2.60, 5.37] | 2.48 [0.04, 3.40] | 1000 |
| ES241 | 12 | 10.77 [9.69, 12.22] | 2.38 [0.81, 3.10] | 1000 |
| ES612 | 12 | 11.44 [9.48, 11.94] | 2.34 [0.56, 3.36] | 1000 |
| ES425 | 12 | 12.38 [11.38, 13.84] | 2.27 [0.57, 3.26] | 1000 |
| ES522 | 12 | 3.54 [2.63, 4.66] | 1.91 [0.67, 2.49] | 1000 |
| ES415 | 12 | 10.92 [10.24, 12.28] | 1.89 [0.49, 2.83] | 1000 |
| ES114 | 12 | 5.30 [4.89, 6.75] | 1.76 [0.33, 3.15] | 1000 |
| ES432 | 12 | 10.99 [10.01, 11.96] | 1.72 [0.77, 2.86] | 1000 |
| ES220 | 12 | 9.98 [8.80, 10.72] | 1.70 [0.63, 3.05] | 1000 |
| ES300 | 12 | 12.87 [11.79, 13.55] | 1.64 [0.36, 2.53] | 1000 |
| ES620 | 12 | 9.50 [7.88, 9.55] | 1.64 [0.10, 2.28] | 1000 |
| ES618 | 12 | 11.89 [10.44, 12.14] | 1.62 [0.28, 2.27] | 1000 |
| ES616 | 12 | 11.17 [10.32, 11.98] | 1.47 [0.52, 2.53] | 1000 |
| ES419 | 12 | 10.48 [9.63, 11.26] | 1.42 [0.50, 2.51] | 1000 |
| ES615 | 12 | 8.96 [8.78, 10.24] | 1.34 [0.25, 2.18] | 1000 |
| ES431 | 12 | 11.00 [10.23, 11.57] | 1.31 [0.56, 2.25] | 1000 |
| ES422 | 12 | 11.46 [10.97, 12.46] | 1.26 [0.41, 2.78] | 1000 |
| ES412 | 12 | 9.87 [9.22, 10.50] | 1.20 [0.50, 1.98] | 1000 |
| ES514 | 12 | 8.29 [7.38, 8.63] | 1.15 [0.18, 1.77] | 1000 |
| ES512 | 12 | 10.95 [10.06, 11.28] | 1.09 [0.27, 2.46] | 1000 |
| ES242 | 12 | 9.32 [9.07, 10.17] | 1.04 [0.24, 1.90] | 1000 |
| ES243 | 12 | 9.91 [9.71, 10.81] | 1.03 [0.26, 2.95] | 1000 |
| ES424 | 11 | 11.99 [11.94, 12.97] | 1.03 [0.04, 2.37] | 1000 |
| ES418 | 12 | 10.60 [10.00, 11.00] | 1.00 [0.30, 1.55] | 1000 |
| ES230 | 12 | 9.05 [8.59, 9.60] | 0.93 [0.39, 1.60] | 1000 |
| ES417 | 12 | 10.57 [10.22, 10.97] | 0.63 [0.22, 1.26] | 1000 |
| ES513 | 12 | 9.92 [9.45, 10.11] | 0.62 [0.18, 1.41] | 1000 |
| ES423 | 12 | 11.21 [10.80, 11.43] | 0.60 [0.23, 1.19] | 1000 |
| ES421 | 12 | 12.83 [12.44, 13.00] | 0.53 [0.16, 1.32] | 1000 |
| ES211 | 12 | 3.50 [3.23, 3.72] | 0.46 [0.13, 1.00] | 1000 |
| ES413 | 12 | 9.55 [9.50, 10.00] | 0.45 [0.10, 1.48] | 1000 |
| ES617 | 12 | 6.34 [6.20, 6.66] | 0.41 [0.14, 0.95] | 1000 |
| ES212 | 12 | 3.22 [3.05, 3.39] | 0.31 [0.12, 0.72] | 1000 |
| ES414 | 12 | 9.00 [8.77, 9.26] | 0.25 [0.00, 2.00] | 1000 |
| ES120 | 12 | 2.44 [2.28, 2.50] | 0.20 [0.06, 0.40] | 1000 |
| ES213 | 12 | 3.09 [2.97, 3.18] | 0.17 [0.07, 0.69] | 1000 |
| ES705 | 12 | 2.62 [2.56, 2.71] | 0.13 [0.04, 0.26] | 1000 |
| ES613 | 12 | 12.47 [12.40, 12.58] | 0.10 [0.01, 0.37] | 1000 |
| ES707 | 5 | 2.33 [1.93, 2.34] | 0.00 [0.00, 0.41] | 967 |
| ES709 | 5 | 2.33 [1.93, 2.34] | 0.00 [0.00, 0.41] | 967 |
| ES416 | 12 | 8.00 [8.00, 8.00] | 0.00 [0.00, 1.08] | 1000 |

## 3. Correlaciones con características estáticas

Spearman mide la asociación monótona. Los descriptores estáticos se repiten
entre años de la misma región y las comparaciones pueden reflejar diferencias
geográficas. Se usan las coordenadas del CSV `location`. Los IC describen la
variación al remuestrear años completos sobre las regiones observadas y son
exploratorios en conjunto.

| Variable | ρ de Spearman [IC 95 %] |
| --- | --- |
| Latitud | -0.28 [-0.34, -0.22] |
| Longitud | 0.09 [0.03, 0.15] |
| Superficie regional | 0.64 [0.61, 0.66] |
| Superficie de maíz (máscara) | 0.40 [0.36, 0.43] |
| Porcentaje de maíz | 0.26 [0.22, 0.31] |
| Inicio de temporada | 0.28 [0.23, 0.34] |
| Fin de temporada | 0.56 [0.54, 0.57] |
| Capacidad de agua del suelo | 0.26 [0.22, 0.30] |
| Densidad aparente | 0.37 [0.33, 0.40] |

## 4. Huecos de NDVI y FPAR

Para cada serie y año se compara la región con la unión de fechas observadas
en España. Una fecha ausente en todas las regiones quedaría fuera de esa
referencia. La auditoría usa 864 pares de
50 regiones y 18 años.
Las fechas cuentan como disponibilidades observadas, que se comprobarán dentro
de cada ventana de temporada al construir las variables.

| Serie | Intervalos más frecuentes entre observaciones de una región |
| --- | --- |
| NDVI | 8 días (51851), 5 días (849), 16 días (601) |
| FPAR | 10 días (33488), 11 días (8320), 8 días (936) |

| Serie | Periodo | Pares región–año | Pares con huecos | Fechas observadas | Fechas ausentes | Máximo de ausencias consecutivas |
| --- | --- | --- | --- | --- | --- | --- |
| NDVI | 2003–2020 | 864 | 166 | 39365 | 379 | 5 |
| NDVI | Entrenamiento | 582 | 95 | 26551 | 221 | 4 |
| NDVI | 2020 | 45 | 11 | 2052 | 18 | 1 |
| FPAR | 2003–2020 | 864 | 0 | 31104 | 0 | 0 |
| FPAR | Entrenamiento | 582 | 0 | 20952 | 0 | 0 |
| FPAR | 2020 | 45 | 0 | 1620 | 0 | 0 |

| Serie | Criterio | Región | Año | Observadas | Referencia | Racha de ausencias |
| --- | --- | --- | --- | --- | --- | --- |
| NDVI | Más ausencias | ES707 | 2011 | 31 | 46 | 4 |
| NDVI | Mayor racha | ES707 | 2018 | 31 | 46 | 5 |

## 5. Control de calidad de 2020

- Rendimiento original: 46 registros. El filtro de la fase 1
  retiró 1 (ES130).
- Base de 2020: 45 regiones. Regiones de la base general ausentes
  del CSV de rendimiento en 2020: ES300, ES705, ES707, ES709.
- La tabla de satélite detalla la cobertura de las 45 regiones
  conservadas. El análisis se limita a calidad y disponibilidad.

## Decisiones y límites

El RIC reduce el peso de los extremos. La regla de Tukey es exploratoria y
el umbral se calcula solo con entrenamiento. La tendencia y las correlaciones
utilizan los 12 años disponibles en entrenamiento. El bootstrap por
año preserva la dependencia entre regiones de un mismo año. La posible
dependencia entre años consecutivos y el número reducido de años limitan la
interpretación de los intervalos.

| Tall de temporada | Parells amb algun buit de NDVI segons les dates observades | Parells amb algun buit segons una pauta de 8 dies |
|---|---:|---:|
| 25 % | 23 | 23 |
| 50 % | 29 | 42 |
| 75 % | 30 | 74 |
| 100 % | 43 | 87 |

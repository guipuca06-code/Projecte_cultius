# Fase 1 · Limpieza y dataset base

## 1. Selección de registros

La unidad de análisis es una región (`adm_id`) en un año de cosecha
(`harvest_year`). El objetivo es `yield`, medido en t/ha.

| Paso | Filas restantes |
| --- | ---: |
| CSV de rendimiento original | 1146 |
| Periodo 2003–2020 | 906 |
| Rendimiento positivo y superficie distinta de cero | 905 |
| Cobertura preliminar en todas las fuentes del modelo | 864 |

Registros inválidos retirados dentro del periodo:

| crop_name | country_code | adm_id | harvest_year | yield | harvest_area | production |
| --- | --- | --- | --- | --- | --- | --- |
| maize | ES | ES130 | 2020 | 0.0 | 0.0 | 0.0 |

Regiones y años retirados por cobertura:

| Región | Filas | Años de cosecha | Fuentes con ausencias |
| --- | --- | --- | --- |
| ES704 | 16 | 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2018, 2019 | meteo, soil_moisture, ndvi, fpar, crop_calendar, location, soil |
| ES706 | 9 | 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2018, 2019 | meteo, soil_moisture, ndvi, fpar, crop_calendar, location, soil |
| ES708 | 16 | 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2018, 2019 | meteo, soil_moisture, ndvi, fpar, crop_calendar, location, soil |

La cobertura preliminar requiere una fila por región en cada fuente estática y
al menos una observación del mismo año civil en cada serie. La comprobación de
cobertura dentro de temporada y antes de cada corte se hará al construir las
variables.

## 2. Superficie cosechada baja

`harvest_area_median_prev` es la mediana de la superficie de los registros
válidos y con cobertura de la misma región desde 2003 hasta el año
anterior. `harvest_area_suspicious` marca las superficies inferiores al
20% de esa mediana. Un valor vacío indica que no existe historial
previo en el dataset base. Los registros marcados se conservan para medir más
adelante cuánto cambia el resultado al excluirlos.

| adm_id | harvest_year | harvest_area | harvest_area_median_prev | split |
| --- | --- | --- | --- | --- |
| ES130 | 2019 | 12.0 | 229.0 | test |
| ES211 | 2011 | 2.0 | 25.5 | train |
| ES211 | 2012 | 2.0 | 23.0 | train |
| ES211 | 2018 | 2.0 | 14.0 | test |
| ES411 | 2009 | 176.0 | 1123.0 | train |
| ES414 | 2017 | 170.0 | 4175.5 | validation |
| ES417 | 2016 | 69.0 | 354.0 | validation |
| ES417 | 2017 | 66.0 | 354.0 | validation |
| ES511 | 2012 | 299.0 | 2388.0 | train |
| ES511 | 2013 | 303.0 | 2015.5 | train |
| ES511 | 2014 | 153.0 | 1643.0 | train |
| ES511 | 2015 | 90.0 | 1603.5 | validation |
| ES511 | 2016 | 186.0 | 1564.0 | validation |
| ES511 | 2017 | 121.0 | 1520.5 | validation |
| ES511 | 2018 | 173.0 | 1477.0 | test |
| ES511 | 2019 | 196.0 | 1229.0 | test |
| ES511 | 2020 | 179.0 | 981.0 | test |
| ES514 | 2010 | 23.0 | 122.0 | train |
| ES522 | 2009 | 16.0 | 100.5 | train |
| ES611 | 2020 | 3.0 | 21.0 | test |
| ES612 | 2006 | 581.0 | 3511.0 | train |
| ES618 | 2020 | 2736.0 | 14051.0 | test |

El rendimiento se reserva como variable objetivo. La producción, la superficie
cosechada del año y los campos de auditoría de superficie quedan fuera de los
predictores. La decisión de marcado para un año solo usa referencias de años
anteriores. La fase de variables ajustará cualquier imputación únicamente con
el bloque de entrenamiento de cada partición temporal.

## 3. Partición cronológica

- Entrenamiento (`train`), 2003–2014.
- Validación (`validation`), 2015–2017.
- Evaluación final (`test`), 2018–2020.

Las regiones de un mismo año pueden compartir condiciones climáticas.
Mantener el año completo en una única partición evita que esas condiciones
queden repartidas entre entrenamiento y evaluación. Ordenar las particiones en
el tiempo reproduce la tarea de pronosticar cosechas futuras.

| Partición | muestras | regiones | años | superficie_marcada | sin_historial |
| --- | --- | --- | --- | --- | --- |
| train | 582 | 50 | 12 | 9 | 50 |
| validation | 138 | 50 | 3 | 6 | 0 |
| test | 144 | 50 | 3 | 7 | 0 |

### Recuentos por año

| Año | Partición | Muestras | Superficie marcada | Sin historial |
| --- | --- | --- | --- | --- |
| 2003 | train | 48 | 0 | 48 |
| 2004 | train | 48 | 0 | 0 |
| 2005 | train | 48 | 0 | 0 |
| 2006 | train | 48 | 1 | 0 |
| 2007 | train | 47 | 0 | 0 |
| 2008 | train | 47 | 0 | 0 |
| 2009 | train | 48 | 2 | 0 |
| 2010 | train | 50 | 1 | 2 |
| 2011 | train | 49 | 1 | 0 |
| 2012 | train | 49 | 2 | 0 |
| 2013 | train | 50 | 1 | 0 |
| 2014 | train | 50 | 1 | 0 |
| 2015 | validation | 49 | 1 | 0 |
| 2016 | validation | 49 | 2 | 0 |
| 2017 | validation | 40 | 3 | 0 |
| 2018 | test | 49 | 2 | 0 |
| 2019 | test | 50 | 2 | 0 |
| 2020 | test | 45 | 3 | 0 |

### Recuentos por región

| Región | train | validation | test | total |
| --- | --- | --- | --- | --- |
| ES111 | 12 | 3 | 3 | 18 |
| ES112 | 12 | 3 | 3 | 18 |
| ES113 | 12 | 3 | 3 | 18 |
| ES114 | 12 | 3 | 3 | 18 |
| ES120 | 12 | 2 | 3 | 17 |
| ES130 | 10 | 2 | 1 | 13 |
| ES211 | 12 | 1 | 3 | 16 |
| ES212 | 12 | 3 | 3 | 18 |
| ES213 | 12 | 3 | 3 | 18 |
| ES220 | 12 | 2 | 3 | 17 |
| ES230 | 12 | 2 | 3 | 17 |
| ES241 | 12 | 3 | 3 | 18 |
| ES242 | 12 | 3 | 3 | 18 |
| ES243 | 12 | 3 | 3 | 18 |
| ES300 | 12 | 2 | 2 | 16 |
| ES411 | 12 | 3 | 3 | 18 |
| ES412 | 12 | 3 | 3 | 18 |
| ES413 | 12 | 3 | 3 | 18 |
| ES414 | 12 | 3 | 3 | 18 |
| ES415 | 12 | 3 | 3 | 18 |
| ES416 | 12 | 3 | 3 | 18 |
| ES417 | 12 | 3 | 3 | 18 |
| ES418 | 12 | 3 | 3 | 18 |
| ES419 | 12 | 3 | 3 | 18 |
| ES421 | 12 | 3 | 3 | 18 |
| ES422 | 12 | 3 | 3 | 18 |
| ES423 | 12 | 3 | 3 | 18 |
| ES424 | 11 | 3 | 3 | 17 |
| ES425 | 12 | 3 | 3 | 18 |
| ES431 | 12 | 3 | 3 | 18 |
| ES432 | 12 | 3 | 3 | 18 |
| ES511 | 12 | 3 | 3 | 18 |
| ES512 | 12 | 3 | 3 | 18 |
| ES513 | 12 | 3 | 3 | 18 |
| ES514 | 12 | 3 | 3 | 18 |
| ES521 | 11 | 3 | 3 | 17 |
| ES522 | 12 | 3 | 3 | 18 |
| ES523 | 12 | 3 | 3 | 18 |
| ES611 | 12 | 2 | 3 | 17 |
| ES612 | 12 | 3 | 3 | 18 |
| ES613 | 12 | 3 | 3 | 18 |
| ES614 | 12 | 3 | 3 | 18 |
| ES615 | 12 | 3 | 3 | 18 |
| ES616 | 12 | 3 | 3 | 18 |
| ES617 | 12 | 3 | 3 | 18 |
| ES618 | 12 | 3 | 3 | 18 |
| ES620 | 12 | 2 | 3 | 17 |
| ES705 | 12 | 2 | 2 | 16 |
| ES707 | 5 | 2 | 2 | 9 |
| ES709 | 5 | 2 | 2 | 9 |

## Limitaciones

El dataset base tiene 864 observaciones de 50
regiones en 18 años. El test abarca
3 años de clima, con dependencia entre regiones de
un mismo año. La marca de superficie puede ser inestable cuando solo hay uno o
pocos registros previos en una región. Los recuentos son exactos para estos
archivos. Los intervalos de confianza se calcularán sobre las métricas de los
experimentos.

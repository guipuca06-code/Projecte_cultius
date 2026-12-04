# Fase 0 · Carga y calidad de datos

## 1. Inventario de las fuentes

El recuento de duplicados indica cuántas repeticiones sobran después de la primera
aparición. La clave es región–año para yield, región–fecha para las series y región
para los archivos estáticos y el GeoJSON. Las dimensiones del GeoJSON cuentan sus
propiedades más el tipo de geometría. El mapa contiene MultiPolygon.

| Fuente | Filas × columnas | Regiones | Años observados | Nulos por campo | Clave incompleta o inválida | Duplicados exactos | Claves repetidas |
| --- | --- | --- | --- | --- | --- | --- | --- |
| yield | 1146 × 7 | 53 | 1998, 1999, 2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020 | — | 0 | 0 | 0 |
| meteo | 436800 × 11 | 52 | 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023 | — | 0 | 0 | 0 |
| soil_moisture | 397176 × 5 | 52 | 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023 | — | 0 | 0 | 0 |
| ndvi | 53890 × 4 | 52 | 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023 | — | 0 | 0 | 0 |
| fpar | 43056 × 4 | 52 | 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023 | — | 0 | 0 | 0 |
| crop_mask | 59 × 4 | 59 | — | — | 0 | 0 | 0 |
| crop_calendar | 52 × 4 | 52 | — | — | 0 | 0 | 0 |
| location | 52 × 5 | 52 | — | — | 0 | 0 | 0 |
| soil | 52 × 5 | 52 | — | — | 0 | 0 | 0 |
| GeoJSON | 59 × 4 | 59 | — | — | 0 | 0 | 0 |

| Serie | Primera fecha | Última fecha | Fechas no vacías sin interpretar |
| --- | --- | --- | --- |
| meteo | 2001-01-01 | 2023-12-31 | 0 |
| soil_moisture | 2003-02-01 | 2023-12-31 | 0 |
| ndvi | 2001-01-01 | 2023-12-27 | 0 |
| fpar | 2001-01-01 | 2023-12-21 | 0 |

## 2. Coincidencias por región y año

| Fuente | También en yield | En yield y ausentes aquí | Aquí y ausentes en yield |
| --- | --- | --- | --- |
| yield | 53 | — | — |
| meteo | 50 | ES704, ES706, ES708 | ES532, ES533 |
| soil_moisture | 50 | ES704, ES706, ES708 | ES532, ES533 |
| ndvi | 50 | ES704, ES706, ES708 | ES532, ES533 |
| fpar | 50 | ES704, ES706, ES708 | ES532, ES533 |
| crop_mask | 53 | — | ES531, ES532, ES533, ES630, ES640, ES703 |
| crop_calendar | 50 | ES704, ES706, ES708 | ES532, ES533 |
| location | 50 | ES704, ES706, ES708 | ES532, ES533 |
| soil | 50 | ES704, ES706, ES708 | ES532, ES533 |
| GeoJSON | 53 | — | ES531, ES532, ES533, ES630, ES640, ES703 |

Hay **1146 pares región–año** en yield. **865 pares de
50 regiones en 18 años** tienen un
registro en cada fuente estática y al menos una fecha del mismo año civil en cada
serie. Años con coincidencias: 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020.
Regiones de yield sin ningún año que cumpla este criterio: ES704, ES706, ES708.

El GeoJSON se compara por identificador y queda fuera del recuento de cobertura
para el modelado. Esta comprobación anual es preliminar. La cobertura real antes
del corte dependerá del calendario de cultivo, de las fechas disponibles y de
los posibles huecos dentro de la temporada.

| Año | yield | meteo | soil_moisture | ndvi | fpar | crop_mask | crop_calendar | location | soil | todas |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1998 | 50 | 0 | 0 | 0 | 0 | 50 | 48 | 48 | 48 | 0 |
| 1999 | 50 | 0 | 0 | 0 | 0 | 50 | 48 | 48 | 48 | 0 |
| 2000 | 50 | 0 | 0 | 0 | 0 | 50 | 48 | 48 | 48 | 0 |
| 2001 | 50 | 48 | 0 | 48 | 48 | 50 | 48 | 48 | 48 | 0 |
| 2002 | 40 | 38 | 0 | 38 | 38 | 40 | 38 | 38 | 38 | 0 |
| 2003 | 50 | 48 | 48 | 48 | 48 | 50 | 48 | 48 | 48 | 48 |
| 2004 | 50 | 48 | 48 | 48 | 48 | 50 | 48 | 48 | 48 | 48 |
| 2005 | 50 | 48 | 48 | 48 | 48 | 50 | 48 | 48 | 48 | 48 |
| 2006 | 50 | 48 | 48 | 48 | 48 | 50 | 48 | 48 | 48 | 48 |
| 2007 | 49 | 47 | 47 | 47 | 47 | 49 | 47 | 47 | 47 | 47 |
| 2008 | 49 | 47 | 47 | 47 | 47 | 49 | 47 | 47 | 47 | 47 |
| 2009 | 50 | 48 | 48 | 48 | 48 | 50 | 48 | 48 | 48 | 48 |
| 2010 | 53 | 50 | 50 | 50 | 50 | 53 | 50 | 50 | 50 | 50 |
| 2011 | 52 | 49 | 49 | 49 | 49 | 52 | 49 | 49 | 49 | 49 |
| 2012 | 52 | 49 | 49 | 49 | 49 | 52 | 49 | 49 | 49 | 49 |
| 2013 | 53 | 50 | 50 | 50 | 50 | 53 | 50 | 50 | 50 | 50 |
| 2014 | 53 | 50 | 50 | 50 | 50 | 53 | 50 | 50 | 50 | 50 |
| 2015 | 52 | 49 | 49 | 49 | 49 | 52 | 49 | 49 | 49 | 49 |
| 2016 | 52 | 49 | 49 | 49 | 49 | 52 | 49 | 49 | 49 | 49 |
| 2017 | 40 | 40 | 40 | 40 | 40 | 40 | 40 | 40 | 40 | 40 |
| 2018 | 52 | 49 | 49 | 49 | 49 | 52 | 49 | 49 | 49 | 49 |
| 2019 | 53 | 50 | 50 | 50 | 50 | 53 | 50 | 50 | 50 | 50 |
| 2020 | 46 | 46 | 46 | 46 | 46 | 46 | 46 | 46 | 46 | 46 |

## 3. Comprobaciones del target

Filas que activan `yield <= 0` o `harvest_area == 0`: **1**.
Pares con cobertura preliminar que también activan alguna regla: **1**.

| crop_name | country_code | adm_id | harvest_year | yield | harvest_area | production |
| --- | --- | --- | --- | --- | --- | --- |
| maize | ES | ES130 | 2020 | 0.0 | 0.0 | 0.0 |

## Alcance e incertidumbre

La auditoría cuenta los registros observados y conserva los archivos de origen.
No se construyen predictores ni se ajustan modelos. Los recuentos del inventario
son exactos para estos archivos, por lo que aquí no se calculan intervalos de
confianza de métricas predictivas. Las regiones de un mismo año comparten clima,
y la cobertura observada describe solo las fuentes y años de este proyecto.

# Fase 3 · Baselines regionales

## 1. Predicción año a año

- **Media histórica.** Para cada región, predice la media de sus rendimientos
  válidos del conjunto base desde 2003 hasta el año anterior. Equivale a
  predecir `z = 0` si el objetivo es la desviación relativa a esa media.
- **Tendencia lineal.** Ajusta una recta sobre esos mismos años y extrapola
  al año que se quiere predecir. Con un solo año previo usa la media histórica.
  Con cero años previos, ambos baselines quedan sin predicción.

El historial se amplía antes de cada año. Para pronosticar 2015 se usan los
rendimientos hasta 2014. Para 2016 ya se puede usar 2015 y para 2017, 2016.
Esto supone que el rendimiento del año anterior está publicado cuando se hace
el pronóstico. El objetivo del año que se predice se consulta para puntuar la
predicción. La versión con historial congelado al final de 2014 sería una
alternativa si los rendimientos previos se publicaran con más retraso.

En la comprobación interna, el primer pronóstico es 2009 tras la ventana
inicial 2003–2008. La comprobación compara pronósticos para años futuros
dentro del bloque de entrenamiento. El test de 2018–2020 sigue reservado.

| Región | Año | Años previos | Tratamiento |
| --- | --- | --- | --- |
| ES707 | 2010 | 0 | Sin puntuación en ambos |
| ES709 | 2010 | 0 | Sin puntuación en ambos |
| ES707 | 2011 | 1 | Media para ambos |
| ES709 | 2011 | 1 | Media para ambos |

## 2. Métricas e incertidumbre

El sesgo es predicción menos observación. Un valor positivo indica
sobreestimación. Para el RMSE relativo se divide primero el error de cada
muestra por la media histórica previa de su región, y luego se calcula el
RMSE de esos errores relativos en porcentaje.

Cada métrica lleva un IC del 95 % con 1000 réplicas bootstrap
y semilla 42. La unidad de remuestreo es el año completo. Se remuestrean
las predicciones ya generadas en el orden cronológico original. Al repetir un
año se repiten todas sus regiones y ambos métodos comparten los mismos años
remuestreados. Los baselines son deterministas.

### Comprobación interna de entrenamiento (2009–2014)

**294 muestras evaluadas de 50 regiones y
6 años**.

| Métrica | Media histórica | Tendencia lineal |
| --- | --- | --- |
| RMSE (t/ha) | 1.621 [1.460, 1.807] | 1.321 [1.165, 1.480] |
| MAE (t/ha) | 1.165 [1.089, 1.254] | 0.899 [0.800, 1.017] |
| R² | 0.784 [0.741, 0.819] | 0.856 [0.802, 0.895] |
| Sesgo (t/ha) | -0.728 [-0.892, -0.565] | -0.091 [-0.224, 0.052] |
| RMSE relativo (%) | 24.814 [21.786, 27.961] | 20.900 [17.784, 24.061] |
| Mediana del error absoluto (t/ha) | 0.871 [0.742, 1.027] | 0.563 [0.488, 0.708] |

ΔRMSE (tendencia menos media) **-0.300 [-0.574, -0.012] t/ha**. Valor p bilateral **0.1562**. No hay evidencia suficiente de diferencia entre los baselines.

### Validación (2015–2017)

**138 muestras evaluadas de 50 regiones y
3 años**.

| Métrica | Media histórica | Tendencia lineal |
| --- | --- | --- |
| RMSE (t/ha) | 1.386 [1.245, 1.504] | 1.274 [1.125, 1.486] |
| MAE (t/ha) | 1.103 [0.974, 1.180] | 0.958 [0.868, 1.114] |
| R² | 0.834 [0.772, 0.880] | 0.860 [0.777, 0.902] |
| Sesgo (t/ha) | -0.716 [-0.811, -0.654] | 0.348 [0.217, 0.521] |
| RMSE relativo (%) | 17.444 [15.608, 18.519] | 19.732 [16.053, 24.214] |
| Mediana del error absoluto (t/ha) | 0.937 [0.736, 1.078] | 0.752 [0.677, 0.762] |

ΔRMSE (tendencia menos media) **-0.112 [-0.192, -0.018] t/ha**. Valor p bilateral **0.2500**. No hay evidencia suficiente de diferencia entre los baselines.

![Métricas de los baselines en validación](fase_3_baselines.png)

El valor p procede de un contraste pareado exacto. Se intercambian las
etiquetas de los dos baselines por años completos y se vuelve a calcular
la diferencia de RMSE. Con tres años hay ocho intercambios posibles y el
menor valor p bilateral es 0,25. El contraste supone que las etiquetas se
pueden intercambiar por año bajo la hipótesis nula.
Si los tres años favorecen al mismo método, el intervalo bootstrap de la
diferencia puede excluir cero porque todas las réplicas reutilizan esos tres
años. Con tan pocos bloques, ese resultado se interpreta junto con la
resolución del contraste exacto.

## 3. Variación por año

| Año | Partición | Regiones evaluadas | RMSE media (t/ha) | RMSE tendencia (t/ha) |
| --- | --- | --- | --- | --- |
| 2009 | Entrenamiento secuencial | 48 | 1.436 | 1.614 |
| 2010 | Entrenamiento secuencial | 48 | 1.749 | 1.186 |
| 2011 | Entrenamiento secuencial | 49 | 1.457 | 1.105 |
| 2012 | Entrenamiento secuencial | 49 | 1.396 | 1.536 |
| 2013 | Entrenamiento secuencial | 50 | 1.983 | 1.263 |
| 2014 | Entrenamiento secuencial | 50 | 1.615 | 1.143 |
| 2015 | Validación | 49 | 1.419 | 1.227 |
| 2016 | Validación | 49 | 1.245 | 1.125 |
| 2017 | Validación | 40 | 1.504 | 1.486 |

El recuento regional y el RMSE anual describen cada bloque observado. Cada
fila contiene un solo año, de modo que no permite estimar un intervalo de
confianza por remuestreo de años.

## Decisiones y limitaciones

La comparación usa las mismas regiones y años para los dos baselines. Los
años de validación son solo tres y remuestrearlos 1.000 veces no añade años
independientes. Los IC reflejan la variación entre años observados, condicionada
a las predicciones ya hechas. La extrapolación lineal puede amplificar
pendientes estimadas con historias regionales cortas. Conviene revisar la
fecha de publicación del rendimiento del año anterior antes de usar este
protocolo en un pronóstico operativo.

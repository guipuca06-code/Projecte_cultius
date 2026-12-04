"""Compara dos baselines regionales mediante previsión cronológica."""

from itertools import product

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

from fase_0 import ROOT, table
from fase_1 import TRAIN_END, VALIDATION_END
from fase_2 import BLUE, GRID, INK, MUTED, REPLICATES, SEED, font, interval


YEAR = "harvest_year"
FIRST_FORECAST = 2009
MODELS = ["historical_mean", "linear_trend"]
LABELS = ["Media histórica", "Tendencia lineal"]
METRICS = (
    "RMSE (t/ha)", "MAE (t/ha)", "R²", "Sesgo (t/ha)",
    "RMSE relativo (%)", "Mediana del error absoluto (t/ha)",
)
FIGURE = "fase_3_baselines.png"


def build_predictions(base, first_year, last_year):
    """Predice cada año usando solo los rendimientos de años anteriores."""
    rows = []
    forecast = base.loc[base[YEAR].between(first_year, last_year)]
    for year, current in forecast.groupby(YEAR):
        history = base.loc[base[YEAR].lt(year)].groupby("adm_id")
        for region, _, split, target in current[
            ["adm_id", YEAR, "split", "yield"]
        ].itertuples(index=False, name=None):
            if region not in history.groups:
                rows.append((region, year, split, target, 0, None, np.nan, np.nan))
                continue
            prior = history.get_group(region)
            x = prior[YEAR].to_numpy(dtype=float)
            y = prior["yield"].to_numpy(dtype=float)
            mean = y.mean()
            trend = mean
            if len(x) >= 2:
                # La pendiente es cov(año, rendimiento)/var(año).
                centered = x - x.mean()
                slope = centered @ (y - mean) / (centered @ centered)
                trend = mean + slope * (year - x.mean())
            rows.append((region, year, split, target, len(prior), int(x.max()), mean, trend))
    return pd.DataFrame(rows, columns=[
        "adm_id", YEAR, "split", "yield", "history_count", "last_history_year", *MODELS,
    ])


def compute_metrics(observed, predicted, reference):
    """Calcula las seis métricas, con una columna por baseline."""
    errors = predicted - observed[:, None]
    abs_errors = np.abs(errors)
    squared_errors = np.square(errors)
    total_variation = np.square(observed - observed.mean()).sum()
    r2 = (
        1 - squared_errors.sum(axis=0) / total_variation
        if total_variation > 0 else np.full(predicted.shape[1], np.nan)
    )
    return np.array([
        np.sqrt(squared_errors.mean(axis=0)),
        abs_errors.mean(axis=0),
        r2,
        errors.mean(axis=0),
        100 * np.sqrt(np.square(errors / reference[:, None]).mean(axis=0)),
        np.median(abs_errors, axis=0),
    ])


def exact_paired_test(errors, blocks):
    """Intercambia las etiquetas de los dos métodos por años completos."""
    squared_by_year = np.array([np.square(errors[block]).sum(axis=0) for block in blocks])

    def delta(squared):
        rmse = np.sqrt(squared.sum(axis=0) / len(errors))
        return rmse[1] - rmse[0]

    observed = delta(squared_by_year)
    differences = [
        delta(np.array([squared[::-1] if swap else squared
                        for squared, swap in zip(squared_by_year, swaps)]))
        for swaps in product((False, True), repeat=len(blocks))
    ]
    return np.mean(np.abs(differences) >= abs(observed) - 1e-12)


def evaluate(scored):
    """Remuestrea los mismos años para ambos baselines y todas las métricas."""
    scored = scored.reset_index(drop=True)
    observed = scored["yield"].to_numpy()
    predicted = scored[MODELS].to_numpy()
    reference = predicted[:, 0]
    groups = scored.groupby(YEAR).indices
    blocks = list(groups.values())
    estimates = compute_metrics(observed, predicted, reference)
    draws = np.random.default_rng(SEED).integers(
        0, len(blocks), size=(REPLICATES, len(blocks))
    )
    samples = []
    for years in draws:
        rows = np.concatenate([blocks[position] for position in years])
        samples.append(compute_metrics(observed[rows], predicted[rows], reference[rows]))
    samples = np.array(samples)
    by_year = {
        year: (len(rows), *compute_metrics(observed[rows], predicted[rows], reference[rows])[0])
        for year, rows in groups.items()
    }
    return {
        "size": len(scored), "regions": scored["adm_id"].nunique(),
        "years": len(blocks), "estimates": estimates,
        "intervals": np.nanpercentile(samples, [2.5, 97.5], axis=0),
        "delta": estimates[0, 1] - estimates[0, 0],
        "delta_interval": np.percentile(samples[:, 0, 1] - samples[:, 0, 0], [2.5, 97.5]),
        "p": exact_paired_test(predicted - observed[:, None], blocks),
        "by_year": by_year,
    }


def metric_table(result):
    return table(
        ["Métrica", *LABELS],
        [(name, *[interval(result["estimates"][i, j], result["intervals"][:, i, j], 3)
                  for j in range(len(MODELS))]) for i, name in enumerate(METRICS)],
    )


def comparison_text(result):
    effect = interval(result["delta"], result["delta_interval"], 3)
    p = result["p"]
    conclusion = (
        "El contraste aporta evidencia de diferencia bajo sus supuestos."
        if p < 0.05 else "No hay evidencia suficiente de diferencia entre los baselines."
    )
    return f"ΔRMSE (tendencia menos media) **{effect} t/ha**. Valor p bilateral **{p:.4f}**. {conclusion}"


def write_report(predictions, training, validation):
    by_year = table(
        ["Año", "Partición", "Regiones evaluadas", "RMSE media (t/ha)", "RMSE tendencia (t/ha)"],
        [
            (year, label, size, f"{mean:.3f}", f"{trend:.3f}")
            for label, result in [("Entrenamiento secuencial", training), ("Validación", validation)]
            for year, (size, mean, trend) in result["by_year"].items()
        ],
    )
    no_history = predictions.loc[predictions["history_count"].eq(0)]
    one_year = predictions.loc[predictions["history_count"].eq(1)]
    coverage = table(
        ["Región", "Año", "Años previos", "Tratamiento"],
        [(row.adm_id, row.harvest_year, row.history_count,
          "Sin puntuación en ambos" if row.history_count == 0 else "Media para ambos")
         for row in pd.concat([no_history, one_year]).itertuples()],
    )
    report = f"""# Fase 3 · Baselines regionales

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

{coverage}

## 2. Métricas e incertidumbre

El sesgo es predicción menos observación. Un valor positivo indica
sobreestimación. Para el RMSE relativo se divide primero el error de cada
muestra por la media histórica previa de su región, y luego se calcula el
RMSE de esos errores relativos en porcentaje.

Cada métrica lleva un IC del 95 % con {REPLICATES} réplicas bootstrap
y semilla {SEED}. La unidad de remuestreo es el año completo. Se remuestrean
las predicciones ya generadas en el orden cronológico original. Al repetir un
año se repiten todas sus regiones y ambos métodos comparten los mismos años
remuestreados. Los baselines son deterministas.

### Comprobación interna de entrenamiento ({FIRST_FORECAST}–{TRAIN_END})

**{training["size"]} muestras evaluadas de {training["regions"]} regiones y
{training["years"]} años**.

{metric_table(training)}

{comparison_text(training)}

### Validación ({TRAIN_END + 1}–{VALIDATION_END})

**{validation["size"]} muestras evaluadas de {validation["regions"]} regiones y
{validation["years"]} años**.

{metric_table(validation)}

{comparison_text(validation)}

![Métricas de los baselines en validación]({FIGURE})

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

{by_year}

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
"""
    (ROOT / "FASE_3.md").write_text(report, encoding="utf-8")


def make_plot(result):
    """Dibuja cuatro métricas en unidades de rendimiento, cada una con su IC."""
    image = Image.new("RGB", (1320, 660), "white")
    draw = ImageDraw.Draw(image)
    large, heading, normal, small = font(34, True), font(23, True), font(18), font(16)
    colors = [BLUE, "#9d4b28"]
    draw.text((40, 26), "Modelos de referencia en validación", font=large, fill=INK)
    draw.text((41, 80), "2015–2017 · IC del 95 % por bootstrap de años completos",
              font=normal, fill=MUTED)
    for x, label, color in zip([44, 252], LABELS, colors):
        draw.ellipse((x, 125, x + 12, 137), fill=color)
        draw.text((x + 21, 131), label, font=normal, fill=INK, anchor="lm")

    for (x0, y0), index, title in zip(
        [(42, 189), (690, 189), (42, 410), (690, 410)],
        [0, 1, 5, 3], ["RMSE", "MAE", "Mediana del error absoluto", "Sesgo medio"],
    ):
        draw.text((x0, y0), title, font=heading, fill=INK)
        low, high = result["intervals"][:, index]
        # Ejes comunes de 0 a un máximo entero en las métricas de error absoluto.
        upper = max(1, np.ceil(result["intervals"][1, [0, 1, 5]].max()))
        lower = 0
        if index == 3:
            upper = max(0.5, np.ceil(2 * np.abs([low, high]).max()) / 2)
            lower = -upper
        left, right = x0 + 13, x0 + 581

        def x(value):
            return left + (value - lower) / (upper - lower) * (right - left)

        for tick in np.linspace(lower, upper, 5):
            tick_x = x(tick)
            draw.line((tick_x, y0 + 52, tick_x, y0 + 151), fill=GRID, width=2)
            draw.text((tick_x, y0 + 158), f"{tick:g}", font=small, fill=MUTED, anchor="mt")
        for offset, value, lo, hi, color in zip(
            [75, 120], result["estimates"][index], low, high, colors,
        ):
            y = y0 + offset
            draw.line((x(lo), y, x(hi), y), fill=color, width=3)
            for bound in lo, hi:
                draw.line((x(bound), y - 6, x(bound), y + 6), fill=color, width=2)
            draw.ellipse((x(value) - 6, y - 6, x(value) + 6, y + 6), fill=color)
        draw.text(((left + right) / 2, y0 + 189), "t/ha", font=small, fill=MUTED, anchor="mt")
    image.save(ROOT / FIGURE)


def main():
    base = pd.read_csv(
        ROOT / "dataset_base.csv", usecols=["adm_id", YEAR, "split", "yield"],
        dtype={"adm_id": "string"},
    ).query(f"{YEAR} <= {VALIDATION_END}")

    # Bloque 1. Genera pronósticos y comprueba que todo historial sea anterior.
    predictions = build_predictions(base, FIRST_FORECAST, VALIDATION_END)
    scored = predictions.dropna(subset=MODELS)
    if not scored["last_history_year"].lt(scored[YEAR]).all():
        raise ValueError("El historial incluye un año no anterior al pronóstico.")
    print(f"Pronósticos disponibles para ambos baselines: {len(scored)} de {len(predictions)}.")

    # Bloque 2. Puntúa los mismos pares en ambas particiones y remuestrea por año.
    training = evaluate(scored.loc[scored["split"].eq("train")])
    validation = evaluate(scored.loc[scored["split"].eq("validation")])
    print(f"Comprobación de entrenamiento: {training['size']} muestras, {training['years']} años.")
    print(f"Validación: {validation['size']} muestras, {validation['years']} años.")

    # Bloque 3. Compara los errores pareados y exporta la comprobación.
    print(metric_table(validation))
    print(comparison_text(validation))
    write_report(predictions, training, validation)
    make_plot(validation)


if __name__ == "__main__":
    main()

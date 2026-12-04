"""EDA del rendimiento de entrenamiento y auditoría de las fuentes."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

from fase_0 import ROOT, STATIC, table


YEAR = "harvest_year"
SEED = 42
REPLICATES = 1000
FIGURE = "fase_2_graficos.png"
FEATURES = {
    "latitude": "Latitud", "longitude": "Longitud",
    "region_area": "Superficie regional", "crop_area": "Superficie de maíz (máscara)",
    "crop_area_percentage": "Porcentaje de maíz", "sos": "Inicio de temporada",
    "eos": "Fin de temporada", "awc": "Capacidad de agua del suelo",
    "bulk_density": "Densidad aparente",
}


def read_source(name, columns):
    return pd.read_csv(
        ROOT / "cybench-data" / f"{name}_maize_ES.csv",
        usecols=columns, dtype={"adm_id": "string", "date": "string"},
    )


def limits(values, axis=0):
    return np.nanpercentile(values, [2.5, 97.5], axis=axis)


def interval(value, bounds, digits=2):
    low, high = bounds
    return f"{value:.{digits}f} [{low:.{digits}f}, {high:.{digits}f}]"


def distribution(values, bins):
    # Las barras son proporciones de observaciones, no densidades.
    q25, q75 = np.quantile(values, [0.25, 0.75])
    summary = [values.mean(), np.median(values), q75 - q25]
    return np.array(summary), np.histogram(values, bins=bins)[0] / len(values)


def spearman(rows):
    # Pearson sobre los rangos medios reproduce Spearman con empates.
    ranks = pd.DataFrame(rows).rank(method="average").to_numpy()
    return np.corrcoef(ranks, rowvar=False)[0, 1:]


def explore_training(train):
    # Bloque 1. Enlaza descriptores estáticos por región y remuestrea años enteros.
    joined = train.copy()
    for source in STATIC:
        header = pd.read_csv(
            ROOT / "cybench-data" / f"{source}_maize_ES.csv", nrows=0
        ).columns
        columns = ["adm_id", *(field for field in FEATURES if field in header)]
        joined = joined.merge(read_source(source, columns), on="adm_id",
                              how="left", validate="many_to_one")

    fields = ["yield", *FEATURES]
    if joined[fields].isna().any().any():
        raise ValueError("Hay valores ausentes en las variables del EDA de entrenamiento.")

    annual = train.groupby(YEAR)["yield"].agg(["median", "size"])
    years = annual.index.to_numpy()
    positions = np.random.default_rng(SEED).integers(
        0, len(years), size=(REPLICATES, len(years))
    )
    blocks = [joined.loc[joined[YEAR].eq(year), fields].to_numpy() for year in years]
    bins = np.histogram_bin_edges(train["yield"].to_numpy(), bins="fd")
    exact_dist, exact_hist = distribution(train["yield"].to_numpy(), bins)
    exact_corr = spearman(joined[fields].to_numpy())
    dist_draws, hist_draws, corr_draws = [], [], []
    for draw in positions:
        rows = np.concatenate([blocks[position] for position in draw])
        summary, hist = distribution(rows[:, 0], bins)
        dist_draws.append(summary)
        hist_draws.append(hist)
        corr_draws.append(spearman(rows))

    # Bloque 2. Tendencia de medianas anuales y variabilidad regional.
    year_offset = years - years[0]
    trend = np.polyfit(year_offset, annual["median"], deg=1)
    trend_draws = np.array([
        np.polyfit(year_offset[draw], annual["median"].to_numpy()[draw], deg=1)
        for draw in positions if np.unique(draw).size > 1
    ])
    region_values = train.pivot(index=YEAR, columns="adm_id", values="yield").reindex(years)
    value_matrix = region_values.to_numpy()
    q25, medians, q75 = np.nanpercentile(value_matrix, [25, 50, 75], axis=0)
    region_draws = value_matrix[positions]
    represented = np.isfinite(region_draws).sum(axis=1)
    if np.any(represented == 0):
        # Los datos actuales tienen al menos un registro por región en cada réplica.
        # El cálculo por columna maneja también regiones con historiales más cortos.
        region_q = np.full((3, REPLICATES, value_matrix.shape[1]), np.nan)
        for column in range(value_matrix.shape[1]):
            present = represented[:, column] > 0
            region_q[:, present, column] = np.nanpercentile(
                region_draws[present, :, column], [25, 50, 75], axis=1
            )
    else:
        region_q = np.nanpercentile(region_draws, [25, 50, 75], axis=1)
    # Una sola cosecha distinta no permite calcular dispersión aunque se repita al remuestrear.
    distinct_years = np.zeros((REPLICATES, len(years)), dtype=bool)
    distinct_years[np.arange(REPLICATES)[:, None], positions] = True
    usable_iqr = distinct_years.astype(int) @ np.isfinite(value_matrix) >= 2
    iqr_draws = np.where(usable_iqr, region_q[2] - region_q[0], np.nan)
    region_median_ci = limits(region_q[1])
    region_iqr_ci = limits(iqr_draws)
    regions = pd.DataFrame({
        "años": region_values.count(), "mediana": medians, "ric": q75 - q25,
        "mediana_inf": region_median_ci[0], "mediana_sup": region_median_ci[1],
        "ric_inf": region_iqr_ci[0], "ric_sup": region_iqr_ci[1],
        "replicas_ric": usable_iqr.sum(axis=0),
    }).sort_values("ric", ascending=False)

    quartiles = train["yield"].quantile([0.25, 0.75])
    outlier_limits = quartiles + np.array([-1.5, 1.5]) * exact_dist[2]
    extreme = train.loc[
        (train["yield"] < outlier_limits.iloc[0]) | (train["yield"] > outlier_limits.iloc[1])
    ].sort_values("yield")
    regional_quartiles = train.groupby("adm_id")["yield"].quantile([0.25, 0.75]).unstack()
    regional_iqr = regional_quartiles[0.75] - regional_quartiles[0.25]
    lower = train["adm_id"].map(regional_quartiles[0.25] - 1.5 * regional_iqr)
    upper = train["adm_id"].map(regional_quartiles[0.75] + 1.5 * regional_iqr)
    below = train["yield"] < lower
    above = train["yield"] > upper
    regional_extreme = train.loc[below | above].assign(
        lado=np.where(below.loc[below | above], "Bajo", "Alto")
    ).sort_values(["adm_id", YEAR])
    return {
        "annual": annual, "trend": trend, "trend_ci": limits(trend_draws[:, 0]),
        "annual_fit": np.polyval(trend, year_offset),
        "annual_ci": limits(trend_draws[:, :1] * year_offset + trend_draws[:, 1:]),
        "dist": exact_dist, "dist_ci": limits(dist_draws),
        "bins": bins, "hist": exact_hist, "hist_ci": limits(hist_draws),
        "corr": exact_corr, "corr_ci": limits(corr_draws),
        "regions": regions, "extreme": extreme, "outlier_limits": outlier_limits,
        "regional_extreme": regional_extreme,
    }


def audit_satellite(keys, source):
    # Bloque 3. Busca fechas ausentes respecto a la unión de fechas nacionales.
    series = read_source(source, ["adm_id", "date"])
    series["date"] = pd.to_datetime(series["date"], format="%Y%m%d")
    cadence = (
        series.sort_values(["adm_id", "date"]).groupby("adm_id")["date"]
        .diff().dt.days.value_counts()
    )
    series[YEAR] = series["date"].dt.year
    calendars = series.groupby(YEAR)["date"].unique()
    observed = series.groupby(["adm_id", YEAR])["date"].agg(set)
    rows = []
    for adm_id, year, split in keys.itertuples(index=False, name=None):
        calendar = sorted(calendars[year])
        dates = observed.get((adm_id, year), set())
        missing = [date not in dates for date in calendar]
        # Diferencia entre bloques consecutivos de fechas ausentes y huecos aislados.
        run = longest = 0
        for absent in missing:
            run = run + 1 if absent else 0
            longest = max(longest, run)
        rows.append((adm_id, year, split, len(calendar), len(dates), sum(missing), longest))
    gaps = pd.DataFrame(rows, columns=[
        "adm_id", YEAR, "split", "esperadas", "observadas", "ausentes", "racha",
    ])
    return gaps, cadence


def write_report(train, base_keys, results, satellite):
    annual = results["annual"]
    regions = results["regions"]
    extreme = results["extreme"]
    regional_extreme = results["regional_extreme"]
    outlier_low, outlier_high = results["outlier_limits"]
    correlations = table(
        ["Variable", "ρ de Spearman [IC 95 %]"],
        [(label, interval(results["corr"][i], results["corr_ci"][:, i]))
         for i, label in enumerate(FEATURES.values())],
    )
    regional = table(
        ["Región", "Años", "Mediana [IC 95 %]", "RIC [IC 95 %]", "Réplicas válidas del RIC"],
        [(region, int(row.años), interval(row.mediana, (row.mediana_inf, row.mediana_sup)),
          interval(row.ric, (row.ric_inf, row.ric_sup)), int(row.replicas_ric))
         for region, row in regions.iterrows()],
    )
    gaps_rows, cadence_rows, worst_rows = [], [], []
    years = sorted(base_keys[YEAR].unique())
    for name, (gaps, cadence) in satellite.items():
        cadence_rows.append((name.upper(), ", ".join(
            f"{int(days)} días ({count})" for days, count in cadence.head(3).items()
        )))
        for label, rows in [
            ("2003–2020", gaps), ("Entrenamiento", gaps.loc[gaps["split"].eq("train")]),
            ("2020", gaps.loc[gaps[YEAR].eq(2020)]),
        ]:
            gaps_rows.append((
                name.upper(), label, len(rows), int(rows["ausentes"].gt(0).sum()),
                int(rows["observadas"].sum()), int(rows["ausentes"].sum()),
                int(rows["racha"].max()),
            ))
        worst = gaps.sort_values(["ausentes", YEAR, "adm_id"], ascending=[False, True, True]).iloc[0]
        if worst["ausentes"] > 0:
            worst_rows.append((name.upper(), "Más ausencias", worst["adm_id"], worst[YEAR], worst["observadas"],
                               worst["esperadas"], worst["racha"]))
            longest = gaps.sort_values(["racha", "ausentes"], ascending=False).iloc[0]
            worst_rows.append((name.upper(), "Mayor racha", longest["adm_id"], longest[YEAR],
                               longest["observadas"], longest["esperadas"], longest["racha"]))
    gaps_table = table(
        ["Serie", "Periodo", "Pares región–año", "Pares con huecos", "Fechas observadas",
         "Fechas ausentes", "Máximo de ausencias consecutivas"], gaps_rows,
    )
    raw_2020 = read_source("yield", ["adm_id", YEAR, "harvest_area", "production", "yield"]).query(
        f"{YEAR} == 2020"
    )
    clean_2020 = base_keys.loc[base_keys[YEAR].eq(2020), "adm_id"]
    invalid_2020 = raw_2020.loc[raw_2020["yield"].le(0) | raw_2020["harvest_area"].eq(0)]
    absent_2020 = sorted(set(base_keys["adm_id"]) - set(raw_2020["adm_id"]))
    report = f"""# Fase 2 · Análisis exploratorio

El rendimiento se explora con las **{len(train)} observaciones de
{train["adm_id"].nunique()} regiones en {len(annual)} años de entrenamiento
({annual.index.min()}–{annual.index.max()})**. La inspección del test se limita
a calidad del registro y disponibilidad de las fuentes. Los intervalos son
percentiles del **bootstrap por año completo**, con {REPLICATES} réplicas y
semilla {SEED}. Cada réplica conserva todas las regiones disponibles de los
años remuestreados, incluidas sus repeticiones.

![Gráficos del análisis exploratorio]({FIGURE})

## 1. Distribución y atípicos

{table(["Estadístico (t/ha)", "Estimación [IC 95 %]"], [
    (label, interval(results["dist"][i], results["dist_ci"][:, i]))
    for i, label in enumerate(["Media", "Mediana", "Rango intercuartílico (RIC)"])
])}

La regla descriptiva de Tukey marca valores fuera de **{outlier_low:.2f} a
{outlier_high:.2f} t/ha**. Hay **{len(extreme)} observaciones marcadas**
({int(extreme["yield"].lt(outlier_low).sum())} por debajo y
{int(extreme["yield"].gt(outlier_high).sum())} por encima), de
{extreme["adm_id"].nunique()} regiones y {extreme[YEAR].nunique()} años.
Es una señal para revisar la distribución. Se conservan las cosechas bajas
y los demás valores válidos.

Si se calculan los umbrales por región, quedan **{len(regional_extreme)}
cosechas marcadas** de {regional_extreme["adm_id"].nunique()} regiones en
{regional_extreme[YEAR].nunique()} años
({int(regional_extreme["lado"].eq("Bajo").sum())} bajas y
{int(regional_extreme["lado"].eq("Alto").sum())} altas).
Con pocas cosechas por región, la lista es orientativa.

{table(["Región", "Año", "Rendimiento (t/ha)", "Lado"],
       regional_extreme[["adm_id", YEAR, "yield", "lado"]].itertuples(index=False, name=None))}

## 2. Tendencia anual y variabilidad regional

Pendiente del ajuste sobre las medianas de cada año, con el mismo peso por año:
**{interval(results["trend"][0], results["trend_ci"], 3)} t/ha/año**.
Las medianas anuales resumen cada año observado. La banda del gráfico
corresponde a la recta ajustada en el bootstrap. La composición de regiones
puede cambiar entre años.

{table(["Año", "Muestras", "Mediana observada (t/ha)"],
       [(year, int(row["size"]), f'{row["median"]:.2f}') for year, row in annual.iterrows()])}

El RIC regional mide la distancia entre los percentiles 25 y 75 de las
cosechas observadas de cada región. El gráfico muestra las diez estimaciones
puntuales más altas. Los intervalos se solapan y el orden es descriptivo.

{regional}

## 3. Correlaciones con características estáticas

Spearman mide la asociación monótona. Los descriptores estáticos se repiten
entre años de la misma región y las comparaciones pueden reflejar diferencias
geográficas. Se usan las coordenadas del CSV `location`. Los IC describen la
variación al remuestrear años completos sobre las regiones observadas y son
exploratorios en conjunto.

{correlations}

## 4. Huecos de NDVI y FPAR

Para cada serie y año se compara la región con la unión de fechas observadas
en España. Una fecha ausente en todas las regiones quedaría fuera de esa
referencia. La auditoría usa {len(base_keys)} pares de
{base_keys["adm_id"].nunique()} regiones y {len(years)} años.
Las fechas cuentan como disponibilidades observadas, que se comprobarán dentro
de cada ventana de temporada al construir las variables.

{table(["Serie", "Intervalos más frecuentes entre observaciones de una región"], cadence_rows)}

{gaps_table}

{table(["Serie", "Criterio", "Región", "Año", "Observadas", "Referencia", "Racha de ausencias"],
       worst_rows)}

## 5. Control de calidad de 2020

- Rendimiento original: {len(raw_2020)} registros. El filtro de la fase 1
  retiró {len(invalid_2020)} ({", ".join(invalid_2020["adm_id"])}).
- Base de 2020: {len(clean_2020)} regiones. Regiones de la base general ausentes
  del CSV de rendimiento en 2020: {", ".join(absent_2020)}.
- La tabla de satélite detalla la cobertura de las {len(clean_2020)} regiones
  conservadas. El análisis se limita a calidad y disponibilidad.

## Comprobación pendiente para la fase 6.2

Una vez entrenado el modelo, medir la importancia del grupo NDVI por corte
de temporada. Como comprobación complementaria, volver a entrenar el mismo
modelo con y sin los descriptores de NDVI, usando las mismas particiones
temporales. Comparar en validación el cambio de error y revisar si varía según
la cobertura observada de NDVI. Conservar el número de observaciones que
sustenta cada resumen para poder hacer esa comparación.

## Decisiones y límites

El RIC reduce el peso de los extremos. La regla de Tukey es exploratoria y
el umbral se calcula solo con entrenamiento. La tendencia y las correlaciones
utilizan los {len(annual)} años disponibles en entrenamiento. El bootstrap por
año preserva la dependencia entre regiones de un mismo año. La posible
dependencia entre años consecutivos y el número reducido de años limitan la
interpretación de los intervalos.
"""
    (ROOT / "FASE_2.md").write_text(report, encoding="utf-8")


INK = "#162c39"
MUTED = "#536974"
BLUE = "#126b83"
GRID = "#dbe6ea"
PALE = "#c8e3ec"


def font(size, bold=False):
    name = "segoeuib.ttf" if bold else "segoeui.ttf"
    path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / name
    try:
        return ImageFont.truetype(str(path), size)
    except OSError:
        return ImageFont.truetype("DejaVuSans.ttf", size)


def make_plots(results):
    image = Image.new("RGB", (1480, 1180), "white")
    draw = ImageDraw.Draw(image)
    small, regular, heading = font(17), font(19), font(24, bold=True)

    def dot(x, y, radius=5):
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=BLUE)

    def scale(value, lo, hi, start, end):
        return start + (value - lo) * (end - start) / (hi - lo)

    def vertical_grid(rect, limits_y, ticks, fmt):
        x0, y0, x1, y1 = rect
        for tick in ticks:
            y = scale(tick, *limits_y, y1, y0)
            draw.line((x0, y, x1, y), fill=GRID, width=2)
            draw.text((x0 - 10, y), fmt(tick), font=small, fill=MUTED, anchor="rm")

    def dot_chart(rect, labels, points, bounds, x_range, ticks, unit):
        x0, y0, x1, y1 = rect
        x = lambda value: scale(value, *x_range, x0, x1)
        for tick in ticks:
            draw.line((x(tick), y0, x(tick), y1), fill=GRID, width=2)
            draw.text((x(tick), y1 + 12), f"{tick:g}", font=small, fill=MUTED, anchor="mt")
        for y, label, value, low, high in zip(
            np.linspace(y0 + 19, y1 - 19, len(labels)), labels, points, *bounds
        ):
            draw.text((x0 - 12, y), label, font=small, fill=INK, anchor="rm")
            draw.line((x(low), y, x(high), y), fill=BLUE, width=3)
            for end in x(low), x(high):
                draw.line((end, y - 5, end, y + 5), fill=BLUE, width=2)
            dot(x(value), y)
        draw.text(((x0 + x1) / 2, y1 + 43), unit, font=regular, fill=INK, anchor="mt")

    draw.text((46, 28), "Rendimiento del maíz en entrenamiento", font=font(36, bold=True), fill=INK)
    draw.text((47, 81), "IC del 95 % por bootstrap de años completos, 1.000 réplicas",
              font=regular, fill=MUTED)
    for x, y, title in [
        (46, 145, "Distribución del rendimiento"), (780, 145, "Mediana anual y tendencia"),
        (46, 662, "Variabilidad regional"), (780, 662, "Correlación con variables estáticas"),
    ]:
        draw.text((x, y), title, font=heading, fill=INK)

    rect = (100, 206, 711, 540)
    x0, y0, x1, y1 = rect
    bins = results["bins"]
    high = max(0.10, np.ceil(results["hist_ci"][1].max() * 20) / 20)
    hist_x = lambda value: scale(value, bins[0], bins[-1], x0, x1)
    hist_y = lambda value: scale(value, 0, high, y1, y0)
    vertical_grid(rect, (0, high), np.linspace(0, high, 5), lambda v: f"{v:.0%}")
    for lo, hi, value, bottom, top in zip(
        bins[:-1], bins[1:], results["hist"], *results["hist_ci"]
    ):
        midpoint = hist_x((lo + hi) / 2)
        draw.rectangle((hist_x(lo) + 2, hist_y(value), hist_x(hi) - 2, y1), fill=PALE)
        draw.line((midpoint, hist_y(bottom), midpoint, hist_y(top)), fill=BLUE, width=2)
        for end in hist_y(bottom), hist_y(top):
            draw.line((midpoint - 5, end, midpoint + 5, end), fill=BLUE, width=2)
    for value in np.linspace(bins[0], bins[-1], 6):
        draw.text((hist_x(value), y1 + 12), f"{value:.1f}", font=small, fill=MUTED, anchor="mt")
    draw.text(((x0 + x1) / 2, y1 + 44), "Rendimiento (t/ha)", font=regular, fill=INK, anchor="mt")

    rect = (830, 206, 1435, 540)
    x0, y0, x1, y1 = rect
    annual = results["annual"]["median"]
    years = annual.index.to_numpy()
    bounds = results["annual_ci"]
    lo = np.floor(min(annual.min(), bounds.min()))
    hi = np.ceil(max(annual.max(), bounds.max()))
    trend_x = lambda value: scale(value, years[0] - 0.3, years[-1] + 0.3, x0, x1)
    trend_y = lambda value: scale(value, lo, hi, y1, y0)
    vertical_grid(rect, (lo, hi), np.linspace(lo, hi, int(hi - lo) + 1), lambda v: f"{v:g}")
    lower = [(trend_x(year), trend_y(value)) for year, value in zip(years, bounds[0])]
    upper = [(trend_x(year), trend_y(value)) for year, value in zip(years, bounds[1])]
    draw.polygon(lower + upper[::-1], fill=PALE)
    draw.line([(trend_x(year), trend_y(value)) for year, value in zip(years, results["annual_fit"])],
              fill=BLUE, width=4)
    for year, value in annual.items():
        dot(trend_x(year), trend_y(value))
    for year in [*years[::2], years[-1]]:
        draw.text((trend_x(year), y1 + 12), str(year), font=small, fill=MUTED, anchor="mt")
    draw.text(((x0 + x1) / 2, y1 + 44), "Año de cosecha · Mediana en t/ha",
              font=regular, fill=INK, anchor="mt")

    top = results["regions"].head(10)
    maximum = max(1, np.ceil(top["ric_sup"].max()))
    draw.text((46, 700), "Diez regiones con mayor RIC estimado", font=small, fill=MUTED)
    dot_chart((117, 754, 710, 1085), top.index, top["ric"],
              (top["ric_inf"], top["ric_sup"]), (0, maximum),
              np.linspace(0, maximum, int(maximum) + 1), "Rango intercuartílico (t/ha)")
    dot_chart((1031, 754, 1435, 1085), FEATURES.values(), results["corr"],
              results["corr_ci"], (-1, 1), [-1, -0.5, 0, 0.5, 1], "ρ de Spearman")
    image.save(ROOT / FIGURE)


def main():
    base = pd.read_csv(ROOT / "dataset_base.csv", dtype={"adm_id": "string"})
    train = base.loc[base["split"].eq("train"), ["adm_id", YEAR, "yield"]]
    keys = base[["adm_id", YEAR, "split"]]
    print(f"Rendimiento (entrenamiento): {train.shape[0]} muestras, "
          f"{train['adm_id'].nunique()} regiones y {train[YEAR].nunique()} años")
    results = explore_training(train)
    print(f"Atípicos de Tukey globales: {len(results['extreme'])}; "
          f"por región: {len(results['regional_extreme'])}")
    print(f"Pendiente: {interval(results['trend'][0], results['trend_ci'], 3)} t/ha/año")
    satellite = {name: audit_satellite(keys, name) for name in ("ndvi", "fpar")}
    for name, (gaps, _) in satellite.items():
        print(f"{name.upper()}: {gaps['ausentes'].gt(0).sum()} pares con fechas ausentes")
    make_plots(results)
    write_report(train, keys, results, satellite)


if __name__ == "__main__":
    main()

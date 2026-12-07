"""Entrena el Lasso directe de pretemporada i dibuixa una collita de validació."""

import argparse
import json
import math
import sqlite3
from contextlib import closing
from itertools import combinations, product
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from pyproj import CRS, Transformer
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Lasso, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

matplotlib.use("Agg")

from matplotlib import pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize, to_rgba
from matplotlib.patches import Patch, PathPatch
from matplotlib.path import Path as PlotPath


ROOT = Path(__file__).resolve().parent
YEAR = "harvest_year"
KEYS = ["adm_id", YEAR]
TRAIN_END = 2014
VALIDATION_END = 2017
TEST_END = 2020
ALPHA = 0.01
RIDGE_ALPHA = 10
STATIC = [
    "sos", "eos", "crop_area", "crop_area_percentage", "region_area",
    "awc", "bulk_density", "drainage_class",
]
FEATURES = [*STATIC, "yield_mean_prev", "yield_prev_year"]
RIDGE_FEATURES = [column for column in FEATURES if column not in ("sos", "eos")]
DISTANCE_FEATURE = "dist_km_mitjana_regions"
NEIGHBOR_WEIGHT = 0.20
MAP_WEIGHTS = (0, 0.05, 0.20, 0.40, 0.60, 1)
TEST_MAP_WEIGHTS = (0, .25, .50, .60, .80, 1)
BACKGROUND = "#ffffff"
INK = "#162c39"
MUTED = "#536974"
NO_DATA = "#cdd0d5"
BOUNDARY = "#607483"
PALETTE = ("#fff6a6", "#ffe34f", "#ffb52e", "#fb7d23", "#ed3b25", "#b81725")
IBERIA = "+proj=lcc +lat_1=36 +lat_2=43 +lat_0=40 +lon_0=-3 +datum=WGS84"
CANARY = "+proj=lcc +lat_1=27 +lat_2=30 +lat_0=28 +lon_0=-15.5 +datum=WGS84"


def load_data():
    columns = [*KEYS, "yield", *STATIC]
    source = pd.read_csv(
        ROOT / "dades_lasso.csv", usecols=columns, dtype={"adm_id": "string"}
    )
    if source[KEYS].isna().any().any() or source.duplicated(KEYS).any():
        raise ValueError("El CSV ha de tenir una clau vàlida i única per regió i any.")
    if not source[YEAR].between(2003, VALIDATION_END).all():
        raise ValueError("El CSV de reproducció només ha d'incloure els anys 2003–2017.")
    if not (np.isfinite(source["yield"]) & source["yield"].gt(0)).all():
        raise ValueError("El CSV ha de contenir rendiments de referència positius i finits.")
    return source


def add_history(source):
    """Calcula els predictors d'historial només amb collites prèvies de la regió."""
    data = source.sort_values(KEYS).reset_index(drop=True)
    historical_means, previous_yields = [], []
    for _, group in data.groupby("adm_id", sort=False):
        yields = group.set_index(YEAR)["yield"]
        for year in yields.index:
            historical_means.append(yields.loc[yields.index < year].mean())
            previous_yields.append(yields.get(year - 1, np.nan))
    data["yield_mean_prev"] = historical_means
    data["yield_prev_year"] = previous_yields
    return data


def make_preprocessor(features, *, drop_drainage=None):
    numeric = [column for column in features if column != "drainage_class"]
    return ColumnTransformer([
        ("numeric", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), numeric),
        ("drainage", make_pipeline(
            SimpleImputer(strategy="most_frequent"),
            OneHotEncoder(drop=drop_drainage, handle_unknown="ignore", sparse_output=False),
        ), ["drainage_class"]),
    ])


def fit_lasso(train):
    scaled_lasso = TransformedTargetRegressor(
        regressor=Lasso(alpha=ALPHA, max_iter=50_000, tol=1e-5), transformer=StandardScaler()
    )
    return make_pipeline(make_preprocessor(FEATURES), scaled_lasso).fit(
        train[FEATURES], train["yield"]
    )


def fit_ridge(train, features=RIDGE_FEATURES):
    preprocessing = make_preprocessor(features, drop_drainage=[4])
    model = Ridge(alpha=RIDGE_ALPHA, solver="svd")
    return make_pipeline(preprocessing, model).fit(train[features], train["yield"])


def predict_validation():
    data = add_history(load_data())
    train = data.loc[data[YEAR].le(TRAIN_END)].dropna(subset=["yield_mean_prev"])
    validation = data.loc[data[YEAR].gt(TRAIN_END)].copy()
    model = fit_lasso(train)
    validation["prediction"] = model.predict(validation[FEATURES])
    if not np.isfinite(validation["prediction"]).all():
        raise ValueError("S'han generat prediccions no finites.")
    errors = validation["prediction"] - validation["yield"]
    coefficients = model.steps[-1][1].regressor_.coef_
    print(f"Entrenament: {len(train)} files. Validació: {len(validation)} files.")
    print(f"RMSE: {np.sqrt(np.mean(np.square(errors))):.3f} t/ha. MAE: {errors.abs().mean():.3f} t/ha.")
    print(f"Coeficients actius: {np.count_nonzero(coefficients)} de {len(coefficients)}.")
    return validation


def load_test(last_year=TEST_END):
    static_columns = ", ".join(f't."{column}"' for column in STATIC)
    path = (ROOT / "dades_completes.sqlite").as_uri()
    with closing(sqlite3.connect(f"{path}?mode=ro", uri=True)) as database:
        test = pd.read_sql_query(
            f"""
            SELECT b.adm_id, b.harvest_year, b.yield, {static_columns}
            FROM dataset_base AS b
            JOIN tall_0 AS t USING (adm_id, harvest_year)
            WHERE b.split = 'test' AND t.split = 'test'
                AND b.harvest_year BETWEEN ? AND ?
            """,
            database, params=(VALIDATION_END + 1, last_year), dtype={"adm_id": "string"},
        )
    if set(test[YEAR]) != set(range(VALIDATION_END + 1, last_year + 1)):
        raise ValueError("Falta algun any de test.")
    if not (np.isfinite(test["yield"]) & test["yield"].gt(0)).all():
        raise ValueError("El test conté rendiments invàlids.")
    return test


def mean_regional_distances():
    prefix = "dist_km_"
    source = pd.read_csv(
        ROOT / "dades_lasso_distancies.csv",
        usecols=lambda col: col == "adm_id" or col.startswith(prefix),
        dtype={"adm_id": "string"},
    ).drop_duplicates()
    matrix = source.set_index("adm_id").sort_index()
    matrix.columns = matrix.columns.str.removeprefix(prefix)
    if not matrix.index.is_unique or set(matrix.index) != set(matrix.columns) or len(matrix) < 2:
        raise ValueError("La matriu ha de tenir una fila i una columna per regió.")
    km = matrix.loc[:, matrix.index].to_numpy(dtype=float)
    if (not np.isfinite(km).all() or (km < 0).any()
            or not np.allclose(km, km.T) or not np.allclose(np.diag(km), 0)):
        raise ValueError("Calen distàncies vàlides, simètriques i zero a la diagonal.")
    return pd.Series(km.sum(axis=1) / (len(km) - 1), index=matrix.index, name=DISTANCE_FEATURE)


def attach_distances(timeline):
    data = timeline.join(mean_regional_distances(), on="adm_id", validate="many_to_one")
    if data[DISTANCE_FEATURE].isna().any():
        raise ValueError("Almenys una regió de la mostra no té distàncies.")
    return data


def predict_distance_validation():
    # El 2018 forma part d'aquesta validació retrospectiva. No es llegeixen 2019–2020.
    timeline = add_history(pd.concat([load_data(), load_test(2018)], ignore_index=True))
    data = attach_distances(timeline)
    train = data.loc[data[YEAR].le(TRAIN_END)].dropna(subset=["yield_mean_prev"])
    validation = data.loc[data[YEAR].gt(TRAIN_END)].copy()
    distance_features = [*RIDGE_FEATURES, DISTANCE_FEATURE]
    control = fit_ridge(train)
    spatial = fit_ridge(train, distance_features)
    validation["sense_distancia"] = control.predict(validation[RIDGE_FEATURES])
    validation["amb_distancia"] = spatial.predict(validation[distance_features])
    return validation


def print_validation_comparison(validation, columns, labels):
    squared = validation[columns].sub(validation["yield"], axis=0).pow(2)
    annual_groups = squared.groupby(validation[YEAR])
    sums = annual_groups.sum().to_numpy()
    sizes = annual_groups.size().to_numpy()
    rmse = np.sqrt(sums.sum(axis=0) / sizes.sum())
    draws = np.random.default_rng(42).integers(0, len(sizes), size=(1000, len(sizes)))
    replicates = np.sqrt(sums[draws].sum(axis=1) / sizes[draws].sum(axis=1)[:, None])
    bounds = np.percentile(replicates, [2.5, 97.5], axis=0)
    difference = rmse[1] - rmse[0]
    difference_bounds = np.percentile(replicates[:, 1] - replicates[:, 0], [2.5, 97.5])
    permutations = []
    for swaps in product((False, True), repeat=len(sizes)):
        shuffled = np.array([s[::-1] if swap else s for s, swap in zip(sums, swaps)])
        pair = np.sqrt(shuffled.sum(axis=0) / sizes.sum())
        permutations.append(pair[1] - pair[0])
    p = np.mean(np.abs(permutations) >= abs(difference) - 1e-12)
    print(f"Validació 2015–2018: {len(validation)} collites, "
          f"{validation['adm_id'].nunique()} regions.")
    for index, name in enumerate(labels):
        print(f"{name}: {rmse[index]:.3f} t/ha "
              f"[IC 95 %: {bounds[0, index]:.3f}, {bounds[1, index]:.3f}].")
    print(f"Diferència (segon − primer): {difference:+.3f} t/ha "
          f"[{difference_bounds[0]:+.3f}, {difference_bounds[1]:+.3f}]. p = {p:.3f}.")
    for year, row in zip(annual_groups.size().index, np.sqrt(sums / sizes[:, None])):
        print(f"{year}: {row[0]:.3f} i {row[1]:.3f} t/ha, respectivament.")


def print_distance_validation():
    print_validation_comparison(
        predict_distance_validation(),
        ["sense_distancia", "amb_distancia"],
        ["Sense distància", "Amb distància"],
    )


def predict_test(train_end=TRAIN_END, model_name="lasso", *, with_distance=False):
    timeline = add_history(pd.concat([load_data(), load_test()], ignore_index=True))
    if with_distance:
        if model_name != "ridge":
            raise ValueError("La distància només s'ha implementat per al Ridge.")
        timeline = attach_distances(timeline)
    train = timeline.loc[timeline[YEAR].le(train_end)].dropna(subset=["yield_mean_prev"])
    if model_name == "ridge":
        features = [*RIDGE_FEATURES, DISTANCE_FEATURE] if with_distance else RIDGE_FEATURES
        model = fit_ridge(train, features)
    else:
        model, features = fit_lasso(train), FEATURES

    # Després de l'ajust, només s'actualitza l'historial amb collites anteriors.
    test_start = max(train_end, VALIDATION_END) + 1
    test = timeline.loc[timeline[YEAR].ge(test_start)].copy()
    test["prediction"] = model.predict(test[features])
    return test


def print_test_rmse(train_end=TRAIN_END, model_name="lasso"):
    test = predict_test(train_end, model_name)
    squared_errors = (test["prediction"] - test["yield"]).pow(2)
    annual = squared_errors.groupby(test[YEAR]).agg(["sum", "size"])
    annual_sums = annual["sum"].to_numpy()
    annual_sizes = annual["size"].to_numpy()
    draws = np.random.default_rng(42).integers(0, len(annual), size=(1000, len(annual)))
    replicates = np.sqrt(annual_sums[draws].sum(axis=1) / annual_sizes[draws].sum(axis=1))
    lower, upper = np.percentile(replicates, [2.5, 97.5])
    rmse = np.sqrt(squared_errors.mean())
    print(f"{model_name.title()}. Ajust fins al {train_end}. Test {test[YEAR].min()}–{TEST_END}: "
          f"{len(test)} mostres, {test['adm_id'].nunique()} regions.")
    print(f"RMSE: {rmse:.3f} t/ha [IC 95 %: {lower:.3f}, {upper:.3f}].")
    for year, row in annual.iterrows():
        print(f"{year}: {int(row['size'])} mostres, RMSE {np.sqrt(row['sum'] / row['size']):.3f} t/ha.")


def index_predictions(validation):
    predictions = {
        int(year): dict(zip(group["adm_id"], group["prediction"]))
        for year, group in validation.groupby(YEAR)
    }
    return predictions


def load_shapes():
    source = ROOT / "ES_regions.geojson"
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    shapes = {}
    for feature in data["features"]:
        region = feature["properties"]["adm_id"]
        geom = feature["geometry"]
        if region in shapes:
            raise ValueError(f"El GeoJSON té més d'una geometria per a {region}.")
        if geom["type"] not in ("Polygon", "MultiPolygon"):
            raise ValueError(f"Geometria inesperada de {region}: {geom['type']}.")
        shapes[region] = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return shapes


def border_neighbors(shapes):
    """Considera veïnat només quan la frontera té longitud positiva."""
    from shapely.geometry import shape

    boundaries = {
        region: shape({"type": "MultiPolygon", "coordinates": polygons}).boundary
        for region, polygons in shapes.items()
    }
    neighbors = {region: set() for region in boundaries}
    for first, second in combinations(boundaries, 2):
        if boundaries[first].intersection(boundaries[second]).length > 0:
            neighbors[first].add(second)
            neighbors[second].add(first)
    return neighbors


def smooth_border_predictions(validation, neighbors, source="amb_distancia", weight=NEIGHBOR_WEIGHT):
    """Combina prediccions originals del mateix any en un únic pas."""
    if validation.duplicated(KEYS).any() or not np.isfinite(validation[source]).all():
        raise ValueError("Cal una predicció finita per regió i any.")
    if not 0 <= weight <= 1:
        raise ValueError("El pes dels veïns ha d'estar entre 0 i 1.")
    if missing := set(validation["adm_id"]) - neighbors.keys():
        raise ValueError(f"Falten polígons per a {', '.join(sorted(missing))}.")
    predictions = {
        int(year): dict(zip(group["adm_id"], group[source]))
        for year, group in validation.groupby(YEAR)
    }
    counts, means, adjusted = [], [], []
    for region, year, value in validation[[*KEYS, source]].itertuples(index=False, name=None):
        originals = predictions[year]
        available = sorted(neighbors[region] & originals.keys())
        counts.append(len(available))
        mean = float(np.mean([originals[other] for other in available])) if available else np.nan
        means.append(mean)
        adjusted.append((1 - weight) * value + weight * mean if available else value)
    return validation.assign(veins_amb_prediccio=counts, mitjana_veins=means,
                             prediccio_suavitzada=adjusted)


def validate_border_predictions(output=None):
    original = predict_distance_validation()
    neighbors = border_neighbors(load_shapes())
    adjusted = smooth_border_predictions(original, neighbors)
    print(f"Fronteres compartides al GeoJSON: {sum(map(len, neighbors.values())) // 2}. "
          f"Collites amb veïns avaluables: {(adjusted['veins_amb_prediccio'] > 0).sum()} de {len(adjusted)}.")
    print_validation_comparison(
        adjusted, ["amb_distancia", "prediccio_suavitzada"], ["Ridge original", "Ridge suavitzat"],
    )
    if output is not None:
        columns = [*KEYS, "yield", "amb_distancia", "veins_amb_prediccio",
                   "mitjana_veins", "prediccio_suavitzada"]
        adjusted[columns].to_csv(output, index=False, lineterminator="\n")


def project_region(polygons, transformer):
    rings = []
    for polygon in polygons:
        for index, ring in enumerate(polygon):
            lon, lat = np.asarray(ring).T
            x, y = transformer.transform(lon, lat)
            vertices = np.column_stack((x, y))
            if not np.array_equal(vertices[0], vertices[-1]):
                vertices = np.vstack((vertices, vertices[0]))
            # El camí usa sentits oposats per al contorn exterior i els forats.
            area = np.sum(
                vertices[:-1, 0] * vertices[1:, 1] - vertices[1:, 0] * vertices[:-1, 1]
            )
            if (area > 0) != (index == 0):
                vertices = vertices[::-1]
            codes = np.full(len(vertices), PlotPath.LINETO, dtype=np.uint8)
            codes[0], codes[-1] = PlotPath.MOVETO, PlotPath.CLOSEPOLY
            rings.append(PlotPath(vertices, codes))
    return PlotPath.make_compound_path(*rings)


def draw_regions(ax, shapes, predictions, projection, scale, *, boundary=BOUNDARY):
    transformer = Transformer.from_crs(4326, CRS.from_proj4(projection), always_xy=True)
    paths = []
    for region, polygons in shapes.items():
        path = project_region(polygons, transformer)
        paths.append(path)
        color = scale.to_rgba(predictions[region]) if region in predictions else NO_DATA
        patch = PathPatch(path, facecolor=color, edgecolor=boundary, linewidth=0.56)
        patch.set_gid(region)
        ax.add_patch(patch)
    coordinates = np.vstack([path.vertices for path in paths])
    minimum, maximum = coordinates.min(axis=0), coordinates.max(axis=0)
    padding = (maximum - minimum) * 0.035
    ax.set_xlim(minimum[0] - padding[0], maximum[0] + padding[0])
    ax.set_ylim(minimum[1] - padding[1], maximum[1] + padding[1])
    ax.set_aspect("equal")
    ax.set_axis_off()


def make_map(shapes, predictions, year, destination=None):
    values = predictions[year]
    without_shape = values.keys() - shapes.keys()
    if without_shape:
        raise ValueError(f"Falten geometries per a {', '.join(sorted(without_shape))}.")
    # Una escala comuna de validació permet comparar també els tres anys.
    all_values = [value for regions in predictions.values() for value in regions.values()]
    low, high = 2 * math.floor(min(all_values) / 2), 2 * math.ceil(max(all_values) / 2)
    palette = LinearSegmentedColormap.from_list("rendiment", PALETTE)
    scale = ScalarMappable(norm=Normalize(vmin=low, vmax=high), cmap=palette)

    fig = plt.figure(figsize=(12, 8.6), facecolor=BACKGROUND)
    fig.text(0.06, 0.943, "Rendiment previst del blat de moro",
             fontsize=26, fontweight="bold", color=INK)
    fig.text(0.06, 0.900, f"Espanya · Collita de {year} · Lasso abans de la temporada",
             fontsize=14, color=MUTED)

    # ES7 identifica Canàries en el GeoJSON del projecte.
    mainland = {region: polygons for region, polygons in shapes.items() if not region.startswith("ES7")}
    islands = {region: polygons for region, polygons in shapes.items() if region.startswith("ES7")}
    ax = fig.add_axes((0.06, 0.252, 0.89, 0.626))
    draw_regions(ax, mainland, values, IBERIA, scale)
    inset_box = fig.add_axes((0.062, 0.064, 0.289, 0.156), facecolor="#f9fbfc")
    for spine in inset_box.spines.values():
        spine.set_edgecolor("#d7e1e6")
        spine.set_linewidth(0.8)
    inset_box.set_xticks([])
    inset_box.set_yticks([])
    fig.text(0.078, 0.194, "Illes Canàries", fontsize=11, color=INK, fontweight="bold")
    inset = fig.add_axes((0.077, 0.077, 0.259, 0.102))
    draw_regions(inset, islands, values, CANARY, scale)

    fig.text(0.406, 0.192, "Rendiment predit (t/ha)", color=INK, fontsize=12, fontweight="bold")
    color_ax = fig.add_axes((0.406, 0.144, 0.511, 0.028))
    bar = fig.colorbar(scale, cax=color_ax, orientation="horizontal", ticks=range(low, high + 1, 2))
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=3, colors=MUTED, labelsize=10, pad=4)
    missing = len(shapes) - len(values)
    fig.legend(
        handles=[Patch(facecolor=NO_DATA, edgecolor=BOUNDARY, linewidth=0.5,
                       label=f"Sense predicció ({missing} regions)")],
        loc="lower left", bbox_to_anchor=(0.395, 0.064), frameon=False,
        labelcolor=MUTED, fontsize=10, handlelength=1.5,
    )
    if destination is None:
        destination = ROOT / f"mapa_lasso_{year}.png"
    fig.savefig(destination, dpi=185, facecolor=BACKGROUND)
    plt.close(fig)
    print(f"{destination.name}: {len(values)} regions pintades, {missing} en gris.")


def draw_smoothing_panel(annual, shapes, neighbors, weights, path, title, subtitle):
    mainland = {region: polygons for region, polygons in shapes.items() if not region.startswith("ES7")}
    islands = {region: polygons for region, polygons in shapes.items() if region.startswith("ES7")}
    low = 2 * math.floor(annual["amb_distancia"].min() / 2)
    high = 2 * math.ceil(annual["amb_distancia"].max() / 2)
    palette = LinearSegmentedColormap.from_list("rendiment", PALETTE)
    scale = ScalarMappable(norm=Normalize(vmin=low, vmax=high), cmap=palette)

    rows = math.ceil(len(weights) / 3)
    height = 0.74 / rows
    fig = plt.figure(figsize=(15, 10.1 + 3.2 * (rows - 2)), facecolor=BACKGROUND)
    fig.text(0.047, 0.953, title, fontsize=25, color=INK, fontweight="bold")
    fig.text(0.047, 0.915, subtitle, fontsize=13, color=MUTED)

    for i, weight in enumerate(weights):
        x = 0.045 + 0.312 * (i % 3)
        y = 0.885 - height * (1 + i // 3)
        smoothed = smooth_border_predictions(annual, neighbors, weight=weight)
        values = dict(zip(smoothed["adm_id"], smoothed["prediccio_suavitzada"]))
        weight_label = f"{100 * weight:g}".replace(".", ",")
        fig.text(x + 0.01, y + 0.876 * height, f"{weight_label} % de pes dels veïns",
                 fontsize=14, fontweight="bold", color=INK)
        plot = fig.add_axes((x, y + 0.141 * height, 0.285, 0.719 * height))
        inset = fig.add_axes((x + 0.006, y + 0.049 * height, 0.094, 0.168 * height))
        boundary = to_rgba(BOUNDARY, alpha=0.75 - 0.58 * weight)
        draw_regions(plot, mainland, values, IBERIA, scale, boundary=boundary)
        draw_regions(inset, islands, values, CANARY, scale, boundary=boundary)
        fig.text(x + 0.007, y + 0.001, "Canàries", fontsize=8, color=MUTED)

    fig.text(0.054, 0.101, "Rendiment predit (t/ha)", color=INK, fontsize=11, fontweight="bold")
    color_ax = fig.add_axes((0.054, 0.067, 0.637, 0.02))
    bar = fig.colorbar(scale, cax=color_ax, orientation="horizontal", ticks=range(low, high + 1, 2))
    bar.outline.set_visible(False)
    bar.ax.tick_params(length=3, colors=MUTED, labelsize=10, pad=4)
    fig.legend(
        handles=[Patch(facecolor=NO_DATA, edgecolor=BOUNDARY, linewidth=0.5,
                       label="Sense predicció")],
        loc="lower left", bbox_to_anchor=(0.729, 0.065), frameon=False,
        labelcolor=MUTED, fontsize=10,
    )
    fig.text(0.054, 0.023, "El traç de les fronteres s’atenua. El color continua sent uniforme dins de cada regió.",
             color=MUTED, fontsize=10)
    fig.savefig(path, dpi=185, facecolor=BACKGROUND)
    plt.close(fig)
    print(f"{path.name}: {len(weights)} mapes amb {len(annual)} regions amb predicció.")


def make_smoothing_panel(year, destination):
    shapes = load_shapes()
    neighbors = border_neighbors(shapes)
    path = destination if destination is not None else ROOT / f"mapes_suavitzacio_ridge_{year}.png"
    if year == 2020:
        test = predict_test(2018, "ridge", with_distance=True)
        annual = test.loc[test[YEAR].eq(year)].rename(columns={"prediction": "amb_distancia"})
        print(f"Test del {year}: {len(annual)} collites. Ajust fins al 2018.")
        for weight in TEST_MAP_WEIGHTS:
            result = smooth_border_predictions(annual, neighbors, weight=weight)
            rmse = np.sqrt((result["prediccio_suavitzada"] - result["yield"]).pow(2).mean())
            print(f"{weight:.1%}: {rmse:.5f} t/ha.")
        draw_smoothing_panel(
            annual, shapes, neighbors, TEST_MAP_WEIGHTS, path,
            f"Pes dels veïns al test del {year}",
            "Prediccions de blat de moro · Ridge ajustat fins al 2018 · Escala comuna als sis mapes",
        )
        return

    validation = predict_distance_validation()
    annual = validation.loc[validation[YEAR].eq(year)]
    draw_smoothing_panel(
        annual, shapes, neighbors, MAP_WEIGHTS, path,
        "Com canvia el mapa quan pesen més els veïns?",
        f"Rendiment predit del blat de moro · Ridge de pretemporada · Collita del {year}",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--any", type=int, help="Any de validació que es vol representar.")
    parser.add_argument("--sortida", type=Path, help="Camí alternatiu per al PNG.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--test", action="store_true", help="Calcula l'RMSE del test.")
    mode.add_argument("--valida-distancies", action="store_true",
                      help="Compara Ridge amb i sense la distància mitjana regional.")
    mode.add_argument("--valida-veins", action="store_true",
                      help="Avalua la suavització del Ridge amb fronteres compartides.")
    mode.add_argument("--mapa-suavitzat", action="store_true",
                      help="Dibuixa sis mapes del Ridge amb diferents pesos dels veïns.")
    parser.add_argument("--model", choices=("lasso", "ridge"), help="Model per al test.")
    parser.add_argument("--exporta-prediccions", type=Path,
                        help="Camí opcional del CSV de prediccions amb --valida-veins.")
    parser.add_argument("--entrena-fins", type=int, choices=(TRAIN_END, 2018),
                        help="Últim any inclòs en l'ajust del test (per defecte, 2014).")
    args = parser.parse_args()
    if args.exporta_prediccions is not None and not args.valida_veins:
        parser.error("--exporta-prediccions requereix --valida-veins.")
    if args.test:
        if args.any is not None or args.sortida is not None:
            parser.error("--test no es combina amb --any ni --sortida.")
        print_test_rmse(args.entrena_fins if args.entrena_fins is not None else TRAIN_END,
                        args.model or "lasso")
        return
    if args.entrena_fins is not None or args.model is not None:
        parser.error("--entrena-fins i --model requereixen --test.")
    if args.mapa_suavitzat:
        year = args.any if args.any is not None else 2016
        if not TRAIN_END < year <= 2018 and year != 2020:
            parser.error("--mapa-suavitzat admet els anys del 2015 al 2018 i el test del 2020.")
        make_smoothing_panel(year, args.sortida)
        return
    if args.valida_distancies or args.valida_veins:
        if args.any is not None or args.sortida is not None:
            parser.error("La validació espacial no es combina amb --any ni --sortida.")
        if args.valida_veins:
            validate_border_predictions(args.exporta_prediccions)
        else:
            print_distance_validation()
        return
    predictions = index_predictions(predict_validation())
    year = args.any if args.any is not None else max(
        predictions, key=lambda candidate: (len(predictions[candidate]), candidate)
    )
    if year not in predictions:
        parser.error(f"Anys disponibles: {', '.join(map(str, sorted(predictions)))}.")
    make_map(load_shapes(), predictions, year, args.sortida)


if __name__ == "__main__":
    main()

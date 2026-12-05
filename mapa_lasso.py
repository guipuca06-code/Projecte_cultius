"""Entrena el Lasso directe de pretemporada i dibuixa una collita de validació."""

import argparse
import json
import math
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from pyproj import CRS, Transformer
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Lasso
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

matplotlib.use("Agg")

from matplotlib import pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Patch, PathPatch
from matplotlib.path import Path as PlotPath


ROOT = Path(__file__).resolve().parent
YEAR = "harvest_year"
KEYS = ["adm_id", YEAR]
TRAIN_END = 2014
VALIDATION_END = 2017
ALPHA = 0.01
STATIC = [
    "sos", "eos", "crop_area", "crop_area_percentage", "region_area",
    "awc", "bulk_density", "drainage_class",
]
FEATURES = [*STATIC, "yield_mean_prev", "yield_prev_year"]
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


def fit_lasso(train):
    numeric = [column for column in FEATURES if column != "drainage_class"]
    preprocessing = ColumnTransformer([
        ("numeric", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), numeric),
        ("drainage", make_pipeline(
            SimpleImputer(strategy="most_frequent"),
            OneHotEncoder(handle_unknown="ignore", sparse_output=False),
        ), ["drainage_class"]),
    ])
    scaled_lasso = TransformedTargetRegressor(
        regressor=Lasso(alpha=ALPHA, max_iter=50_000, tol=1e-5), transformer=StandardScaler()
    )
    return make_pipeline(preprocessing, scaled_lasso).fit(train[FEATURES], train["yield"])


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


def draw_regions(ax, shapes, predictions, projection, scale):
    transformer = Transformer.from_crs(4326, CRS.from_proj4(projection), always_xy=True)
    paths = []
    for region, polygons in shapes.items():
        path = project_region(polygons, transformer)
        paths.append(path)
        color = scale.to_rgba(predictions[region]) if region in predictions else NO_DATA
        patch = PathPatch(path, facecolor=color, edgecolor=BOUNDARY, linewidth=0.56)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--any", type=int, help="Any de validació que es vol representar.")
    parser.add_argument("--sortida", type=Path, help="Camí alternatiu per al PNG.")
    args = parser.parse_args()
    predictions = index_predictions(predict_validation())
    year = args.any if args.any is not None else max(
        predictions, key=lambda candidate: (len(predictions[candidate]), candidate)
    )
    if year not in predictions:
        parser.error(f"Anys disponibles: {', '.join(map(str, sorted(predictions)))}.")
    make_map(load_shapes(), predictions, year, args.sortida)


if __name__ == "__main__":
    main()

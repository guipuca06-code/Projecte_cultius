"""Audita las fuentes de maíz en España. Ejecutar con pandas instalado."""

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
SERIES = ("meteo", "soil_moisture", "ndvi", "fpar")
STATIC = ("crop_mask", "crop_calendar", "location", "soil")
SOURCES = ("yield", *SERIES, *STATIC)
PAIR = ["adm_id", "year"]
YIELD_KEY = ["adm_id", "harvest_year"]


def load_sources():
    """Conserva los identificadores y las fechas originales como texto."""
    data = {}
    for source in SOURCES:
        path = ROOT / "cybench-data" / f"{source}_maize_ES.csv"
        data[source] = pd.read_csv(
            path, dtype={"adm_id": "string", "date": "string"}
        )

    path = ROOT / "ES_regions.geojson"
    geojson = json.loads(path.read_text(encoding="utf-8-sig"))
    features = pd.DataFrame([
        {
            **feature["properties"],
            "geometría": (feature["geometry"] or {}).get("type"),
        }
        for feature in geojson["features"]
    ])
    data["GeoJSON"] = features
    return data


def region_ids(frame):
    return set(frame["adm_id"].dropna())


def list_values(values):
    return ", ".join(map(str, sorted(values))) or "—"


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        lines.append("| " + " | ".join(map(str, row)) + " |")
    return "\n".join(lines)


def audit_file(source, frame, dates):
    """Distingue filas idénticas de claves repetidas que podrían discrepar."""
    key = ["adm_id"]
    years = "—"
    if source == "yield":
        key = YIELD_KEY
        years = list_values(frame["harvest_year"].dropna().unique())
    if source in SERIES:
        key.append("date")
        years = list_values(dates[source].dropna().dt.year.unique())

    nulls = frame.isna().sum()
    null_detail = ", ".join(
        f"`{column}` ({count})" for column, count in nulls.items() if count
    ) or "—"
    complete_key = frame[key].notna().all(axis=1)
    if source in SERIES:
        complete_key &= dates[source].notna()
    return (
        source, f"{frame.shape[0]} × {frame.shape[1]}",
        len(region_ids(frame)), years, null_detail, (~complete_key).sum(),
        frame.duplicated().sum(), frame.loc[complete_key].duplicated(key).sum(),
    )


def audit_regions(data):
    """Cuenta coincidencias por identificador, independientemente del año."""
    yield_regions = region_ids(data["yield"])
    rows = []
    for source, frame in data.items():
        ids = region_ids(frame)
        rows.append((
            source, len(yield_regions & ids), list_values(yield_regions - ids),
            list_values(ids - yield_regions),
        ))
    return rows


def audit_coverage(data, dates):
    """Cruza claves únicas para que varias observaciones cuenten como un año."""
    target = data["yield"].rename(columns={"harvest_year": "year"})
    target_pairs = target[PAIR].dropna().drop_duplicates()
    coverage = target_pairs.copy()
    for source in SERIES:
        annual = data[source][["adm_id"]].assign(year=dates[source].dt.year)
        observed_pairs = annual[PAIR].dropna().drop_duplicates()
        coverage = coverage.merge(
            observed_pairs.assign(**{source: True}), on=PAIR, how="left",
            validate="one_to_one",
        )
        coverage[source] = coverage[source].eq(True).fillna(False)

    for source in STATIC:
        coverage[source] = coverage["adm_id"].isin(region_ids(data[source]))

    coverage["todas"] = coverage[[*SERIES, *STATIC]].all(axis=1)
    return coverage


def audit_target(frame):
    """Localiza valores inválidos mediante las reglas del encargo, sin borrarlos."""
    invalid = frame["yield"].le(0) | frame["harvest_area"].eq(0)
    return frame.loc[invalid].sort_values(["harvest_year", "adm_id"])


def main():
    # Bloque 1. Carga, claves y nulos en cada archivo.
    data = load_sources()
    dates = {
        source: pd.to_datetime(data[source]["date"], format="%Y%m%d", errors="coerce")
        for source in SERIES
    }
    inventory = table(
        ["Fuente", "Filas × columnas", "Regiones", "Años observados", "Nulos por campo",
         "Clave incompleta o inválida", "Duplicados exactos", "Claves repetidas"],
        [audit_file(source, frame, dates) for source, frame in data.items()],
    )
    date_ranges = table(
        ["Serie", "Primera fecha", "Última fecha", "Fechas no vacías sin interpretar"],
        [
            (source, date.min().date(), date.max().date(),
             (data[source]["date"].notna() & date.isna()).sum())
            for source, date in dates.items()
        ],
    )

    # Bloque 2. Cobertura por región y por par región-año.
    region_matches = table(
        ["Fuente", "También en yield", "En yield y ausentes aquí", "Aquí y ausentes en yield"],
        audit_regions(data),
    )
    coverage = audit_coverage(data, dates)
    common = coverage.loc[coverage["todas"], PAIR]
    columns = [*SERIES, *STATIC, "todas"]
    annual = coverage.groupby("year")[columns].sum()
    annual.insert(0, "yield", coverage.groupby("year").size())
    annual_table = table(["Año", *annual.columns], annual.itertuples())

    # Bloque 3. Registros que activan alguna regla de calidad del target.
    invalid = audit_target(data["yield"])
    invalid_table = table(list(invalid.columns), invalid.itertuples(index=False, name=None))
    marked_pairs = set(invalid[YIELD_KEY].itertuples(index=False, name=None))
    common_pairs = set(common.itertuples(index=False, name=None))
    invalid_in_common = len(marked_pairs & common_pairs)
    no_coverage = region_ids(data["yield"]) - region_ids(common)
    geo = data["GeoJSON"]

    report = f"""# Fase 0 · Carga y calidad de datos

## 1. Inventario de las fuentes

El recuento de duplicados indica cuántas repeticiones sobran después de la primera
aparición. La clave es región–año para yield, región–fecha para las series y región
para los archivos estáticos y el GeoJSON. Las dimensiones del GeoJSON cuentan sus
propiedades más el tipo de geometría. El mapa contiene {list_values(geo["geometría"].dropna().unique())}.

{inventory}

{date_ranges}

## 2. Coincidencias por región y año

{region_matches}

Hay **{len(coverage)} pares región–año** en yield. **{len(common)} pares de
{common["adm_id"].nunique()} regiones en {common["year"].nunique()} años** tienen un
registro en cada fuente estática y al menos una fecha del mismo año civil en cada
serie. Años con coincidencias: {list_values(common["year"].unique())}.
Regiones de yield sin ningún año que cumpla este criterio: {list_values(no_coverage)}.

El GeoJSON se compara por identificador y queda fuera del recuento de cobertura
para el modelado. Esta comprobación anual es preliminar. La cobertura real antes
del corte dependerá del calendario de cultivo, de las fechas disponibles y de
los posibles huecos dentro de la temporada.

{annual_table}

## 3. Comprobaciones del target

Filas que activan `yield <= 0` o `harvest_area == 0`: **{len(invalid)}**.
Pares con cobertura preliminar que también activan alguna regla: **{invalid_in_common}**.

{invalid_table}

## Alcance e incertidumbre

La auditoría cuenta los registros observados y conserva los archivos de origen.
No se construyen predictores ni se ajustan modelos. Los recuentos del inventario
son exactos para estos archivos, por lo que aquí no se calculan intervalos de
confianza de métricas predictivas. Las regiones de un mismo año comparten clima,
y la cobertura observada describe solo las fuentes y años de este proyecto.
"""
    report_path = ROOT / "FASE_0.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"Informe generado: {report_path.name}")
    print(f"Pares región-año con cobertura preliminar: {len(common)}")


if __name__ == "__main__":
    main()

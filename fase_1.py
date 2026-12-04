"""Construye el dataset base región–año. Ejecutar con pandas instalado."""

import pandas as pd

from fase_0 import (
    ROOT, SERIES, STATIC, YIELD_KEY, audit_coverage, audit_target,
    list_values, load_sources, table,
)


START_YEAR = 2003
END_YEAR = 2020
TRAIN_END = 2014
VALIDATION_END = 2017
SPLITS = ["train", "validation", "test"]
AREA_RATIO = 0.20


def build_base(data):
    # Bloque 1. Selecciona el periodo y registra por qué se excluye cada fila.
    target = data["yield"]
    period = target.loc[target["harvest_year"].between(START_YEAR, END_YEAR)]
    invalid = audit_target(period)
    valid = period.drop(index=invalid.index)
    dates = {
        source: pd.to_datetime(data[source]["date"], format="%Y%m%d", errors="coerce")
        for source in SERIES
    }
    coverage = audit_coverage(data, dates).rename(columns={"year": "harvest_year"})
    candidates = valid.merge(coverage, on=YIELD_KEY, how="left", validate="one_to_one")
    missing_coverage = candidates.loc[~candidates["todas"]]
    base = candidates.loc[candidates["todas"], list(target.columns)]
    base = base.sort_values(YIELD_KEY).reset_index(drop=True)
    return base, len(target) - len(period), invalid, missing_coverage


def add_audit_columns(base):
    # Bloque 2. Usa la superficie de años previos como referencia de auditoría.
    areas = base.groupby("adm_id")["harvest_area"]
    prior_median = areas.transform(lambda area: area.expanding().median().shift())
    small_area = base["harvest_area"].lt(AREA_RATIO * prior_median).astype("boolean")
    base["harvest_area_median_prev"] = prior_median
    base["harvest_area_suspicious"] = small_area.mask(prior_median.isna())

    # Bloque 3. Asigna cada año completo a una única partición cronológica.
    base["split"] = pd.cut(
        base["harvest_year"],
        bins=[START_YEAR - 1, TRAIN_END, VALIDATION_END, END_YEAR],
        labels=SPLITS,
    )
    return base


def summarize_groups(base, group):
    return base.groupby(group, observed=True).agg(
        muestras=("yield", "size"),
        regiones=("adm_id", "nunique"),
        años=("harvest_year", "nunique"),
        superficie_marcada=("harvest_area_suspicious", "sum"),
        sin_historial=("harvest_area_median_prev", lambda median: median.isna().sum()),
    )


def write_report(base, outside_period, invalid, missing_coverage):
    by_split = summarize_groups(base, "split")
    by_year = summarize_groups(base, ["harvest_year", "split"])
    by_region = base.groupby(["adm_id", "split"], observed=True).size().unstack()
    by_region = by_region.reindex(columns=SPLITS).fillna(0).astype(int)
    by_region["total"] = by_region.sum(axis=1)
    region_exclusions = []
    for region, rows in missing_coverage.groupby("adm_id"):
        missing = [source for source in (*SERIES, *STATIC) if (~rows[source]).any()]
        region_exclusions.append((
            region, len(rows), list_values(rows["harvest_year"]), ", ".join(missing),
        ))
    flagged = base.loc[base["harvest_area_suspicious"].fillna(False), [
        *YIELD_KEY, "harvest_area", "harvest_area_median_prev", "split",
    ]]

    report = f"""# Fase 1 · Limpieza y dataset base

## 1. Selección de registros

La unidad de análisis es una región (`adm_id`) en un año de cosecha
(`harvest_year`). El objetivo es `yield`, medido en t/ha.

| Paso | Filas restantes |
| --- | ---: |
| CSV de rendimiento original | {len(base) + outside_period + len(invalid) + len(missing_coverage)} |
| Periodo {START_YEAR}–{END_YEAR} | {len(base) + len(invalid) + len(missing_coverage)} |
| Rendimiento positivo y superficie distinta de cero | {len(base) + len(missing_coverage)} |
| Cobertura preliminar en todas las fuentes del modelo | {len(base)} |

Registros inválidos retirados dentro del periodo:

{table(list(invalid.columns), invalid.itertuples(index=False, name=None))}

Regiones y años retirados por cobertura:

{table(["Región", "Filas", "Años de cosecha", "Fuentes con ausencias"], region_exclusions)}

La cobertura preliminar requiere una fila por región en cada fuente estática y
al menos una observación del mismo año civil en cada serie. La comprobación de
cobertura dentro de temporada y antes de cada corte se hará al construir las
variables.

## 2. Superficie cosechada baja

`harvest_area_median_prev` es la mediana de la superficie de los registros
válidos y con cobertura de la misma región desde {START_YEAR} hasta el año
anterior. `harvest_area_suspicious` marca las superficies inferiores al
{AREA_RATIO:.0%} de esa mediana. Un valor vacío indica que no existe historial
previo en el dataset base. Los registros marcados se conservan para medir más
adelante cuánto cambia el resultado al excluirlos.

{table(list(flagged.columns), flagged.itertuples(index=False, name=None))}

El rendimiento se reserva como variable objetivo. La producción, la superficie
cosechada del año y los campos de auditoría de superficie quedan fuera de los
predictores. La decisión de marcado para un año solo usa referencias de años
anteriores. La fase de variables ajustará cualquier imputación únicamente con
el bloque de entrenamiento de cada partición temporal.

## 3. Partición cronológica

- Entrenamiento (`train`), {START_YEAR}–{TRAIN_END}.
- Validación (`validation`), {TRAIN_END + 1}–{VALIDATION_END}.
- Evaluación final (`test`), {VALIDATION_END + 1}–{END_YEAR}.

Las regiones de un mismo año pueden compartir condiciones climáticas.
Mantener el año completo en una única partición evita que esas condiciones
queden repartidas entre entrenamiento y evaluación. Ordenar las particiones en
el tiempo reproduce la tarea de pronosticar cosechas futuras.

{table(["Partición", *by_split.columns], by_split.itertuples())}

### Recuentos por año

{table(
    ["Año", "Partición", "Muestras", "Superficie marcada", "Sin historial"],
    by_year[["muestras", "superficie_marcada", "sin_historial"]].reset_index()
    .itertuples(index=False, name=None),
)}

### Recuentos por región

{table(["Región", *by_region.columns], by_region.itertuples())}

## Limitaciones

El dataset base tiene {len(base)} observaciones de {base["adm_id"].nunique()}
regiones en {base["harvest_year"].nunique()} años. El test abarca
{by_split.loc["test", "años"]} años de clima, con dependencia entre regiones de
un mismo año. La marca de superficie puede ser inestable cuando solo hay uno o
pocos registros previos en una región. Los recuentos son exactos para estos
archivos. Los intervalos de confianza se calcularán sobre las métricas de los
experimentos.
"""
    (ROOT / "FASE_1.md").write_text(report, encoding="utf-8")


def main():
    base, outside_period, invalid, missing_coverage = build_base(load_sources())
    print(f"Bloque 1: {base.shape}, claves duplicadas: {base.duplicated(YIELD_KEY).sum()}")
    base = add_audit_columns(base)
    flags = base["harvest_area_suspicious"]
    print(f"Bloque 2: {flags.sum()} marcadas, {flags.isna().sum()} sin historial previo")
    print("Bloque 3:")
    print(summarize_groups(base, "split").to_string())
    base.to_csv(ROOT / "dataset_base.csv", index=False, lineterminator="\n")
    write_report(base, outside_period, invalid, missing_coverage)


if __name__ == "__main__":
    main()

import numpy as np
import pandas as pd


def ordered_periods(wide, selected=None):
    available = wide[["periodo", "periodo_orden"]].drop_duplicates().sort_values("periodo_orden")
    if selected:
        available = available[available["periodo"].isin(selected)]
    return available["periodo"].tolist()


def apply_scope(df, condition=None, jurisdictions=None, facility=None):
    result = df.copy()
    if condition is not None and "condicion" in result:
        result = result[result["condicion"].eq(condition)]
    if jurisdictions and "jurisdiccion" in result:
        result = result[result["jurisdiccion"].isin(jurisdictions)]
    if facility and "renipress" in result:
        result = result[result["renipress"].eq(facility)]
    return result


def cohort_codes(wide, periods, condition=None, jurisdictions=None, facility=None):
    scoped = apply_scope(wide, condition, jurisdictions, facility)
    periods = ordered_periods(scoped, periods)
    if not periods:
        return set()
    present = scoped[scoped["periodo"].isin(periods)].groupby("renipress")["periodo"].nunique()
    return set(present[present.eq(len(periods))].index)


def score_trend(wide, periods, condition=None, jurisdictions=None, facility=None, cohort=False):
    scoped = apply_scope(wide, condition, jurisdictions, facility)
    periods = ordered_periods(scoped, periods)
    scoped = scoped[scoped["periodo"].isin(periods)]
    if cohort:
        scoped = scoped[scoped["renipress"].isin(cohort_codes(scoped, periods))]
    result = scoped.groupby(["periodo", "periodo_orden"], as_index=False).agg(
        puntaje_promedio=("puntaje", "mean"), eess=("renipress", "nunique")
    ).sort_values("periodo_orden")
    result["puntaje_promedio"] = result["puntaje_promedio"].round(2)
    return result


def maturity_distribution(wide, periods, condition=None, jurisdictions=None, facility=None, cohort=False):
    scoped = apply_scope(wide, condition, jurisdictions, facility)
    periods = ordered_periods(scoped, periods)
    scoped = scoped[scoped["periodo"].isin(periods)]
    if cohort:
        scoped = scoped[scoped["renipress"].isin(cohort_codes(scoped, periods))]
    result = scoped.groupby(["periodo", "periodo_orden", "nivel", "nivel_nombre"], as_index=False).agg(eess=("renipress", "nunique"))
    result["total"] = result.groupby("periodo")["eess"].transform("sum")
    result["porcentaje"] = (100 * result["eess"] / result["total"]).round(2)
    return result.sort_values(["periodo_orden", "nivel"])


def indicator_change(long, periods, condition=None, jurisdictions=None, facility=None, cohort=False):
    scoped = apply_scope(long, condition, jurisdictions, facility)
    periods = ordered_periods(scoped, periods)
    if len(periods) < 2:
        return pd.DataFrame()
    initial, final = periods[0], periods[-1]
    pair = scoped[scoped["periodo"].isin([initial, final])].copy()
    if cohort:
        counts = pair.groupby("renipress")["periodo"].nunique()
        pair = pair[pair["renipress"].isin(counts[counts.eq(2)].index)]
    result = pair.groupby(["periodo", "n_intervencion", "intervencion"], as_index=False).agg(
        cumplimiento=("cumple_pct", "mean"), valor_observado=("valor_pct", "mean"), eess=("renipress", "nunique")
    )
    pivot = result.pivot(index=["n_intervencion", "intervencion"], columns="periodo", values=["cumplimiento", "valor_observado", "eess"]).reset_index()
    pivot.columns = ["_".join(str(x) for x in col if str(x)) if isinstance(col, tuple) else col for col in pivot.columns]
    pivot = pivot.rename(columns={
        f"cumplimiento_{initial}": "cumplimiento_inicial", f"cumplimiento_{final}": "cumplimiento_final",
        f"valor_observado_{initial}": "valor_inicial", f"valor_observado_{final}": "valor_final",
        f"eess_{initial}": "eess_inicial", f"eess_{final}": "eess_final",
    })
    pivot["cambio_pp"] = pivot["cumplimiento_final"] - pivot["cumplimiento_inicial"]
    pivot["cambio_valor_pp"] = pivot["valor_final"] - pivot["valor_inicial"]
    pivot["periodo_inicial"], pivot["periodo_final"] = initial, final
    for col in ["cumplimiento_inicial", "cumplimiento_final", "valor_inicial", "valor_final", "cambio_pp", "cambio_valor_pp"]:
        pivot[col] = pivot[col].round(2)
    return pivot.sort_values("n_intervencion")


def level_transitions(wide, periods, condition=None, jurisdictions=None, facility=None):
    scoped = apply_scope(wide, condition, jurisdictions, facility)
    periods = ordered_periods(scoped, periods)
    if len(periods) < 2:
        return pd.DataFrame(), pd.DataFrame()
    initial, final = periods[0], periods[-1]
    pair = scoped[scoped["periodo"].isin([initial, final])]
    cohort = cohort_codes(pair, [initial, final])
    pair = pair[pair["renipress"].isin(cohort)]
    first = pair[pair["periodo"].eq(initial)][["renipress", "eess", "jurisdiccion", "nivel", "puntaje"]].rename(columns={"nivel": "nivel_inicial", "puntaje": "puntaje_inicial"})
    last = pair[pair["periodo"].eq(final)][["renipress", "nivel", "puntaje"]].rename(columns={"nivel": "nivel_final", "puntaje": "puntaje_final"})
    detail = first.merge(last, on="renipress", validate="one_to_one")
    detail["cambio_nivel"] = detail["nivel_final"] - detail["nivel_inicial"]
    detail["cambio_puntaje"] = detail["puntaje_final"] - detail["puntaje_inicial"]
    detail["resultado"] = np.select([detail["cambio_nivel"].gt(0), detail["cambio_nivel"].lt(0)], ["Subió", "Bajó"], default="Se mantuvo")
    detail["periodo_inicial"], detail["periodo_final"] = initial, final
    summary = detail.groupby("resultado", as_index=False).agg(eess=("renipress", "nunique"))
    summary["porcentaje"] = (100 * summary["eess"] / summary["eess"].sum()).round(2)
    return detail, summary


def reporting_coverage(wide, master, period, condition=None, jurisdictions=None, facility=None):
    universe = apply_scope(master, jurisdictions=jurisdictions, facility=facility)
    reported = apply_scope(wide[wide["periodo"].eq(period)], condition, jurisdictions, facility)
    reported_codes = set(reported["renipress"].dropna())
    universe_codes = set(universe["renipress"].dropna())
    missing = universe[~universe["renipress"].isin(reported_codes)].copy()
    n_universe, n_reported = len(universe_codes), len(reported_codes & universe_codes)
    coverage = 100 * n_reported / n_universe if n_universe else np.nan
    return {"universo": n_universe, "reportaron": n_reported, "no_reportaron": n_universe - n_reported, "cobertura": coverage}, missing

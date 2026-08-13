import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

from .config import APPROVED_DIR, INTERVENTIONS, LEVEL_NAMES, MAX_POINTS, PROCESSED_DIR


def key(value):
    text = "" if pd.isna(value) else str(value)
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return re.sub(r"[^A-Z0-9]+", "_", text.upper()).strip("_").lower()


def renipress(value):
    if pd.isna(value):
        return pd.NA
    text = re.sub(r"\.0$", "", str(value).strip())
    return text.zfill(8) if text.isdigit() else text


def file_metadata(name):
    match = re.search(r"(HTA|DM2|ERC).*?(20\d{2})[_\- ]*S?([12])", name.upper())
    if not match:
        raise ValueError(f"Nombre no reconocido: {name}. Use HTA_2026_S1.xlsx")
    condition, year, semester = match.group(1), int(match.group(2)), int(match.group(3))
    return condition, year, semester, f"{year}-S{semester}", year * 10 + semester


ALIASES = {
    "codigo_renipress": "renipress", "codigo_renipres": "renipress", "renipress": "renipress",
    "eess": "eess_fuente", "establecimiento": "eess_fuente", "nombre_establecimiento": "eess_fuente",
    "nivel_eess": "categoria_fuente", "nivel_establecimiento": "categoria_fuente",
    "region": "region_fuente", "red": "red_fuente", "puntaje": "puntaje", "nivel": "nivel",
}


def read_master(path):
    raw = pd.read_excel(path, sheet_name="HEARTS_RENIPRESS")
    raw.columns = [key(c) for c in raw.columns]
    raw = raw.rename(columns={
        "codigo_renipress": "renipress", "nombre": "eess", "departamento": "departamento",
        "disa": "jurisdiccion", "red": "red", "microred": "microred", "categoria": "categoria",
        "latitud": "latitud", "longitud": "longitud", "provincia": "provincia", "distrito": "distrito",
    })
    raw["renipress"] = raw["renipress"].map(renipress)
    if raw["renipress"].isna().any() or raw["renipress"].duplicated().any():
        raise ValueError("El maestro contiene RENIPRESS vacíos o duplicados")
    return raw.drop(columns=["n"], errors="ignore")


def _numeric(series):
    number = pd.to_numeric(series, errors="coerce")
    normalized = series.astype(str).map(key)
    mapped = normalized.map({"implementado": 1, "no_implementado": 0, "si": 1, "no": 0, "cumple": 1, "no_cumple": 0})
    return number.fillna(mapped)


def process_file(path, master):
    condition, year, semester, period, order = file_metadata(path.name)
    df = pd.read_excel(path)
    df.columns = [key(c) for c in df.columns]
    df = df.rename(columns={c: ALIASES.get(c, c) for c in df.columns})
    df = df.dropna(how="all").drop_duplicates().reset_index(drop=True)
    required = ["renipress", "puntaje", "nivel"]
    missing = [c for c in required if c not in df]
    if missing:
        raise ValueError(f"{path.name}: faltan columnas {missing}")
    df["renipress"] = df["renipress"].map(renipress)
    issues = []
    invalid = ~df["renipress"].astype("string").str.fullmatch(r"\d{8}", na=False)
    duplicated = df["renipress"].duplicated(keep=False)
    unknown = ~df["renipress"].isin(master["renipress"])
    for label, mask in [("formato RENIPRESS inválido", invalid), ("RENIPRESS duplicado", duplicated), ("RENIPRESS no está en maestro", unknown)]:
        for code in df.loc[mask, "renipress"].drop_duplicates():
            issues.append({"archivo": path.name, "condicion": condition, "periodo": period, "tipo": label, "renipress": code})
    # Solo entran al tablero registros válidos y presentes en el padrón maestro.
    valid = df.loc[~invalid & ~duplicated & ~unknown].copy()
    authoritative = ["renipress", "eess", "departamento", "provincia", "distrito", "jurisdiccion", "red", "microred", "categoria", "latitud", "longitud"]
    valid = valid.merge(master[authoritative], on="renipress", how="left", validate="many_to_one")
    valid["condicion"], valid["anio"], valid["semestre"] = condition, year, semester
    valid["periodo"], valid["periodo_orden"] = period, order
    valid["archivo_origen"] = path.name
    valid["puntaje"] = pd.to_numeric(valid["puntaje"], errors="coerce")
    valid["nivel"] = pd.to_numeric(valid["nivel"], errors="coerce").astype("Int64")
    valid["puntaje_maximo"] = MAX_POINTS[condition]
    valid["puntaje_pct"] = 100 * valid["puntaje"] / valid["puntaje_maximo"]
    valid["nivel_nombre"] = valid["nivel"].map(LEVEL_NAMES)
    long = []
    for i, label in enumerate(INTERVENTIONS[condition], 1):
        if f"int{i}" not in valid or f"c{i}" not in valid:
            continue
        part = valid[["condicion", "periodo", "periodo_orden", "renipress", "eess", "jurisdiccion", "red"]].copy()
        part["n_intervencion"], part["intervencion"] = i, label
        part["valor_pct"] = _numeric(valid[f"int{i}"]).mask(lambda x: x.between(0, 1), lambda x: x * 100)
        part["cumple_pct"] = _numeric(valid[f"c{i}"]) * 100
        long.append(part)
    audit = {"archivo": path.name, "condicion": condition, "periodo": period, "filas_fuente": len(df), "filas_publicables": len(valid), "incidencias": len(issues)}
    return valid, pd.concat(long, ignore_index=True), issues, audit


def build(approved_dir=APPROVED_DIR, output_dir=PROCESSED_DIR):
    approved_dir, output_dir = Path(approved_dir), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    masters = sorted(approved_dir.glob("maestro_RENIPRESS*.xlsx"))
    if len(masters) != 1:
        raise ValueError(f"Se requiere exactamente un maestro; se encontraron {len(masters)}")
    master = read_master(masters[0])
    files = sorted(p for p in approved_dir.glob("*.xlsx") if re.match(r"(HTA|DM2|ERC)_20\d{2}_S[12]", p.name.upper()))
    if not files:
        raise ValueError("No se encontraron bases clínicas")
    wides, longs, issues, audits = [], [], [], []
    for path in files:
        wide, long, file_issues, audit = process_file(path, master)
        wides.append(wide); longs.append(long); issues.extend(file_issues); audits.append(audit)
    wide = pd.concat(wides, ignore_index=True, sort=False)
    long = pd.concat(longs, ignore_index=True, sort=False)
    quality = pd.DataFrame(issues, columns=["archivo", "condicion", "periodo", "tipo", "renipress"])
    audit = pd.DataFrame(audits)
    wide.to_csv(output_dir / "hearts_wide.csv", index=False)
    long.to_csv(output_dir / "hearts_long.csv", index=False)
    master.to_csv(output_dir / "maestro_renipress.csv", index=False)
    quality.to_csv(output_dir / "reporte_calidad.csv", index=False)
    audit.to_csv(output_dir / "auditoria_archivos.csv", index=False)
    return wide, long, quality, audit

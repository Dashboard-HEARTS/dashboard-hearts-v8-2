from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.pipeline import build

if __name__ == "__main__":
    wide, long, quality, audit = build()
    print(f"Procesados {len(wide):,} registros y {len(long):,} observaciones de indicadores")
    print(audit.to_string(index=False))
    if not quality.empty:
        print(f"Advertencia: {len(quality):,} incidencias excluidas. Revise data/processed/reporte_calidad.csv")


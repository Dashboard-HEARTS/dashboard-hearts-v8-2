from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPROVED_DIR = ROOT / "data" / "approved"
PROCESSED_DIR = ROOT / "data" / "processed"

MAX_POINTS = {"HTA": 21, "DM2": 20, "ERC": 17}
LEVEL_NAMES = {
    1: "Compromiso", 2: "En desarrollo", 3: "Parcial",
    4: "Avanzado", 5: "Madurez total",
}
LEVEL_COLORS = {1: "#DCE8F5", 2: "#AFCBE5", 3: "#72A8D2", 4: "#2879AE", 5: "#004A75"}

INTERVENTIONS = {
    "HTA": ["Entrenamiento en medición de PA", "Protocolo estandarizado de medición de PA", "Dispositivos automáticos validados", "Estimación del riesgo cardiovascular", "Terapia combinada, estatinas y aspirina", "Protocolo estandarizado de tratamiento", "Combinación a dosis fija", "Inicio inmediato del tratamiento", "Ajuste e intensificación", "Seguimiento de PA elevada", "Consultas trimestrales HTA", "Consultas trimestrales alto RCV", "Medición de PA por personal no médico", "Seguimiento por personal no médico", "Titulación por personal no médico", "Reposición trimestral de medicamentos", "Autoevaluación HEARTS"],
    "DM2": ["Capacitación en tamizaje y diagnóstico", "Entrega de resultados", "Glucosa plasmática intramural", "Manejo del RCV", "Despistaje anual de ERC", "Riesgo de pie diabético", "Fondo de ojo", "Protocolo estandarizado de tratamiento", "Optimización temprana", "Intensificación", "Confirmación de tamizaje alterado", "Consultas trimestrales", "Medición de HbA1c", "FINDRISK semestral", "Abastecimiento trimestral", "Autoevaluación HEARTS"],
    "ERC": ["Capacitación en despistaje", "TFG y albuminuria", "Albuminuria", "TFG", "Protocolo de despistaje", "Estimación del estadio", "Protocolo de tratamiento", "Manejo del RCV", "Seguimiento de despistaje positivo", "Seguimiento al iniciar tratamiento", "Seguimiento con albuminuria", "Abastecimiento trimestral", "Autoevaluación HEARTS"],
}


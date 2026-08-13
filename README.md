# Dashboard HEARTS v8

Versión modular y desplegable del tablero del índice de madurez de HTA, DM2 y ERC. Usa **RENIPRESS como identificador único** y el padrón maestro como fuente oficial para nombre, categoría, jurisdicción, red y georreferenciación.

## Qué cambia

- El padrón maestro se carga por separado y nunca se modifica durante el procesamiento.
- Las bases clínicas aportan únicamente periodo, intervenciones, cumplimiento, puntaje y nivel de madurez.
- Los periodos se detectan automáticamente con la convención `HTA_2026_S1.xlsx`.
- Los códigos inválidos, duplicados o inexistentes en el maestro no se corrigen silenciosamente: se excluyen del tablero y se registran en `reporte_calidad.csv`.
- Navegación: Resumen, Mapa, Jurisdicciones, Comparación temporal, Indicadores y Calidad/metodología.
- La consulta por establecimiento permanece como filtro, sin una pestaña redundante.
- Las tablas pueden exportarse a Excel.

## Mejoras de la versión 8.1

- Selector de EESS corregido para evitar superposición de nombres largos.
- Número de jurisdicciones reportantes respecto de las 29 jurisdicciones nacionales.
- Dos lecturas por indicador: cumplimiento de la meta y valor promedio observado.
- Cambio del cumplimiento en puntos porcentuales, transversal y cohorte comparable.
- Puntaje y niveles de madurez en modo transversal y longitudinal.
- Transiciones de nivel y tamaño visible de la cohorte.
- Detalle por establecimiento al seleccionar una jurisdicción.
- Tabla de centros reportantes por jurisdicción y semestre.
- Ficha resumida del EESS, trazabilidad y descargas de gestión.

## Actualizar un periodo

1. Coloque en `data/approved/` un solo archivo `maestro_RENIPRESS_HEARTS_*.xlsx`.
2. Coloque las bases aprobadas usando `HTA_AAAA_S1.xlsx`, `DM2_AAAA_S1.xlsx` o `ERC_AAAA_S1.xlsx`.
3. Ejecute:

```bash
python scripts/build_data.py
```

4. Revise `data/processed/auditoria_archivos.csv` y `data/processed/reporte_calidad.csv` antes de publicar.

## Ejecución local

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/build_data.py
python app.py
```

Abra `http://localhost:8050`. El endpoint `GET /health` permite supervisar el servicio.

## Google Colab

Use `Dashboard_HEARTS_v8_1_Colab.ipynb` y las versiones de `requirements-colab.txt`. El notebook es una herramienta de demostración y reconstrucción; REUNIS debe utilizar la aplicación modular.

## Definiciones analíticas

- **Transversal:** todos los EESS que reportaron en cada corte.
- **Cohorte comparable:** RENIPRESS presentes en todos los periodos seleccionados.
- **Cambio en puntos porcentuales:** porcentaje final menos porcentaje inicial.
- **Jurisdicciones reportantes:** número de DIRIS, DIRESA y GERESA con al menos un RENIPRESS reportante, respecto de las 29 jurisdicciones nacionales.

No se calcula cobertura porcentual de EESS porque no se dispone de un denominador histórico del total de centros HEARTS activo en cada semestre.

## Identidad visual

- HTA utiliza una paleta azul.
- DM2 utiliza una paleta rosada.
- ERC utiliza una paleta verde.
- La cabecera incorpora el logo institucional de DENOT y el título oficial del tablero.

## Render

`render.yaml` ya contiene los comandos de construcción y arranque. En producción, los Excel aprobados deben actualizarse antes de ejecutar el build.

También se incluye un `Dockerfile` para un ambiente reproducible:

```bash
docker build -t dashboard-hearts:8.1 .
docker run --rm -p 8050:8050 dashboard-hearts:8.1
```

## Reglas metodológicas preservadas

- Puntaje máximo: HTA 21, DM2 20 y ERC 17.
- Autoevaluación: 3 puntos conforme a la metodología enviada.
- La combinación a dosis fija de HTA se conserva.
- Los niveles de madurez almacenados en las bases aprobadas se muestran sin reinterpretarlos.

## Estructura

```text
app.py                    interfaz Dash
src/config.py             parámetros e intervenciones
src/pipeline.py           validación, cruce y transformación
src/analytics.py          cohortes, cobertura, cambios y transiciones
scripts/build_data.py     actualización reproducible
data/approved/            Excel aprobados
data/processed/           salidas generadas
assets/styles.css         diseño adaptable
```

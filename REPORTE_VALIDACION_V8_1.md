# Reporte de validación — Dashboard HEARTS v8.1

Fecha: 12 de agosto de 2026.

## Datos procesados

- 9 bases clínicas.
- 7,884 registros publicables.
- 120,884 observaciones de indicadores.
- 1,123 establecimientos en el maestro HEARTS.
- 0 incidencias RENIPRESS en los archivos publicados.

## Pruebas realizadas

- Formato RENIPRESS de ocho dígitos y ausencia de duplicados por condición-periodo.
- Cruce muchos-a-uno contra el maestro oficial.
- Conservación de todas las filas de las nueve bases.
- Cálculo de cohorte presente en todos los periodos seleccionados.
- Distribución de niveles con suma aproximada de 100% por redondeo.
- Cambio transversal y longitudinal por indicador.
- Transiciones de nivel entre primer y último periodo.
- Cobertura y lista de EESS sin reporte.
- Generación de las seis pestañas, incluida la vista de Ayacucho por EESS.
- Respuesta HTTP del tablero y del endpoint `/health`.

## Resultado de referencia

- HTA, cohorte presente en 2025-S1, 2025-S2 y 2026-S1: 634 EESS.
- HTA, cohorte comparable entre 2025-S1 y 2026-S1: 725 EESS.
- HTA 2026-S1: 897 de 1,123 EESS reportaron; cobertura 79.9%.

## Decisiones metodológicas aplicadas

- Cobertura calculada sobre el maestro HEARTS completo del ámbito filtrado.
- Comparación temporal por defecto entre el primer y el último periodo seleccionados.
- Cohorte longitudinal definida por presencia del mismo RENIPRESS en todos los periodos seleccionados para tendencias; para cambio inicial-final, presencia en ambos extremos.
- Matriz de priorización dividida por medianas descriptivas, sin semáforos ni umbrales oficiales.

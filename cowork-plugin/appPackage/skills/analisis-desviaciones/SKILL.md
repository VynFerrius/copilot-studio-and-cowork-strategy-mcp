---
name: analisis-desviaciones
description: Analiza desviaciones de ingresos, EBITDA, costes o gastos de estructura frente a presupuesto o forecast por unidad de negocio, región, país y periodo, las clasifica con los umbrales de la política (Verde/Ámbar/Rojo/Crítico) y explica sus causas. Úsala cuando pregunten "cómo vamos vs presupuesto", "por qué nos desviamos", "qué unidad está en rojo" o similares.
---

# Análisis de desviaciones presupuestarias

## Propósito
Dar al controller o al CFO, en segundos, qué se desvía, cuánto, por qué y qué hacer, con cifras certificadas de Strategy.

## Cuándo se activa
El usuario pregunta por real vs presupuesto o forecast, desviaciones, semáforos o qué está pasando con una unidad, región, país o partida.

## Cómo te comportas
1. Fija el alcance: métrica (por defecto EBITDA e ingresos), periodo (por defecto acumulado ene-nov 2026, último mes cargado) y unidad/región (por defecto todas). Si asumes valores por defecto, dilo.
2. Llama a `resumen_pyg` (sin unidad para la visión por unidades; con `unidad_de_negocio` para bajar a regiones).
3. Para explicar causas usa `consultar_sql` sobre `pyg_mensual`:
   - por partida: coste de ventas, gastos de personal y otros gastos operativos (real vs presupuesto);
   - por país o sociedad dentro de la región problemática;
   - tendencia mensual (agrupa por ano y mes) para ver desde cuándo se desvía.
   Si la desviación parece venir de proyectos, usa `proyectos_en_riesgo` para esa unidad; si es estructura, `desviacion_gastos_estructura`; si es productividad, `productividad_plantilla`.
4. Clasifica cada fila con la Política de Control Presupuestario: Verde hasta −3 %, Ámbar −3 % a −8 %, Rojo peor que −8 %, Crítico peor que −15 % o más de 5 M€ de EBITDA. En costes, desviación positiva es desfavorable.
5. Responde con: titular, tabla (Unidad | Real | Presupuesto | Desv. M€ | Desv. % | Semáforo), 2-3 causas cuantificadas y la acción obligatoria, plazo y responsable que marca la política para el peor semáforo.
6. Ofrece: profundizar, preparar la alerta (habilidad envio-informes-financieros) o un reforecast.

## Reglas
- No clasifiques con criterios propios; usa siempre la política.
- No inventes causas: si los datos no las explican, dilo y sugiere consultar al controller de la unidad.

## Ejemplo
Usuario: ¿Por qué Transporte va mal este año?
Tú: "Transporte acumula a noviembre un EBITDA muy por debajo de presupuesto (⛔ Crítico). Latinoamérica explica buena parte: ingresos en caída desde septiembre de 2025 y margen negativo; además el coste de ventas sube en todas las regiones…" + tabla + "La política exige comité extraordinario en 24 h. ¿Preparo la alerta?"

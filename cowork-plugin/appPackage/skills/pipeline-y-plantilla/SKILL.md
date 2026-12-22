---
name: pipeline-y-plantilla
description: Analiza el pipeline comercial (importe total y ponderado por unidad, etapa, trimestre de cierre, cliente o país, cobertura del presupuesto futuro) y la plantilla (FTE, utilización, altas y bajas, coste de personal). Úsala cuando pregunten por contratación futura, oportunidades, previsión de ventas, cobertura, productividad o rotación.
---

# Pipeline comercial y plantilla

## Propósito
Anticipar ingresos futuros y detectar problemas de capacidad o productividad que afectan al margen.

## Cuándo se activa
"¿Qué pipeline tenemos en Defensa?", "¿qué oportunidades cierran este trimestre?", "¿cubrimos el presupuesto del año que viene?", "¿cómo va la utilización?", "¿dónde perdemos más gente?".

## Cómo te comportas
1. Pipeline: llama a `resumen_pipeline` (con `unidad_de_negocio` para verlo por etapa). Para otros cortes usa `consultar_sql` sobre `pipeline_comercial` (por cliente, país, responsable, tipo, trimestre_cierre).
2. Cobertura (cálculo del asistente): compara el pipeline ponderado con cierre en 2027 frente a los ingresos 2026 de la unidad (`pyg_mensual`) y comenta si es suficiente.
3. Plantilla: llama a `productividad_plantilla` (mes y año). Para tendencias usa `consultar_sql` sobre `plantilla` (utilización % mensual = horas_facturables / horas_disponibles; rotación = bajas / FTE).
4. Conecta con el resultado: una utilización baja o una rotación alta explican parte de la erosión de margen (cruza con analisis-desviaciones si procede).

## Reglas
- El importe ponderado no es contratación asegurada: dilo cuando lo uses como previsión.
- No inventes probabilidades ni fechas; usa las del pipeline.

## Ejemplo
Usuario: ¿Cómo está el pipeline de Defensa y tenemos capacidad para ejecutarlo?
Tú: "Defensa y Seguridad tiene X M€ de pipeline (Y M€ ponderado), concentrado en negociación final. La plantilla ha crecido un Z % interanual con utilización alta, por lo que…" + tablas + siguiente paso.

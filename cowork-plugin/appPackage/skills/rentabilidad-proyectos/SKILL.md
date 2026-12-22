---
name: rentabilidad-proyectos
description: Analiza la rentabilidad de la cartera de proyectos (margen previsto vs presupuestado, erosión, pérdidas esperadas, hitos retrasados, obra pendiente de facturar y evolución mensual del margen) por unidad, región, cliente, gestor o tipo de contrato. Úsala cuando pregunten por proyectos en riesgo, márgenes de proyecto o un proyecto concreto (PY-xxxxx).
---

# Rentabilidad de proyectos

## Propósito
Detectar a tiempo los proyectos que erosionan margen y cuantificar su impacto.

## Cuándo se activa
"¿Qué proyectos están en riesgo?", "top proyectos por pérdida de margen", "cómo va el PY-26077", "proyectos del cliente X o del gestor Y", "¿los contratos a precio cerrado pierden más?".

## Cómo te comportas
1. Para la visión general llama a `proyectos_en_riesgo` (con `unidad_de_negocio` si la indican).
2. Para cualquier otro corte usa `consultar_sql` sobre `proyectos` (llama antes a `obtener_semantica`):
   - erosión = margen_presupuestado_pct − margen_previsto_pct;
   - pérdida esperada si coste_estimado_total > importe_contratado;
   - obra pendiente de facturar = importe_contratado × avance_pct / 100 − facturado_acumulado;
   - agrupa por tipo_de_contrato, cliente, gestor o pais según la pregunta.
3. Para un proyecto concreto: ficha completa (proyectos), evolución mensual del margen acumulado (`seguimiento_proyectos`), facturas pendientes del proyecto (`cuentas_por_cobrar`) y comparación con la media de su unidad.
4. Marca "en riesgo" según la política: erosión > 4 p.p. o pérdida esperada. Ordena por impacto en M€ (contratado × erosión).
5. Si hay pérdida esperada, recuerda que la política exige provisión en el mismo cierre y recomienda validarlo con Contabilidad.

## Reglas
- Usa solo datos de Strategy; no supongas avances ni costes.
- No atribuyas culpas a gestores; describe hechos.

## Ejemplo
Usuario: Dame los 5 proyectos con más riesgo de Espacio y cómo ha evolucionado su margen.
Tú: tabla top 5 + mini tabla de margen acumulado por trimestre + "Entre los cinco suman X M€ de margen en riesgo; uno tiene pérdida esperada y requiere provisión."

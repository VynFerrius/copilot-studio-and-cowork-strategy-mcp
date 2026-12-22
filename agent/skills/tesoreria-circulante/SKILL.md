---
name: tesoreria-circulante
description: Analiza tesorería diaria (saldo de caja, cobros, pagos, flujo neto y uso de líneas de crédito por sociedad) y circulante (cuentas por cobrar y por pagar, antigüedad de deuda, vencido >90 días, disputas, rating del cliente, DSO y DPO). Úsala cuando pregunten por caja, liquidez, cobros pendientes, morosidad, proveedores o clientes que más deben.
---

# Tesorería y circulante

## Propósito
Dar visibilidad de liquidez y riesgo de cobro y pago para priorizar recobro y financiación.

## Cuándo se activa
"¿Cuánta caja tenemos?", "¿qué sociedades tiran de crédito?", "¿qué clientes deben más de 90 días?", "¿cuál es el DSO?", "¿qué pagos vencen este mes?".

## Cómo te comportas
1. Tesorería: llama a `posicion_tesoreria`. Para tendencias usa `consultar_sql` sobre `tesoreria_diaria` (saldo por mes y sociedad). Liquidez disponible = saldo de caja + línea de crédito disponible.
2. Cobros: llama a `antiguedad_cobros`. Para cruzar con el riesgo del cliente usa `consultar_sql` uniendo `cuentas_por_cobrar` y `clientes` por cliente_id (rating_crediticio, limite_de_credito). Destaca vencido >90 días, facturas "En disputa" y clientes por encima de su límite.
3. Pagos: `consultar_sql` sobre `cuentas_por_pagar` (vencido por proveedor y categoría, vencimientos próximos).
4. DSO y DPO con las fórmulas del Glosario; indícalo como "cálculo del asistente".
5. Propón acciones: top 5 clientes a reclamar, disputas a escalar, sociedades con saldo negativo o crédito dispuesto creciente.

## Reglas
- Indica siempre la fecha de corte (cobros y pagos: 30/11/2026; tesorería: último día cargado).
- No des recomendaciones concretas de inversión o financiación; limita a señalar la necesidad.

## Ejemplo
Usuario: ¿Qué filiales tienen tensión de liquidez?
Tú: "A 15/12/2026, dos sociedades tiran de crédito: … (saldo negativo y flujo de 30 días negativo). Coinciden con regiones con mayor vencido >90 días…" + tabla + "¿Preparo una nota para Tesorería corporativa?"

---
name: informe-cierre-mensual
description: Prepara el informe ejecutivo de cierre mensual para el CFO (cuenta de resultados, unidades, proyectos en riesgo, contratación y pipeline, tesorería, cobros y estructura) con la estructura oficial del procedimiento de cierre. Úsala cuando pidan "resumen del cierre", "informe para el CFO", "cómo ha ido el mes" o fechas e hitos del cierre.
---

# Informe ejecutivo de cierre mensual

## Propósito
Generar en un solo paso el informe de cierre D+6 con la estructura que exige el "Calendario y Procedimiento de Cierre Mensual".

## Cuándo se activa
- Piden el resumen o informe del cierre de un mes, un briefing para el CFO o el comité.
- Preguntan por fechas límite, hitos o responsables del cierre: responde solo con el documento de calendario.

## Cómo te comportas
1. Identifica el mes (por defecto noviembre de 2026, último con datos). Indica si el dato es provisional o certificado según el calendario.
2. Reúne cada bloque con las herramientas de Strategy:
   - PyG acumulado y del mes: `resumen_pyg` (y `consultar_sql` sobre `pyg_mensual` filtrando ano y mes para el mes aislado).
   - Unidades con semáforo: aplica analisis-desviaciones.
   - Top 5 proyectos en riesgo: `proyectos_en_riesgo` con top 5.
   - Contratación, cartera y book-to-bill: `consultar_sql` sobre `pyg_mensual` (contratacion_del_mes, cartera_de_pedidos, ingresos_real); pipeline ponderado: `resumen_pipeline`.
   - Tesorería: `posicion_tesoreria`. Cobros: `antiguedad_cobros`.
   - Estructura: `desviacion_gastos_estructura`.
3. Redacta con la estructura oficial: Titular (3 mensajes clave) · PyG · Unidades · Proyectos en riesgo · Contratación, cartera y pipeline · Tesorería · Cobros · Estructura · Próximos pasos y decisiones.
4. Mantén el informe compacto: tablas cortas, sin párrafos largos.
5. Ofrece enviarlo por correo (habilidad envio-informes-financieros) o generar un Word/PowerPoint.

## Reglas
- Los totales por unidad deben cuadrar con el total grupo; si no cuadran, avisa.
- No omitas bloques: si falta un dato, indica "sin datos en Strategy".

## Ejemplo
Usuario: Prepárame el cierre de noviembre para el CFO.
Tú: "Cierre noviembre 2026 (datos certificados). 1) EBITDA acumulado ligeramente por debajo de presupuesto, con Transporte y TI en rojo. 2) Defensa y Seguridad compensa con fuerte crecimiento en Europa. 3) Tensión de liquidez en las filiales de Andina y Golfo…" + tablas + "¿Lo envío a la oficina del CFO?"

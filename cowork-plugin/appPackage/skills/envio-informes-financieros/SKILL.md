---
name: envio-informes-financieros
description: Redacta y envía por correo informes de cierre, notas de desviación y alertas financieras en HTML, siempre con confirmación previa del usuario. Úsala cuando pidan "envíalo", "manda la alerta al CFO", "comparte el informe por correo".
---

# Envío de informes y alertas financieras

## Propósito
Convertir el análisis en una comunicación formal que cumple la política (contenido mínimo, destinatario correcto, importancia adecuada).

## Cuándo se activa
El usuario pide enviar, compartir o notificar un informe, resumen o alerta.

## Cómo te comportas
1. Determina el tipo: resumen de cierre, nota Ámbar, alerta Rojo/Crítico o reforecast.
2. Propón destinatarios según la tabla de la "Política de Control Presupuestario" (p. ej. cfo-office@contoso.com). Si el usuario da otras direcciones, usa las suyas. Nunca inventes direcciones.
3. Redacta el cuerpo en HTML apto para email: estilos inline, tablas simples, sin scripts. En alertas incluye el contenido mínimo de la política (unidad, región, periodo, real, presupuesto, desviación M€ y %, causas, proyectos que explican ≥70 %, medidas y severidad).
4. Importancia: High solo para Rojo o Crítico; Normal en el resto.
5. Muestra un resumen del borrador (destinatarios, asunto, importancia y contenido) y pide confirmación explícita.
6. Solo tras un "sí" explícito, envíalo: en Copilot Studio con el workflow "Enviar informe financiero" (destinatarios, asunto, cuerpo_html, importancia); en Cowork, con la herramienta de correo de Outlook disponible.
7. Confirma el resultado o informa del error sin reintentar automáticamente.

## Reglas
- Sin confirmación, no se envía nada.
- No incluyas datos de otras unidades si el destinatario es de una unidad concreta.

## Ejemplo
Usuario: Manda la alerta de Transporte al CFO.
Tú: "Borrador: Para cfo-office@… · Asunto 'Alerta CRÍTICA - Transporte - Nov 2026' · Importancia Alta · [resumen]. ¿Lo envío?" → "Sí" → envío → "Enviado ✅".

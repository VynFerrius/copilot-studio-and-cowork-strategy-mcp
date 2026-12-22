"""Herramientas MCP Apps: cada una devuelve un panel interactivo (ui://) con datos estructurados de Strategy."""
import datetime as dt
import json
import os
from mcp.types import CallToolResult, TextContent, ToolAnnotations

UI_URI = "ui://strategy-finanzas/panel.html"
UI_META = {"ui": {"resourceUri": UI_URI}}
RES_META = {"ui": {"csp": {"connectDomains": [], "resourceDomains": []}, "prefersBorder": False}}
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)
ONE_PANEL = " Devuelve un panel visual interactivo completo: es la ÚNICA herramienta que necesitas para esta pregunta."
UNIDADES = ["Defensa y Seguridad", "Tráfico Aéreo", "Transporte", "Tecnologías de la Información", "Espacio"]


def semaforo(desv_pct, desv_meur):
    if desv_pct is None:
        return "verde"
    if desv_pct < -15 or desv_meur < -5:
        return "critico"
    if desv_pct < -8:
        return "rojo"
    if desv_pct < -3:
        return "ambar"
    return "verde"


def _r(v, n=1):
    return None if v is None else round(float(v), n)


def register(mcp, load):
    def rows(sql, params=None):
        cur = load().cursor().execute(sql, params or [])
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def result(data, brief):
        data["fuente"] = "Strategy · cubos certificados (datos ficticios)"
        data["consultado"] = dt.datetime.utcnow().isoformat(timespec="minutes") + "Z"
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(brief, ensure_ascii=False, default=str))],
                              structuredContent=json.loads(json.dumps(data, default=str)))

    EBITDA_R = "ingresos_real - coste_de_ventas_real - gastos_de_personal_real - otros_gastos_operativos_real"
    EBITDA_P = "ingresos_presupuesto - coste_de_ventas_presupuesto - gastos_de_personal_presupuesto - otros_gastos_operativos_presupuesto"

    def pyg_by(dim, where, params):
        out = []
        for r in rows(f"""SELECT {dim} AS k, sum(ingresos_real) ir, sum(ingresos_presupuesto) ip, sum({EBITDA_R}) er, sum({EBITDA_P}) ep
                          FROM pyg_mensual WHERE {where} GROUP BY 1 ORDER BY 1""", params):
            d = r["er"] - r["ep"]; p = 100 * (r["er"] / r["ep"] - 1) if r["ep"] else None
            out.append({"nombre": r["k"], "ingresos": _r(r["ir"]), "ingresosPpto": _r(r["ip"]), "ebitda": _r(r["er"]), "ebitdaPpto": _r(r["ep"]),
                        "desvEbitda": _r(d), "desvEbitdaPct": _r(p), "desvIngresosPct": _r(100 * (r["ir"] / r["ip"] - 1)),
                        "margenPct": _r(100 * r["er"] / r["ir"]), "semaforo": semaforo(p, d)})
        return out

    def trend(where, params):
        return [{"periodo": f"{r['ano']}-{int(r['mes']):02d}", "ingresos": _r(r["ir"]), "ingresosPpto": _r(r["ip"]),
                 "ebitda": _r(r["er"]), "ebitdaPpto": _r(r["ep"])}
                for r in rows(f"""SELECT ano, mes, sum(ingresos_real) ir, sum(ingresos_presupuesto) ip, sum({EBITDA_R}) er, sum({EBITDA_P}) ep
                                  FROM pyg_mensual WHERE {where} GROUP BY 1,2 ORDER BY 1,2""", params)]

    def risk_projects(unidad=None, top=10):
        w = "WHERE (margen_presupuestado_pct - margen_previsto_pct > 4 OR coste_estimado_total > importe_contratado)"
        p = []
        if unidad:
            w += " AND unidad_de_negocio = ?"; p.append(unidad)
        return [{"id": r["proyecto_id"], "nombre": r["proyecto"], "cliente": r["cliente"], "unidad": r["unidad_de_negocio"], "pais": r["pais"],
                 "gestor": r["gestor"], "contratado": _r(r["importe_contratado"]), "margenPpto": _r(r["margen_presupuestado_pct"]),
                 "margenPrevisto": _r(r["margen_previsto_pct"]), "erosion": _r(r["margen_presupuestado_pct"] - r["margen_previsto_pct"]),
                 "impacto": _r(r["importe_contratado"] * (r["margen_presupuestado_pct"] - r["margen_previsto_pct"]) / 100, 2),
                 "perdida": bool(r["coste_estimado_total"] > r["importe_contratado"]), "avance": _r(r["avance_pct"]),
                 "hitosRetrasados": int(r["hitos_retrasados"]), "riesgo": r["nivel_de_riesgo"], "tipo": r["tipo_de_contrato"]}
                for r in rows(f"SELECT * FROM proyectos {w} ORDER BY importe_contratado*(margen_presupuestado_pct-margen_previsto_pct) DESC LIMIT {int(top)}", p)]

    @mcp.tool(meta=UI_META, annotations=READ_ONLY, structured_output=False,
              description="LECTURA. Panel ejecutivo del grupo: ingresos y EBITDA acumulados real vs presupuesto, semáforo por unidad de negocio según la política, tendencia mensual y principales alertas. Úsala para preguntas generales: cómo vamos, cómo va el año, resumen del negocio." + ONE_PANEL)
    def panel_resumen_financiero(ano: int = 2026, mes_hasta: int = 11) -> CallToolResult:
        unidades = pyg_by("unidad_de_negocio", "ano = ? AND mes <= ?", [ano, mes_hasta])
        t = rows(f"SELECT sum(ingresos_real) ir, sum(ingresos_presupuesto) ip, sum({EBITDA_R}) er, sum({EBITDA_P}) ep FROM pyg_mensual WHERE ano=? AND mes<=?", [ano, mes_hasta])[0]
        prev = rows(f"SELECT sum(ingresos_real) ir, sum({EBITDA_R}) er FROM pyg_mensual WHERE ano=? AND mes<=?", [ano - 1, mes_hasta])[0]
        cart = rows("SELECT sum(cartera_de_pedidos) c, sum(contratacion_del_mes) ct FROM pyg_mensual WHERE ano=? AND mes=?", [ano, mes_hasta])[0]
        contr = rows("SELECT sum(contratacion_del_mes) ct, sum(ingresos_real) ir FROM pyg_mensual WHERE ano=? AND mes<=?", [ano, mes_hasta])[0]
        total = {"ingresos": _r(t["ir"]), "ingresosPpto": _r(t["ip"]), "ebitda": _r(t["er"]), "ebitdaPpto": _r(t["ep"]),
                 "desvEbitda": _r(t["er"] - t["ep"]), "desvEbitdaPct": _r(100 * (t["er"] / t["ep"] - 1)),
                 "desvIngresosPct": _r(100 * (t["ir"] / t["ip"] - 1)), "margenPct": _r(100 * t["er"] / t["ir"]),
                 "crecIngresosPct": _r(100 * (t["ir"] / prev["ir"] - 1)), "crecEbitdaPct": _r(100 * (t["er"] / prev["er"] - 1)),
                 "cartera": _r(cart["c"]), "bookToBill": _r(contr["ct"] / contr["ir"], 2)}
        total["semaforo"] = semaforo(total["desvEbitdaPct"], total["desvEbitda"])
        alertas = [u for u in sorted(unidades, key=lambda u: u["desvEbitda"]) if u["semaforo"] in ("rojo", "critico")]
        data = {"vista": "resumen", "titulo": f"Resumen financiero {ano}", "periodo": f"ene–{mes_hasta:02d}/{ano}", "ano": ano, "mesHasta": mes_hasta,
                "total": total, "unidades": unidades, "tendencia": trend("ano >= ? - 1", [ano])[-(12 + mes_hasta):],
                "alertas": alertas, "proyectosRiesgo": risk_projects(top=3)}
        brief = {"panel": "resumen", "periodo": data["periodo"], "total": total,
                 "unidades": [f"{u['nombre']}: EBITDA {u['ebitda']} vs {u['ebitdaPpto']} M€ ({u['desvEbitdaPct']} %) {u['semaforo']}" for u in unidades]}
        return result(data, brief)

    @mcp.tool(meta=UI_META, annotations=READ_ONLY, structured_output=False,
              description="LECTURA. Panel de UNA unidad de negocio: KPIs, desviación por región, tendencia mensual de EBITDA real vs presupuesto, desglose de la desviación por partida y proyectos en riesgo. Úsala para '¿por qué X se desvía?', 'cómo va la unidad X'." + ONE_PANEL)
    def panel_unidad(unidad_de_negocio: str, ano: int = 2026, mes_hasta: int = 11) -> CallToolResult:
        u = next((x for x in UNIDADES if unidad_de_negocio.lower()[:5] in x.lower()), unidad_de_negocio)
        w, p = "ano = ? AND mes <= ? AND unidad_de_negocio = ?", [ano, mes_hasta, u]
        regiones = pyg_by("region", w, p)
        paises = sorted(pyg_by("pais", w, p), key=lambda x: x["desvEbitda"])[:6]
        tot = pyg_by("unidad_de_negocio", w, p)[0]
        part = rows(f"""SELECT sum(ingresos_real) ir, sum(ingresos_presupuesto) ip, sum(coste_de_ventas_real) cr, sum(coste_de_ventas_presupuesto) cp,
                        sum(ingresos_real - ingresos_presupuesto) di, sum(coste_de_ventas_real - coste_de_ventas_presupuesto) dc,
                        sum(gastos_de_personal_real - gastos_de_personal_presupuesto) dp, sum(otros_gastos_operativos_real - otros_gastos_operativos_presupuesto) dog
                        FROM pyg_mensual WHERE {w}""", p)[0]
        puente = [{"concepto": "EBITDA presupuesto", "valor": tot["ebitdaPpto"], "tipo": "base"},
                  {"concepto": "Volumen", "valor": _r(part["di"] * (1 - part["cp"] / part["ip"])), "tipo": "delta"},
                  {"concepto": "Margen de ventas", "valor": _r(-(part["cr"] - part["cp"] * part["ir"] / part["ip"])), "tipo": "delta"},
                  {"concepto": "Personal", "valor": _r(-part["dp"]), "tipo": "delta"},
                  {"concepto": "Otros gastos", "valor": _r(-part["dog"]), "tipo": "delta"},
                  {"concepto": "EBITDA real", "valor": tot["ebitda"], "tipo": "base"}]
        data = {"vista": "unidad", "titulo": u, "periodo": f"ene–{mes_hasta:02d}/{ano}", "unidad": u, "total": tot, "regiones": regiones,
                "paises": paises, "tendencia": trend("ano >= ? - 1 AND unidad_de_negocio = ?", [ano, u]), "puente": puente,
                "proyectosRiesgo": risk_projects(u, 6)}
        brief = {"panel": "unidad", "unidad": u, "total": tot, "puenteEbitda": puente,
                 "regiones": [f"{r['nombre']}: {r['desvEbitdaPct']} % ({r['semaforo']})" for r in regiones]}
        return result(data, brief)

    @mcp.tool(meta=UI_META, annotations=READ_ONLY, structured_output=False,
              description="LECTURA. Panel de proyectos en riesgo (erosión de margen > 4 p.p. o pérdida esperada) ordenados por impacto, con mapa de riesgo y resumen por unidad. Filtro opcional por unidad." + ONE_PANEL)
    def panel_proyectos_riesgo(unidad_de_negocio: str = "") -> CallToolResult:
        u = next((x for x in UNIDADES if unidad_de_negocio and unidad_de_negocio.lower()[:5] in x.lower()), None)
        lista = risk_projects(u, 15)
        por_unidad = rows("""SELECT unidad_de_negocio u, count(*) n, sum(importe_contratado*(margen_presupuestado_pct-margen_previsto_pct)/100) imp,
                             sum(CASE WHEN coste_estimado_total > importe_contratado THEN 1 ELSE 0 END) perd FROM proyectos
                             WHERE margen_presupuestado_pct - margen_previsto_pct > 4 OR coste_estimado_total > importe_contratado GROUP BY 1 ORDER BY 3 DESC""")
        tipo = rows("""SELECT tipo_de_contrato t, avg(margen_presupuestado_pct - margen_previsto_pct) e, count(*) n FROM proyectos
                       WHERE estado <> 'Cerrado' GROUP BY 1 ORDER BY 2 DESC""")
        data = {"vista": "proyectos", "titulo": "Proyectos en riesgo" + (f" · {u}" if u else ""), "unidad": u, "proyectos": lista,
                "porUnidad": [{"unidad": r["u"], "proyectos": r["n"], "impacto": _r(r["imp"]), "perdidas": int(r["perd"])} for r in por_unidad],
                "porTipo": [{"tipo": r["t"], "erosionMedia": _r(r["e"]), "proyectos": r["n"]} for r in tipo],
                "totalImpacto": _r(sum(p["impacto"] for p in lista), 1), "conPerdida": sum(p["perdida"] for p in lista)}
        brief = {"panel": "proyectos", "proyectos": [f"{p['id']} {p['nombre']} · {p['cliente']} · erosión {p['erosion']} p.p. · impacto {p['impacto']} M€{' · PÉRDIDA' if p['perdida'] else ''}" for p in lista]}
        return result(data, brief)

    @mcp.tool(meta=UI_META, annotations=READ_ONLY, structured_output=False,
              description="LECTURA. Ficha de UN proyecto (PY-xxxxx o parte del nombre): KPIs, evolución mensual del margen acumulado, ingreso y coste por mes, facturas pendientes de cobro y comparación con su unidad." + ONE_PANEL)
    def panel_proyecto(proyecto: str) -> CallToolResult:
        q = proyecto.strip()
        pr = rows("SELECT * FROM proyectos WHERE upper(proyecto_id) = upper(?) OR lower(proyecto) LIKE lower(?) ORDER BY importe_contratado DESC LIMIT 1", [q, f"%{q}%"])
        if not pr:
            return CallToolResult(isError=True, content=[TextContent(type="text", text=f"No encuentro el proyecto '{q}' en Strategy.")])
        r = pr[0]
        seg = rows("SELECT fecha, ingreso_reconocido i, coste_del_mes c, margen_acumulado_pct m, horas_imputadas h FROM seguimiento_proyectos WHERE proyecto_id = ? ORDER BY fecha", [r["proyecto_id"]])
        med = rows("SELECT avg(margen_previsto_pct) m, avg(avance_pct) a FROM proyectos WHERE unidad_de_negocio = ?", [r["unidad_de_negocio"]])[0]
        fac = rows("""SELECT factura, fecha_vencimiento, importe, dias_vencido, tramo_antiguedad, estado_de_cobro FROM cuentas_por_cobrar
                      WHERE proyecto_id = ? ORDER BY dias_vencido DESC LIMIT 8""", [r["proyecto_id"]])
        p = {"id": r["proyecto_id"], "nombre": r["proyecto"], "cliente": r["cliente"], "unidad": r["unidad_de_negocio"], "pais": r["pais"],
             "gestor": r["gestor"], "tipo": r["tipo_de_contrato"], "estado": r["estado"], "inicio": str(r["fecha_inicio"])[:10], "fin": str(r["fecha_fin_prevista"])[:10],
             "contratado": _r(r["importe_contratado"], 2), "facturado": _r(r["facturado_acumulado"], 2), "costeIncurrido": _r(r["coste_incurrido"], 2),
             "costeEstimado": _r(r["coste_estimado_total"], 2), "margenPpto": _r(r["margen_presupuestado_pct"]), "margenPrevisto": _r(r["margen_previsto_pct"]),
             "avance": _r(r["avance_pct"]), "hitosRetrasados": int(r["hitos_retrasados"]), "riesgo": r["nivel_de_riesgo"],
             "perdida": bool(r["coste_estimado_total"] > r["importe_contratado"]),
             "pendienteFacturar": _r(r["importe_contratado"] * r["avance_pct"] / 100 - r["facturado_acumulado"], 2)}
        data = {"vista": "proyecto", "titulo": f"{p['id']} · {p['nombre']}", "proyecto": p,
                "seguimiento": [{"periodo": str(s["fecha"])[:7], "ingreso": _r(s["i"], 3), "coste": _r(s["c"], 3), "margenAcum": _r(s["m"]), "horas": s["h"]} for s in seg],
                "mediaUnidad": {"margen": _r(med["m"]), "avance": _r(med["a"])},
                "facturas": [{"factura": f["factura"], "vence": str(f["fecha_vencimiento"])[:10], "importe": _r(f["importe"], 2), "dias": int(f["dias_vencido"]),
                              "tramo": f["tramo_antiguedad"], "estado": f["estado_de_cobro"]} for f in fac]}
        return result(data, {"panel": "proyecto", **p})

    @mcp.tool(meta=UI_META, annotations=READ_ONLY, structured_output=False,
              description="LECTURA. Panel de tesorería y circulante: saldo de caja y crédito dispuesto por sociedad, evolución diaria de la caja del grupo en 2026, antigüedad de la deuda de clientes y principales deudores con su rating. Úsala para caja, liquidez, cobros, morosidad." + ONE_PANEL)
    def panel_tesoreria_cobros() -> CallToolResult:
        soc = rows("""WITH u AS (SELECT max(fecha) m FROM tesoreria_diaria)
                      SELECT t.sociedad s, max(CASE WHEN t.fecha=u.m THEN t.saldo_de_caja END) saldo, max(CASE WHEN t.fecha=u.m THEN t.linea_de_credito_dispuesta END) disp,
                      max(CASE WHEN t.fecha=u.m THEN t.linea_de_credito_disponible END) libre, sum(CASE WHEN t.fecha > u.m - INTERVAL 30 DAY THEN t.flujo_neto END) f30
                      FROM tesoreria_diaria t, u GROUP BY 1 ORDER BY 2 DESC""")
        serie = rows("""SELECT fecha, sum(saldo_de_caja) s, sum(linea_de_credito_dispuesta) d FROM tesoreria_diaria GROUP BY 1 ORDER BY 1""")
        aging = rows("""SELECT tramo_antiguedad t, sum(importe) i, count(*) n FROM cuentas_por_cobrar GROUP BY 1""")
        orden = ["No vencido", "1-30", "31-90", "91-180", ">180"]
        deud = rows("""SELECT c.cliente, c.rating_crediticio r, c.pais, sum(x.importe) v, sum(CASE WHEN x.estado_de_cobro='En disputa' THEN x.importe ELSE 0 END) disp,
                       max(c.limite_de_credito) lim FROM cuentas_por_cobrar x JOIN clientes c USING (cliente_id) WHERE x.dias_vencido > 90 GROUP BY 1,2,3 ORDER BY 4 DESC LIMIT 8""")
        tot_cxc = sum(a["i"] for a in aging)
        data = {"vista": "tesoreria", "titulo": "Tesorería y cobros", "fechaCaja": str(serie[-1]["fecha"])[:10], "corteCobros": "2026-11-30",
                "sociedades": [{"sociedad": r["s"], "saldo": _r(r["saldo"]), "creditoDispuesto": _r(r["disp"]), "creditoLibre": _r(r["libre"]),
                                "flujo30": _r(r["f30"]), "tension": bool(r["saldo"] < 0)} for r in soc],
                "serie": [{"fecha": str(r["fecha"])[:10], "saldo": _r(r["s"]), "credito": _r(r["d"])} for r in serie[::3]],
                "aging": [{"tramo": t, "importe": _r(next((a["i"] for a in aging if a["t"] == t), 0)), "facturas": next((a["n"] for a in aging if a["t"] == t), 0)} for t in orden],
                "totalCobrar": _r(tot_cxc), "vencido90": _r(sum(a["i"] for a in aging if a["t"] in ("91-180", ">180"))),
                "deudores": [{"cliente": d["cliente"], "rating": d["r"], "pais": d["pais"], "vencido": _r(d["v"], 2), "disputa": _r(d["disp"], 2)} for d in deud],
                "cajaTotal": _r(sum(r["saldo"] for r in soc)), "creditoTotal": _r(sum(r["disp"] for r in soc))}
        brief = {"panel": "tesoreria", "cajaTotal": data["cajaTotal"], "creditoDispuesto": data["creditoTotal"], "vencidoMas90": data["vencido90"],
                 "sociedadesEnTension": [s["sociedad"] for s in data["sociedades"] if s["tension"]], "topDeudores": [d["cliente"] for d in data["deudores"][:5]]}
        return result(data, brief)

    @mcp.tool(meta=UI_META, annotations=READ_ONLY, structured_output=False,
              description="LECTURA. Panel del pipeline comercial: embudo por etapa, importe ponderado por trimestre de cierre, cobertura frente a los ingresos de 2026 y principales oportunidades. Filtro opcional por unidad." + ONE_PANEL)
    def panel_pipeline(unidad_de_negocio: str = "") -> CallToolResult:
        u = next((x for x in UNIDADES if unidad_de_negocio and unidad_de_negocio.lower()[:5] in x.lower()), None)
        w, p = ("WHERE unidad_de_negocio = ?", [u]) if u else ("", [])
        etapas = ["Cualificación", "Oferta en preparación", "Oferta presentada", "Short-list", "Negociación final"]
        et = {r["etapa"]: r for r in rows(f"SELECT etapa, count(*) n, sum(importe) i, sum(importe_ponderado) p FROM pipeline_comercial {w} GROUP BY 1", p)}
        tri = rows(f"SELECT trimestre_cierre t, sum(importe_ponderado) p, sum(importe) i FROM pipeline_comercial {w} GROUP BY 1 ORDER BY 1", p)
        top = rows(f"SELECT * FROM pipeline_comercial {w} ORDER BY importe_ponderado DESC LIMIT 10", p)
        ing = rows("SELECT sum(ingresos_real) i FROM pyg_mensual WHERE ano = 2026" + (" AND unidad_de_negocio = ?" if u else ""), p)[0]["i"]
        pond27 = sum(r["p"] for r in tri if str(r["t"]).startswith("2027"))
        data = {"vista": "pipeline", "titulo": "Pipeline comercial" + (f" · {u}" if u else ""), "unidad": u,
                "embudo": [{"etapa": e, "oportunidades": et.get(e, {}).get("n", 0), "importe": _r(et.get(e, {}).get("i", 0)), "ponderado": _r(et.get(e, {}).get("p", 0))} for e in etapas],
                "trimestres": [{"trimestre": r["t"], "ponderado": _r(r["p"]), "importe": _r(r["i"])} for r in tri],
                "top": [{"id": r["oportunidad_id"], "nombre": r["oportunidad"], "cliente": r["cliente"], "unidad": r["unidad_de_negocio"], "pais": r["pais"],
                         "etapa": r["etapa"], "prob": int(r["probabilidad_pct"]), "importe": _r(r["importe"]), "ponderado": _r(r["importe_ponderado"]),
                         "cierre": str(r["fecha_cierre_prevista"])[:10], "tipo": r["tipo"]} for r in top],
                "totalImporte": _r(sum(e.get("i", 0) for e in et.values())), "totalPonderado": _r(sum(e.get("p", 0) for e in et.values())),
                "ingresos2026": _r(ing), "ponderado2027": _r(pond27), "cobertura2027Pct": _r(100 * pond27 / ing) if ing else None}
        brief = {"panel": "pipeline", "unidad": u, "total": data["totalImporte"], "ponderado": data["totalPonderado"],
                 "cobertura2027Pct": data["cobertura2027Pct"], "top": [f"{t['id']} {t['nombre']} {t['importe']} M€ {t['etapa']}" for t in data["top"][:5]]}
        return result(data, brief)

    ui_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "panel.html")

    @mcp.resource(UI_URI, name="strategy-finanzas-ui", mime_type="text/html;profile=mcp-app", meta=RES_META)
    def panel_html() -> str:
        with open(ui_path, encoding="utf-8") as f:
            return f.read()



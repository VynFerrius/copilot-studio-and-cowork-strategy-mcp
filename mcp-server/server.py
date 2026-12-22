"""MCP puente entre Copilot Studio / Copilot Cowork y Strategy (Mosaic).

Lee los cubos certificados de Strategy por REST API con una cuenta de servicio de solo lectura,
los expone como tablas SQL (DuckDB) y publica herramientas MCP equivalentes a las del Mosaic MCP
nativo más atajos financieros.
Autenticación: cabecera x-api-key (Copilot Studio) o token delegado de Microsoft Entra ID (Cowork).
"""
import os, re, time, threading, contextvars
import duckdb, jwt
import panels, actions, native
from jwt import PyJWKClient
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from mstrio.connection import Connection
from mstrio.project_objects.datasets import SuperCube
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

STRATEGY_URL = os.environ["STRATEGY_URL"]
STRATEGY_USER = os.environ["STRATEGY_USER"]
STRATEGY_PASSWORD = os.environ["STRATEGY_PASSWORD"]
STRATEGY_PROJECT_ID = os.environ["STRATEGY_PROJECT_ID"]
API_KEY = os.environ.get("MCP_API_KEY", "")
TENANT_ID = os.environ.get("ENTRA_TENANT_ID", "")
CLIENT_ID = os.environ.get("ENTRA_CLIENT_ID", "")
SSO_APP_ID_URI = os.environ.get("ENTRA_SSO_APP_ID_URI", "")
SCOPE = os.environ.get("ENTRA_SCOPE", "strategy.read")
PUBLIC_URL = os.environ.get("PUBLIC_MCP_URL", "")
TTL = int(os.environ.get("CACHE_SECONDS", "600"))
TOKEN_STORE_CLIENT_ID = "ab3be6b7-f5df-413d-ac2d-abf1e3fd9c0b"

# Tablas expuestas: nombre SQL -> nombre del cubo en Strategy.
CUBES = {
    "pyg_mensual": "Finanzas Demo - PyG Mensual",
    "clientes": "Finanzas Demo - Clientes",
    "proyectos": "Finanzas Demo - Proyectos",
    "seguimiento_proyectos": "Finanzas Demo - Seguimiento Mensual Proyectos",
    "cuentas_por_cobrar": "Finanzas Demo - Cuentas por Cobrar",
    "proveedores": "Finanzas Demo - Proveedores",
    "cuentas_por_pagar": "Finanzas Demo - Cuentas por Pagar",
    "tesoreria_diaria": "Finanzas Demo - Tesoreria Diaria",
    "gastos_estructura": "Finanzas Demo - Gastos de Estructura",
    "plantilla": "Finanzas Demo - Plantilla y Productividad",
    "pipeline_comercial": "Finanzas Demo - Pipeline Comercial",
}
DESC = {
    "pyg_mensual": "Cuenta de resultados de gestión mensual (M€) ene-2024 a nov-2026 por unidad de negocio, región, país y sociedad: ingresos real/presupuesto/forecast, coste de ventas, personal, otros gastos, amortización, cartera y contratación.",
    "clientes": "Maestro de clientes: sector, país, región, rating crediticio, límite de crédito (M€), plazo de pago y segmento. Se cruza por cliente_id.",
    "proyectos": "Cartera de proyectos (M€): cliente, unidad, país, gestor, tipo de contrato, fechas, estado, contratado, facturado, coste incurrido y estimado, margen previsto vs presupuestado, avance, hitos retrasados y nivel de riesgo.",
    "seguimiento_proyectos": "Evolución mensual por proyecto (M€): ingreso reconocido, coste del mes, acumulados, margen acumulado % y horas. Se cruza por proyecto_id.",
    "cuentas_por_cobrar": "Facturas emitidas pendientes a 30/11/2026 (M€) por cliente, proyecto, unidad, país y sociedad, con días vencido, tramo de antigüedad y estado de cobro.",
    "proveedores": "Maestro de proveedores con categoría de gasto, país y plazo de pago.",
    "cuentas_por_pagar": "Facturas de proveedor (M€) por categoría, proyecto, unidad y sociedad con vencimiento y estado.",
    "tesoreria_diaria": "Tesorería diaria 2026 por sociedad (M€): cobros, pagos, flujo neto, saldo de caja y líneas de crédito dispuesta/disponible.",
    "gastos_estructura": "Gastos de estructura mensuales (M€) por centro de coste y concepto, real vs presupuesto.",
    "plantilla": "Plantilla mensual (FTE), altas, bajas, horas facturables/disponibles, utilización % y coste de personal (M€) por unidad, región y país.",
    "pipeline_comercial": "Oportunidades abiertas (M€): unidad, cliente, país, responsable, etapa, probabilidad, importe, importe ponderado, fecha/trimestre de cierre, margen estimado y tipo.",
}
CUBE_FOLDER_ID = os.environ["STRATEGY_FOLDER_ID"]
INT_COLS = {"ano", "mes", "dias_vencido", "hitos_retrasados", "probabilidad_pct", "plazo_de_pago_dias"}

_lock = threading.Lock()
_state = {"loaded": 0.0, "db": None, "meta": {}}


def _snake(name: str) -> str:
    s = name.lower()
    for a, b in zip("áéíóúüñ", "aeiouun"):
        s = s.replace(a, b)
    s = s.replace("%", "pct")
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def _load():
    with _lock:
        if _state["db"] is not None and time.time() - _state["loaded"] < TTL:
            return _state["db"]
        conn = Connection(STRATEGY_URL, STRATEGY_USER, STRATEGY_PASSWORD, login_mode=1,
                          project_id=STRATEGY_PROJECT_ID, verbose=False)
        try:
            ids = {o["name"]: o["id"] for o in conn.get(f"{conn.base_url}/api/folders/{CUBE_FOLDER_ID}").json() if o.get("type") == 3}
            db = duckdb.connect(":memory:")
            meta = {}
            project = getattr(conn, "project_name", None) or "Strategy"
            db.execute(f'CREATE SCHEMA IF NOT EXISTS "{project}"')
            for table, cube_name in CUBES.items():
                df = SuperCube(conn, id=ids[cube_name]).to_dataframe()
                originals = list(df.columns)
                df.columns = [_snake(c) for c in df.columns]
                for c in df.columns:
                    if c.startswith("fecha"):
                        df[c] = df[c].astype("datetime64[ns]")
                    elif c in INT_COLS:
                        df[c] = df[c].astype(int)
                db.register(f"_{table}", df)
                db.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM _{table}")
                db.unregister(f"_{table}")
                # Vista con los nombres de Mosaic (proyecto.modelo y columnas en minúsculas) para las herramientas nativas.
                cols = ", ".join(f'{s} AS "{o.lower()}"' for s, o in zip(df.columns, originals))
                db.execute(f'CREATE OR REPLACE VIEW "{project}"."{cube_name}" AS SELECT {cols} FROM {table}')
                meta[table] = {"cubo": cube_name, "filas": len(df), "proyecto": project,
                               "columnas": [(c, str(t)) for c, t in zip(df.columns, df.dtypes)],
                               "nativas": [(o.lower(), str(t)) for o, t in zip(originals, df.dtypes)]}
            _state.update(db=db, meta=meta, loaded=time.time())
            return db
        finally:
            try:
                conn.close()
            except Exception:
                pass


def _md(cur, limit=200):
    cols = [d[0] for d in cur.description]
    rows = cur.fetchmany(limit)
    def f(v):
        if isinstance(v, float):
            return f"{v:,.2f}"
        return "" if v is None else str(v)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(f(v) for v in r) + " |" for r in rows]
    return "\n".join(out) + f"\n\n_{len(rows)} filas · fuente: Strategy (cubos certificados, datos ficticios)_"


def _q(sql, params=None, limit=200):
    return _md(_load().cursor().execute(sql, params or []), limit)


mcp = FastMCP("Strategy Finanzas (demo)", stateless_http=True, json_response=True,
              transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))


@mcp.tool()
def listar_modelos() -> str:
    """Lista los modelos/cubos certificados de Strategy disponibles como tablas SQL, con su descripción y número de filas. Llamar primero si no conoces las tablas."""
    _load()
    return "\n".join(f"- `{t}` (cubo Strategy: {m['cubo']}, {m['filas']} filas): {DESC[t]}" for t, m in _state["meta"].items())


@mcp.tool()
def obtener_semantica(tabla: str) -> str:
    """Devuelve las columnas y tipos de una tabla (ver listar_modelos). Úsalo antes de escribir SQL para usar los nombres exactos de columna."""
    _load()
    m = _state["meta"].get(tabla)
    if not m:
        return f"Tabla desconocida. Opciones: {', '.join(_state['meta'])}"
    return f"Tabla `{tabla}` (cubo {m['cubo']}). {DESC[tabla]}\n" + "\n".join(f"- {c} ({t})" for c, t in m["columnas"])


@mcp.tool()
def consultar_sql(sql: str) -> str:
    """Ejecuta una consulta SQL SELECT de solo lectura sobre las tablas de Strategy y devuelve una tabla Markdown (máx. 200 filas). Importes en millones de euros. Ejemplo: SELECT unidad_de_negocio, sum(ingresos_real) FROM pyg_mensual WHERE ano = 2026 GROUP BY 1."""
    if not re.match(r"^\s*(with|select)\b", sql, re.I) or re.search(r"\b(insert|update|delete|drop|create|alter|attach|copy|pragma|install|load|export|read_csv|read_parquet)\b", sql, re.I):
        return "Solo se permiten consultas SELECT de lectura sobre las tablas de Strategy."
    try:
        return _q(sql)
    except Exception as e:
        return f"Error SQL: {e}. Revisa los nombres con obtener_semantica."


@mcp.tool()
def resumen_pyg(ano: int = 2026, mes_hasta: int = 11, unidad_de_negocio: str = "") -> str:
    """Cuenta de resultados acumulada (enero..mes_hasta) real vs presupuesto: ingresos, EBITDA, desviaciones en M€ y % y margen EBITDA. Sin unidad: por unidad de negocio; con unidad_de_negocio: desglose por región."""
    dim = "region" if unidad_de_negocio else "unidad_de_negocio"
    where = "ano = ? AND mes <= ?" + (" AND unidad_de_negocio = ?" if unidad_de_negocio else "")
    params = [ano, mes_hasta] + ([unidad_de_negocio] if unidad_de_negocio else [])
    sql = f"""
    WITH b AS (SELECT {dim} AS dim,
      sum(ingresos_real) ir, sum(ingresos_presupuesto) ip,
      sum(ingresos_real - coste_de_ventas_real - gastos_de_personal_real - otros_gastos_operativos_real) er,
      sum(ingresos_presupuesto - coste_de_ventas_presupuesto - gastos_de_personal_presupuesto - otros_gastos_operativos_presupuesto) ep
      FROM pyg_mensual WHERE {where} GROUP BY ROLLUP({dim}))
    SELECT coalesce(dim, 'TOTAL') AS "{dim}", round(ir,1) AS "Ingresos real", round(ip,1) AS "Ingresos ppto",
      round(100*(ir/ip-1),1) AS "Desv. ingresos %", round(er,1) AS "EBITDA real", round(ep,1) AS "EBITDA ppto",
      round(er-ep,1) AS "Desv. EBITDA M€", round(100*(er/ep-1),1) AS "Desv. EBITDA %", round(100*er/ir,1) AS "Margen EBITDA %"
    FROM b ORDER BY dim IS NULL, "Desv. EBITDA %" """
    head = f"PyG acumulado {ano} (ene-{mes_hasta:02d}){' · ' + unidad_de_negocio if unidad_de_negocio else ''}"
    return head + "\n\n" + _q(sql, params)


@mcp.tool()
def proyectos_en_riesgo(top: int = 10, unidad_de_negocio: str = "") -> str:
    """Proyectos en riesgo según la política (erosión de margen > 4 p.p. o pérdida esperada), ordenados por impacto en M€."""
    where = "WHERE (margen_presupuestado_pct - margen_previsto_pct > 4 OR coste_estimado_total > importe_contratado)"
    if unidad_de_negocio:
        where += " AND unidad_de_negocio = ?"
    sql = f"""SELECT proyecto_id AS "Proyecto", proyecto AS "Nombre", cliente AS "Cliente", unidad_de_negocio AS "Unidad", gestor AS "Gestor",
      round(importe_contratado,1) AS "Contratado M€", margen_presupuestado_pct AS "Margen ppto %", margen_previsto_pct AS "Margen previsto %",
      round(margen_presupuestado_pct - margen_previsto_pct,1) AS "Erosión p.p.",
      round(importe_contratado*(margen_presupuestado_pct - margen_previsto_pct)/100,2) AS "Impacto M€",
      CASE WHEN coste_estimado_total > importe_contratado THEN 'Pérdida esperada' ELSE estado END AS "Estado"
      FROM proyectos {where} ORDER BY "Impacto M€" DESC LIMIT {int(top)}"""
    return _q(sql, [unidad_de_negocio] if unidad_de_negocio else [])


@mcp.tool()
def antiguedad_cobros() -> str:
    """Cuentas por cobrar a 30/11/2026 por tramo de antigüedad y top 10 clientes con saldo vencido > 90 días."""
    a = _q("""SELECT tramo_antiguedad AS "Tramo", count(*) AS "Facturas", round(sum(importe),1) AS "Importe M€",
              round(100*sum(importe)/sum(sum(importe)) OVER (),1) AS "% total" FROM cuentas_por_cobrar GROUP BY 1
              ORDER BY CASE tramo_antiguedad WHEN 'No vencido' THEN 0 WHEN '1-30' THEN 1 WHEN '31-90' THEN 2 WHEN '91-180' THEN 3 ELSE 4 END""")
    b = _q("""SELECT cliente AS "Cliente", count(*) AS "Facturas", round(sum(importe),2) AS "Vencido >90d M€",
              sum(CASE WHEN estado_de_cobro='En disputa' THEN 1 ELSE 0 END) AS "En disputa"
              FROM cuentas_por_cobrar WHERE dias_vencido > 90 GROUP BY 1 ORDER BY 3 DESC LIMIT 10""")
    return "Antigüedad de la deuda (corte 30/11/2026)\n\n" + a + "\n\nTop clientes con vencido > 90 días\n\n" + b


@mcp.tool()
def posicion_tesoreria() -> str:
    """Último saldo de caja por sociedad, flujo neto de los últimos 30 días, línea de crédito dispuesta y liquidez disponible (caja + crédito no dispuesto)."""
    return _q("""WITH u AS (SELECT max(fecha) m FROM tesoreria_diaria)
      SELECT t.sociedad AS "Sociedad", strftime(u.m, '%d/%m/%Y') AS "Fecha",
        round(max(CASE WHEN t.fecha = u.m THEN t.saldo_de_caja END),1) AS "Saldo caja M€",
        round(sum(CASE WHEN t.fecha > u.m - INTERVAL 30 DAY THEN t.flujo_neto END),1) AS "Flujo neto 30 días M€",
        round(max(CASE WHEN t.fecha = u.m THEN t.linea_de_credito_dispuesta END),1) AS "Crédito dispuesto M€",
        round(max(CASE WHEN t.fecha = u.m THEN greatest(t.saldo_de_caja,0) + t.linea_de_credito_disponible END),1) AS "Liquidez disponible M€"
      FROM tesoreria_diaria t, u GROUP BY 1, 2 ORDER BY 3 DESC""")


@mcp.tool()
def resumen_pipeline(unidad_de_negocio: str = "") -> str:
    """Pipeline comercial abierto: importe total y ponderado por unidad (o por etapa si se indica unidad) y por trimestre de cierre, más las 10 mayores oportunidades."""
    w, p = ("WHERE unidad_de_negocio = ?", [unidad_de_negocio]) if unidad_de_negocio else ("", [])
    dim = "etapa" if unidad_de_negocio else "unidad_de_negocio"
    a = _q(f"""SELECT coalesce({dim}, 'TOTAL') AS "{dim}", count(*) AS "Oportunidades", round(sum(importe),1) AS "Importe M€",
               round(sum(importe_ponderado),1) AS "Ponderado M€", round(avg(margen_estimado_pct),1) AS "Margen estimado %"
               FROM pipeline_comercial {w} GROUP BY ROLLUP({dim}) ORDER BY {dim} IS NULL, 4 DESC""", p)
    b = _q(f"""SELECT trimestre_cierre AS "Trimestre", round(sum(importe_ponderado),1) AS "Ponderado M€" FROM pipeline_comercial {w}
               GROUP BY 1 ORDER BY 1""", p)
    c = _q(f"""SELECT oportunidad_id AS "Oportunidad", oportunidad AS "Nombre", cliente AS "Cliente", unidad_de_negocio AS "Unidad",
               etapa AS "Etapa", probabilidad_pct AS "Prob. %", round(importe,1) AS "Importe M€", fecha_cierre_prevista AS "Cierre"
               FROM pipeline_comercial {w} ORDER BY importe_ponderado DESC LIMIT 10""", p)
    return "Pipeline por " + dim + "\n\n" + a + "\n\nPonderado por trimestre de cierre\n\n" + b + "\n\nTop 10 oportunidades (por ponderado)\n\n" + c


@mcp.tool()
def desviacion_gastos_estructura(ano: int = 2026, mes_hasta: int = 11) -> str:
    """Gastos de estructura acumulados real vs presupuesto por concepto y top 10 centros de coste con mayor sobrecoste."""
    a = _q("""SELECT coalesce(concepto,'TOTAL') AS "Concepto", round(sum(gasto_real),2) AS "Real M€", round(sum(gasto_presupuesto),2) AS "Ppto M€",
              round(sum(gasto_real-gasto_presupuesto),2) AS "Desv. M€", round(100*(sum(gasto_real)/sum(gasto_presupuesto)-1),1) AS "Desv. %"
              FROM gastos_estructura WHERE ano = ? AND mes <= ? GROUP BY ROLLUP(concepto) ORDER BY concepto IS NULL, 4 DESC""", [ano, mes_hasta])
    b = _q("""SELECT centro_de_coste AS "Centro de coste", unidad_de_negocio AS "Unidad", round(sum(gasto_real-gasto_presupuesto),2) AS "Sobrecoste M€",
              round(100*(sum(gasto_real)/sum(gasto_presupuesto)-1),1) AS "Desv. %" FROM gastos_estructura WHERE ano = ? AND mes <= ?
              GROUP BY 1,2 ORDER BY 3 DESC LIMIT 10""", [ano, mes_hasta])
    return f"Gastos de estructura {ano} (ene-{mes_hasta:02d})\n\n" + a + "\n\nCentros con mayor sobrecoste\n\n" + b


@mcp.tool()
def productividad_plantilla(ano: int = 2026, mes: int = 11) -> str:
    """Plantilla (FTE), utilización %, altas, bajas y coste de personal por unidad de negocio en un mes, comparado con el mismo mes del año anterior."""
    return _q("""SELECT unidad_de_negocio AS "Unidad",
        sum(CASE WHEN ano=? THEN plantilla_fte END) AS "FTE", sum(CASE WHEN ano=?-1 THEN plantilla_fte END) AS "FTE año anterior",
        round(100*sum(CASE WHEN ano=? THEN horas_facturables END)/sum(CASE WHEN ano=? THEN horas_disponibles END),1) AS "Utilización %",
        round(100*sum(CASE WHEN ano=?-1 THEN horas_facturables END)/sum(CASE WHEN ano=?-1 THEN horas_disponibles END),1) AS "Utilización % año ant.",
        sum(CASE WHEN ano=? THEN altas END) AS "Altas", sum(CASE WHEN ano=? THEN bajas END) AS "Bajas",
        round(sum(CASE WHEN ano=? THEN coste_de_personal END),1) AS "Coste personal M€"
      FROM plantilla WHERE mes = ? AND ano IN (?, ?-1) GROUP BY 1 ORDER BY 4""", [ano] * 9 + [mes, ano, ano])


_jwks = PyJWKClient(f"https://login.microsoftonline.com/{TENANT_ID}/discovery/v2.0/keys") if TENANT_ID else None

panels.register(mcp, _load)
native.register(mcp, _load, _state, _md, DESC)
_principal = contextvars.ContextVar("principal", default="Agente Copilot Studio (clave de API)")


def _invalidate():
    _state["loaded"] = 0.0


actions.register(mcp, {"url": STRATEGY_URL, "user": STRATEGY_USER, "password": STRATEGY_PASSWORD, "project": STRATEGY_PROJECT_ID,
                       "folder": CUBE_FOLDER_ID}, _load, _invalidate, _principal.get)


def _valid_entra(token: str):
    if not _jwks:
        return None
    key = _jwks.get_signing_key_from_jwt(token).key
    aud = [a for a in [CLIENT_ID, f"api://{CLIENT_ID}", SSO_APP_ID_URI] if a]
    p = jwt.decode(token, key, algorithms=["RS256"], audience=aud,
                   issuer=f"https://login.microsoftonline.com/{TENANT_ID}/v2.0", leeway=60)
    if p.get("tid") == TENANT_ID and p.get("azp") == TOKEN_STORE_CLIENT_ID and SCOPE in str(p.get("scp", "")).split():
        return str(p.get("name") or p.get("preferred_username") or "Usuario Entra")
    return None


class Auth(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.url.path.startswith("/mcp"):
            ok = bool(API_KEY) and request.headers.get("x-api-key") == API_KEY
            if not ok:
                m = re.match(r"Bearer\s+(.+)", request.headers.get("authorization", ""), re.I)
                try:
                    who = _valid_entra(m.group(1)) if m else None
                except Exception:
                    who = None
                if who:
                    ok = True
                    _principal.set(who)
            if not ok:
                base = PUBLIC_URL.rsplit("/mcp", 1)[0]
                hdr = {"WWW-Authenticate": f'Bearer resource_metadata="{base}/.well-known/oauth-protected-resource"'} if PUBLIC_URL else {}
                return JSONResponse({"error": "unauthorized"}, status_code=401, headers=hdr)
        return await call_next(request)


app = mcp.streamable_http_app()


async def _prm(request):
    return JSONResponse({"resource": PUBLIC_URL, "authorization_servers": [f"https://login.microsoftonline.com/{TENANT_ID}/v2.0"],
                         "scopes_supported": [f"{SSO_APP_ID_URI or 'api://' + CLIENT_ID}/{SCOPE}"], "bearer_methods_supported": ["header"]})


async def _health(request):
    return JSONResponse({"ok": True, "loaded": bool(_state["db"])})

app.add_route("/.well-known/oauth-protected-resource", _prm)
app.add_route("/.well-known/oauth-protected-resource/mcp", _prm)
app.add_route("/healthz", _health)
app.add_middleware(Auth)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))


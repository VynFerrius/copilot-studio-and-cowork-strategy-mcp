"""Acciones de escritura sobre Strategy (con confirmación explícita y trazabilidad).

Los registros se guardan en cubos de Strategy propios de la demo (no se modifican los cubos de datos de gestión):
- "Finanzas Demo - Ajustes de Cierre": provisiones y ajustes propuestos en el cierre.
- "Finanzas Demo - Plan de Acciones": acciones correctoras ligadas a desviaciones.
"""
import datetime as dt
import threading
import pandas as pd
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from mstrio.connection import Connection
from mstrio.project_objects.datasets import SuperCube

WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)
AJUSTES = ("Finanzas Demo - Ajustes de Cierre", "ajustes")
ACCIONES = ("Finanzas Demo - Plan de Acciones", "acciones")
NO_CONFIRM = ("Falta la confirmación explícita del usuario. Muestra exactamente lo que se va a registrar en Strategy "
              "y pide confirmación; vuelve a llamar con confirmado=true solo tras un sí explícito.")


def register(mcp, cfg, load, invalidate, principal):
    lock = threading.Lock()

    def conn():
        return Connection(cfg["url"], cfg["user"], cfg["password"], login_mode=1, project_id=cfg["project"], verbose=False)

    def find(c, name):
        return next((o["id"] for o in c.get(f"{c.base_url}/api/folders/{cfg['folder']}").json() if o.get("type") == 3 and o["name"] == name), None)

    def read(spec):
        c = conn()
        try:
            cid = find(c, spec[0])
            return SuperCube(c, id=cid).to_dataframe() if cid else pd.DataFrame()
        finally:
            c.close()

    def write(spec, df, replace=False):
        for col in df.columns:
            if col.startswith("Fecha"):
                df[col] = pd.to_datetime(df[col]).astype("datetime64[ns]")
        c = conn()
        try:
            cid = find(c, spec[0])
            if cid is None:
                cube = SuperCube(connection=c, name=spec[0], description="Registros creados desde el agente de Copilot Studio / Cowork (demo).")
                cube.add_table(name=spec[1], data_frame=df, update_policy="replace")
                cube.create(folder_id=cfg["folder"], force=True)
                cid = cube.id
                c.put(f"{c.base_url}/api/objects/{cid}/certify", params={"type": 3, "certify": "true"})
            else:
                cube = SuperCube(c, id=cid)
                cube.add_table(name=spec[1], data_frame=df, update_policy="replace" if replace else "add")
                cube.update()
            return cid
        finally:
            c.close()

    def ok(text, data):
        return CallToolResult(content=[TextContent(type="text", text=text)], structuredContent=data)

    def err(text):
        return CallToolResult(isError=True, content=[TextContent(type="text", text=text)])

    def now():
        return pd.Timestamp(dt.datetime.now(dt.UTC).replace(tzinfo=None)).floor("s")

    @mcp.tool(annotations=WRITE, structured_output=False,
              description="ESCRITURA en Strategy. Registra una provisión (o ajuste de cierre) para un proyecto con pérdida esperada o erosión de margen, en el cubo 'Finanzas Demo - Ajustes de Cierre', en estado 'Pendiente de validación' por Contabilidad. Si no se indica importe y el proyecto tiene pérdida esperada, usa la pérdida (coste estimado − contratado). Antes de llamarla muestra proyecto, importe, periodo y motivo y pide confirmación; llama con confirmado=true solo tras un sí explícito.")
    def registrar_provision(proyecto_id: str, motivo: str, importe_meur: float | None = None, periodo: str = "2026-11",
                            tipo: str = "Provisión por pérdida esperada", confirmado: bool = False) -> CallToolResult:
        db = load()
        p = db.cursor().execute("SELECT proyecto_id, proyecto, unidad_de_negocio, cliente, importe_contratado, coste_estimado_total FROM proyectos WHERE upper(proyecto_id)=upper(?)",
                                [proyecto_id.strip()]).fetchone()
        if not p:
            return err(f"No existe el proyecto {proyecto_id} en Strategy.")
        perdida = max(0.0, p[5] - p[4])
        imp = round(importe_meur if importe_meur is not None else perdida, 3)
        if imp <= 0:
            return err(f"{p[0]} no tiene pérdida esperada; indica el importe de la provisión o ajuste.")
        if not confirmado:
            return err(NO_CONFIRM + f" Propuesta: {tipo} de {imp} M€ en {p[0]} ({p[1]}, {p[3]}) para el periodo {periodo}. Motivo: {motivo}.")
        with lock:
            prev = read(AJUSTES)
            rid = f"AJ-{len(prev) + 1:04d}"
            write(AJUSTES, pd.DataFrame([{"Registro ID": rid, "Fecha registro": now(), "Tipo": tipo, "Proyecto ID": p[0], "Proyecto": p[1],
                                          "Unidad de negocio": p[2], "Periodo": periodo, "Importe": imp, "Motivo": motivo[:500],
                                          "Registrado por": principal(), "Estado": "Pendiente de validación"}]))
        invalidate()
        return ok(f"Registrado en Strategy: {rid} · {tipo} de {imp} M€ en {p[0]} ({p[1]}) · periodo {periodo} · estado 'Pendiente de validación' · registrado por {principal()}.",
                  {"registro": rid, "proyecto": p[0], "importe": imp, "estado": "Pendiente de validación"})

    @mcp.tool(annotations=WRITE, structured_output=False,
              description="ESCRITURA en Strategy. Registra una acción correctora del plan de acción (por ejemplo tras una desviación Rojo/Crítico) en el cubo 'Finanzas Demo - Plan de Acciones' con responsable, fecha objetivo e impacto estimado en EBITDA (M€). Antes de llamarla muestra todos los campos y pide confirmación; llama con confirmado=true solo tras un sí explícito.")
    def registrar_accion_correctora(unidad_de_negocio: str, descripcion: str, responsable: str, fecha_objetivo: str,
                                    impacto_estimado_meur: float, region: str = "", severidad: str = "Rojo", confirmado: bool = False) -> CallToolResult:
        try:
            fobj = pd.Timestamp(fecha_objetivo)
        except Exception:
            return err("fecha_objetivo debe tener formato AAAA-MM-DD.")
        if not confirmado:
            return err(NO_CONFIRM + f" Propuesta: [{severidad}] {unidad_de_negocio}{' · ' + region if region else ''}: {descripcion} · responsable {responsable} · objetivo {fobj.date()} · impacto {impacto_estimado_meur} M€.")
        with lock:
            prev = read(ACCIONES)
            aid = f"AC-{len(prev) + 1:04d}"
            write(ACCIONES, pd.DataFrame([{"Acción ID": aid, "Fecha registro": now(), "Unidad de negocio": unidad_de_negocio, "Región": region or "Todas",
                                           "Descripción": descripcion[:500], "Responsable": responsable, "Fecha objetivo": fobj,
                                           "Impacto estimado": round(impacto_estimado_meur, 3), "Severidad": severidad, "Estado": "Abierta",
                                           "Comentario de cierre": "", "Registrado por": principal()}]))
        invalidate()
        return ok(f"Registrada en Strategy: {aid} · {unidad_de_negocio} · {descripcion} · responsable {responsable} · objetivo {fobj.date()} · impacto {impacto_estimado_meur} M€ · estado 'Abierta'.",
                  {"accion": aid, "estado": "Abierta"})

    @mcp.tool(annotations=WRITE, structured_output=False,
              description="ESCRITURA en Strategy. Cambia el estado de una acción del plan de acción (AC-xxxx) a 'En curso' o 'Cerrada' con un comentario. Pide confirmación antes; llama con confirmado=true solo tras un sí explícito.")
    def actualizar_accion(accion_id: str, estado: str, comentario: str, confirmado: bool = False) -> CallToolResult:
        if estado not in ("En curso", "Cerrada", "Abierta"):
            return err("estado debe ser 'Abierta', 'En curso' o 'Cerrada'.")
        with lock:
            df = read(ACCIONES)
            if df.empty or accion_id.upper() not in set(df["Acción ID"].str.upper()):
                return err(f"No existe la acción {accion_id} en Strategy.")
            if not confirmado:
                return err(NO_CONFIRM + f" Propuesta: {accion_id} pasa a '{estado}' con comentario: {comentario}.")
            m = df["Acción ID"].str.upper() == accion_id.upper()
            df.loc[m, "Estado"] = estado
            df.loc[m, "Comentario de cierre"] = f"{comentario[:400]} ({principal()}, {now():%Y-%m-%d})"
            write(ACCIONES, df, replace=True)
        invalidate()
        return ok(f"Actualizada en Strategy: {accion_id} → {estado}.", {"accion": accion_id, "estado": estado})

    @mcp.tool(annotations=READ, structured_output=False,
              description="LECTURA. Lista las provisiones/ajustes de cierre y las acciones correctoras registradas en Strategy desde el agente, con su estado y responsable.")
    def listar_ajustes_y_acciones() -> str:
        cols = {AJUSTES: ["Registro ID", "Tipo", "Proyecto ID", "Proyecto", "Unidad de negocio", "Periodo", "Importe", "Estado", "Registrado por", "Motivo"],
                ACCIONES: ["Acción ID", "Unidad de negocio", "Región", "Severidad", "Descripción", "Responsable", "Fecha objetivo", "Impacto estimado", "Estado", "Comentario de cierre"]}
        out = []
        for spec, title in ((AJUSTES, "Ajustes de cierre (importes en M€)"), (ACCIONES, "Plan de acciones (impacto en M€)")):
            df = read(spec)
            if not df.empty:
                if "Fecha objetivo" in df:
                    df["Fecha objetivo"] = pd.to_datetime(df["Fecha objetivo"]).dt.strftime("%Y-%m-%d")
                df = df[[c for c in cols[spec] if c in df.columns]].sort_values(cols[spec][0])
            out.append(f"### {title}\n" + ("Sin registros todavía." if df.empty else _md(df)))
        return "\n\n".join(out)


def _md(df):
    rows = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    rows += ["| " + " | ".join("" if pd.isna(v) else (str(v)[:10] if isinstance(v, pd.Timestamp) else str(v)) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(rows)

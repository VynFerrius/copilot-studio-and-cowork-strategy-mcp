import os, pandas as pd
from mstrio.connection import Connection
from mstrio.project_objects.datasets import SuperCube

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "csv")
FOLDER = os.environ["STRATEGY_FOLDER_ID"]  # carpeta destino de los cubos
c = Connection(os.environ["STRATEGY_URL"], os.environ["STRATEGY_ADMIN_USER"], os.environ["STRATEGY_ADMIN_PASSWORD"], login_mode=1,
               project_id=os.environ["STRATEGY_PROJECT_ID"], verbose=False)

ONLY = set(os.environ.get("ONLY", "").split(",")) - {""}


def borrar_anteriores():
    """Borra los cubos anteriores de la carpeta (creados en esta misma demo)."""
    names = {SPECS[t][0] for t in ONLY} if ONLY else None
    for o in c.get(f"{c.base_url}/api/folders/{FOLDER}").json():
        if o.get("type") == 3 and (names is None or o["name"] in names):
            r = c.delete(f"{c.base_url}/api/objects/{o['id']}", params={"type": 3}); print("borrado", o["name"], r.status_code)


SPECS = {
    "pyg_mensual": ("Finanzas Demo - PyG Mensual", ["Año", "Mes"], "Cuenta de resultados de gestión mensual (M€) ene-2024 a nov-2026 por unidad de negocio, región, país y sociedad: ingresos real/presupuesto/forecast, coste de ventas, personal, otros gastos, amortización, cartera y contratación."),
    "clientes": ("Finanzas Demo - Clientes", [], "Maestro de 140 clientes: sector, país, región, rating crediticio, límite de crédito (M€), plazo de pago y segmento."),
    "proyectos": ("Finanzas Demo - Proyectos", ["Hitos retrasados"], "Cartera de 420 proyectos (M€): cliente, unidad, país, gestor, tipo de contrato, fechas, estado, contratado, facturado, coste incurrido y estimado, margen previsto vs presupuestado, avance, hitos retrasados y nivel de riesgo."),
    "seguimiento_proyectos": ("Finanzas Demo - Seguimiento Mensual Proyectos", ["Año", "Mes"], "Evolución mensual de cada proyecto (M€): ingreso reconocido, coste del mes, acumulados, margen acumulado y horas imputadas."),
    "cuentas_por_cobrar": ("Finanzas Demo - Cuentas por Cobrar", ["Días vencido"], "4.200 facturas emitidas pendientes a 30/11/2026 (M€) por cliente, proyecto, unidad, país y sociedad con antigüedad, tramo y estado de cobro."),
    "proveedores": ("Finanzas Demo - Proveedores", ["Plazo de pago (días)"], "Maestro de 40 proveedores con categoría de gasto, país y plazo de pago."),
    "cuentas_por_pagar": ("Finanzas Demo - Cuentas por Pagar", ["Días vencido"], "3.600 facturas de proveedor (M€) por categoría, proyecto, unidad y sociedad con vencimiento y estado."),
    "tesoreria_diaria": ("Finanzas Demo - Tesoreria Diaria", ["Año", "Mes"], "Tesorería diaria 2026 por sociedad (M€): cobros, pagos, flujo neto, saldo de caja y líneas de crédito."),
    "gastos_estructura": ("Finanzas Demo - Gastos de Estructura", ["Año", "Mes"], "Gastos de estructura mensuales (M€) por centro de coste y concepto (viajes, licencias, alquileres, consultoría, formación, marketing, cloud, mantenimiento), real vs presupuesto."),
    "plantilla": ("Finanzas Demo - Plantilla y Productividad", ["Año", "Mes"], "Plantilla mensual (FTE), altas, bajas, horas facturables y disponibles, utilización % y coste de personal (M€) por unidad, región y país."),
    "pipeline_comercial": ("Finanzas Demo - Pipeline Comercial", ["Probabilidad %"], "900 oportunidades abiertas (M€) por unidad, cliente, país y responsable: etapa, probabilidad, importe, importe ponderado, fecha y trimestre de cierre, margen estimado y tipo."),
}
borrar_anteriores()
for table, (name, to_attr, desc) in SPECS.items():
    if ONLY and table not in ONLY:
        continue
    df = pd.read_csv(os.path.join(D, table + ".csv"), encoding="utf-8")
    for col in df.columns:
        if col.startswith("Fecha"):
            df[col] = pd.to_datetime(df[col]).astype("datetime64[ns]")
    cube = SuperCube(connection=c, name=name, description=desc)
    cube.add_table(name=table, data_frame=df, update_policy="replace", to_attribute=to_attr)
    cube.create(folder_id=FOLDER, force=True)
    r = c.put(f"{c.base_url}/api/objects/{cube.id}/certify", params={"type": 3, "certify": "true"})
    print("CUBE", name, cube.id, len(df), "certify", r.status_code)

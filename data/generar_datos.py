"""Genera el juego de datos financiero ficticio (v2) para el entorno Strategy de la demo Copiloto Financiero.
Nombres 100 % inventados, sin reutilizar los de otras demos (Oracle, SAP, Salesforce)."""
import csv, os, random, datetime as dt, math
random.seed(20261217)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "csv")
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.endswith(".csv"): os.remove(os.path.join(OUT, f))

def w(name, header, rows):
    with open(os.path.join(OUT, name + ".csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f); wr.writerow(header); wr.writerows(rows)
    print(f"{name}: {len(rows)} filas")

def months(a, b):
    d = a
    while d <= b:
        yield d; d = dt.date(d.year + d.month // 12, d.month % 12 + 1, 1)

MESES = list(months(dt.date(2024, 1, 1), dt.date(2026, 11, 1)))
SEASON = {1: .84, 2: .9, 3: 1.06, 4: .95, 5: 1.0, 6: 1.13, 7: .96, 8: .68, 9: 1.01, 10: 1.05, 11: 1.09, 12: 1.33}
UNIDADES = {"Defensa y Seguridad": (88, .175), "Tráfico Aéreo": (40, .145), "Transporte": (36, .095),
            "Tecnologías de la Información": (118, .082), "Espacio": (17, .115)}
PAISES = {  # país: (región, sociedad, peso)
    "España": ("España", "Corvalia Sistemas SAU", .40), "Portugal": ("Europa", "Corvalia Lusitânia Lda", .04),
    "Alemania": ("Europa", "Corvalia Deutschland GmbH", .07), "Italia": ("Europa", "Corvalia Italia Srl", .05),
    "Reino Unido": ("Europa", "Corvalia UK Ltd", .05), "Polonia": ("Europa", "Corvalia Deutschland GmbH", .03),
    "México": ("Latinoamérica", "Corvalia México SA de CV", .05), "Colombia": ("Latinoamérica", "Corvalia Andina SAS", .03),
    "Brasil": ("Latinoamérica", "Corvalia Brasil Ltda", .04), "Chile": ("Latinoamérica", "Corvalia Andina SAS", .02),
    "Arabia Saudí": ("Oriente Medio y Asia", "Corvalia Gulf LLC", .05), "Emiratos Árabes": ("Oriente Medio y Asia", "Corvalia Gulf LLC", .03),
    "Filipinas": ("Oriente Medio y Asia", "Corvalia Asia Pacific Pte", .02), "Estados Unidos": ("Norteamérica", "Corvalia North America Inc", .06),
}
NOMBRE_GRUPO = "Grupo Corvalia (sociedades ficticias de demostración)"

def story(u, pais, m):
    """Historias de negocio que la demo debe poder descubrir."""
    reg = PAISES[pais][0]; f = 1.0
    if u == "Defensa y Seguridad" and reg == "Europa": f *= 1 + 0.012 * max(0, (m.year - 2024) * 12 + m.month - 6)  # rearme europeo
    if u == "Transporte" and reg == "Latinoamérica" and m >= dt.date(2025, 9, 1): f *= 0.78                       # caída LatAm
    if u == "Tecnologías de la Información" and m == dt.date(2026, 10, 1): f *= 0.86                 # bache octubre
    if u == "Tráfico Aéreo" and reg == "Oriente Medio y Asia" and m.year == 2026: f *= 1.12
    if u == "Espacio" and m >= dt.date(2026, 4, 1): f *= 0.94
    return f

# 1) PyG mensual por unidad/país/sociedad -------------------------------------------------
pyg = []
for m in MESES:
    growth = 1 + 0.055 * ((m.year - 2024) * 12 + m.month) / 12
    q = (m.month - 1) // 3 + 1
    for u, (base, mg) in UNIDADES.items():
        for pais, (reg, soc, peso) in PAISES.items():
            bud = base * peso * SEASON[m.month] * growth
            real = bud * story(u, pais, m) * random.gauss(1, .045)
            fc = bud + (real - bud) * .75
            cv_b = bud * (1 - mg - .31); cv_r = real * (1 - mg - .31) * random.gauss(1, .025)
            if u == "Transporte" and m.year >= 2026: cv_r *= 1.055            # sobrecostes subcontratación
            if u == "Espacio" and m >= dt.date(2026, 4, 1): cv_r *= 1.04
            gp_b = bud * .235; gp_r = gp_b * random.gauss(1.012, .018)
            if u == "Tecnologías de la Información" and m.year == 2026: gp_r *= 1.025  # inflación salarial
            og_b = bud * .055; og_r = og_b * random.gauss(1.0, .05)
            am = bud * .028
            cart = base * peso * 28 * growth * random.gauss(1, .03) * (1.7 if u == "Defensa y Seguridad" else 1)
            contr = real * random.gauss(1.12, .22) * (1.35 if u == "Defensa y Seguridad" and reg == "Europa" and m.year >= 2025 else 1)
            pyg.append([m.isoformat(), m.year, m.month, f"{m.year}-T{q}", u, reg, pais, soc,
                        round(real, 4), round(bud, 4), round(fc, 4), round(cv_r, 4), round(cv_b, 4), round(gp_r, 4), round(gp_b, 4),
                        round(og_r, 4), round(og_b, 4), round(am, 4), round(cart, 3), round(max(contr, 0), 4)])
w("pyg_mensual", ["Fecha", "Año", "Mes", "Trimestre", "Unidad de negocio", "Región", "País", "Sociedad",
                  "Ingresos real", "Ingresos presupuesto", "Ingresos forecast", "Coste de ventas real", "Coste de ventas presupuesto",
                  "Gastos de personal real", "Gastos de personal presupuesto", "Otros gastos operativos real", "Otros gastos operativos presupuesto",
                  "Amortización real", "Cartera de pedidos", "Contratación del mes"], pyg)

# 2) Clientes -------------------------------------------------------------------------------
pref = ["Autoridad Portuaria", "Agencia Nacional", "Consorcio", "Servicio Federal", "Ministerio del Interior", "Operador Ferroviario",
        "Aeropuertos", "Banco", "Aseguradora", "Eléctrica", "Hospital Universitario", "Gobierno Regional", "Mando Conjunto", "Telecom",
        "Metro", "Autopistas", "Agencia Espacial", "Navegación Aérea", "Fuerza Aérea", "Armada", "Cuerpo de Guardacostas", "Aduanas"]
suf = ["Valdoria", "Sendaluz", "Pradera Alta", "Monteverde", "Aldaris", "Nortesol", "Brisamar", "Castellbruna", "Oriván", "Tierranova",
       "Velasur", "Altamira Bay", "Cumbrenor", "Riberalta", "Zafiria", "Lumenia", "Montesacro", "Estelaria", "Puertofrío", "Azurbelt",
       "Kestrel", "Halvard", "Nordwind", "Solvang", "Marisol del Este", "Arcadia Sur", "Quimbaya", "Tamarindo", "Al Waha", "Miravalle"]
SECTOR = {"Autoridad Portuaria": "Transporte", "Agencia Nacional": "Administración Pública", "Consorcio": "Infraestructuras",
          "Servicio Federal": "Administración Pública", "Ministerio del Interior": "Seguridad", "Operador Ferroviario": "Transporte",
          "Aeropuertos": "Transporte", "Banco": "Banca", "Aseguradora": "Seguros", "Eléctrica": "Energía", "Hospital Universitario": "Sanidad",
          "Gobierno Regional": "Administración Pública", "Mando Conjunto": "Defensa", "Telecom": "Telecomunicaciones", "Metro": "Transporte",
          "Autopistas": "Transporte", "Agencia Espacial": "Espacio", "Navegación Aérea": "Tráfico aéreo", "Fuerza Aérea": "Defensa",
          "Armada": "Defensa", "Cuerpo de Guardacostas": "Defensa", "Aduanas": "Seguridad"}
U_BY_SECTOR = {"Defensa": "Defensa y Seguridad", "Seguridad": "Defensa y Seguridad", "Tráfico aéreo": "Tráfico Aéreo", "Transporte": "Transporte",
               "Espacio": "Espacio"}
clientes, used, SUFIJO = [], set(), {}
paises = list(PAISES)
while len(clientes) < 140:
    p, s = random.choice(pref), random.choice(suf)
    if (p, s) in used: continue
    used.add((p, s))
    pais = random.choices(paises, weights=[v[2] for v in PAISES.values()])[0]
    sector = SECTOR[p]
    rating = random.choices(["AAA", "AA", "A", "BBB", "BB", "B"], weights=[5, 15, 30, 30, 14, 6])[0]
    if PAISES[pais][0] == "Latinoamérica" and random.random() < .4: rating = random.choice(["BB", "B"])
    SUFIJO[f"CLI-{1000 + len(clientes)}"] = s
    clientes.append([f"CLI-{1000 + len(clientes)}", f"{p} {s}", sector, pais, PAISES[pais][0], rating,
                     random.choice([5, 10, 20, 35, 50, 80]), random.choice([30, 60, 60, 90, 120]),
                     random.choice(["Estratégico", "Clave", "Desarrollo", "Transaccional"])])
w("clientes", ["Cliente ID", "Cliente", "Sector", "País", "Región", "Rating crediticio", "Límite de crédito", "Plazo de pago (días)", "Segmento"], clientes)
CLI = {c[0]: c for c in clientes}

def cands(u):
    if u == "Tecnologías de la Información":
        return [c for c in clientes if c[2] in ("Banca", "Seguros", "Energía", "Sanidad", "Administración Pública", "Telecomunicaciones", "Infraestructuras")]
    return [c for c in clientes if U_BY_SECTOR.get(c[2]) == u] or clientes

# 3) Proyectos + seguimiento mensual --------------------------------------------------------
nombres_g = ["Gestores"]
GESTORES = ["Irene Salcedo", "Tomás Arribas", "Noelia Cardenal", "Rubén Escartín", "Adriana Pizarro", "Óscar Benavent", "Celia Montoro",
            "Héctor Lozano", "Vera Quintanilla", "Gonzalo Sagasta", "Paula Echarri", "Íñigo Bermejo", "Nerea Valcárcel", "Samuel Oyarzun",
            "Claudia Rebollo", "Diego Albizu", "Inés Garaikoetxea", "Mateo Sanchís", "Lorena Ballester", "Álvaro Peñalver",
            "Sofía Urquiza", "Bruno Carrasco", "Alba Iturralde", "Marcos Villafañe", "Rocío Amezcua", "Felipe Arteaga",
            "Ainhoa Larrañaga", "Ricardo Seoane", "Beatriz Olivares", "Hugo Zamorano", "Teresa Calatrava", "Iván Rozas",
            "Patricia Lagos", "Emilio Barrachina", "Julia Ocaña", "Nicolás Escribano", "Carla Mediavilla", "Joaquín Ferreras",
            "Miriam Torrecilla", "Xavier Puigdomènech"]
TEMAS = {"Defensa y Seguridad": ["Sensor naval multibanda", "Mando y control de brigada", "Simulador de vuelo táctico", "Radar costero",
                                 "Guerra electrónica embarcada", "Ciberdefensa de red táctica", "Vigilancia de fronteras", "Comunicaciones satelitales tácticas"],
         "Tráfico Aéreo": ["Centro de control en ruta", "Torre remota", "Sistema de gestión de vuelos", "Ayudas a la navegación DVOR",
                           "Radar secundario modo S", "Sistema A-SMGCS"],
         "Transporte": ["Señalización CBTC", "Peaje free-flow", "Centro de control de tráfico urbano", "Billete sin contacto",
                        "Gestión de flotas de autobús", "Control de túneles"],
         "Tecnologías de la Información": ["Core asegurador en la nube", "Plataforma de pagos instantáneos", "Historia clínica digital",
                                                     "Migración SAP S/4", "Gemelo digital de red", "Sede electrónica", "Data platform analítica",
                                                     "Servicio gestionado de ciberseguridad", "Puesto de trabajo gestionado"],
         "Espacio": ["Segmento terreno de observación", "Estación de seguimiento", "Carga útil de comunicaciones", "Vigilancia espacial SST"]}
proyectos, seguim = [], []
for i in range(1, 421):
    u = random.choices(list(UNIDADES), weights=[30, 12, 15, 35, 8])[0]
    cand = [c for c in clientes if U_BY_SECTOR.get(c[2]) == u] or clientes
    if u == "Tecnologías de la Información": cand = [c for c in clientes if c[2] in ("Banca", "Seguros", "Energía", "Sanidad", "Administración Pública", "Telecomunicaciones", "Infraestructuras")]
    cli = random.choice(cand)
    tipo = random.choices(["Precio cerrado", "Tiempo y materiales", "Servicio gestionado"], weights=[55, 25, 20])[0]
    contr = round(random.lognormvariate(2.2, 0.9), 2)
    contr = min(contr, 160.0)
    mg_b = UNIDADES[u][1] + random.uniform(-.03, .06)
    ini = dt.date(2023, 6, 1) + dt.timedelta(days=random.randint(0, 1150))
    dur = random.randint(9, 48)
    fin = ini + dt.timedelta(days=dur * 30)
    corte = dt.date(2026, 11, 30)
    av = min(1.0, max(0.02, (corte - ini).days / max(1, (fin - ini).days))) * random.uniform(.85, 1.05)
    av = min(av, 1.0)
    reg = cli[4]
    drift = random.gauss(-.008, .025)
    if tipo == "Precio cerrado": drift -= .012
    if u == "Transporte" and reg == "Latinoamérica": drift -= .07
    if u == "Espacio" and random.random() < .25: drift -= .11
    if u == "Defensa y Seguridad" and reg == "Europa": drift += .015
    mg_p = mg_b + drift
    estado = "Cerrado" if av >= .999 and fin < corte else ("En riesgo" if mg_b - mg_p > .04 or mg_p < 0 else "En curso")
    if ini > corte: continue
    eac = contr * (1 - mg_p); ci = eac * av; fact = contr * av * random.uniform(.82, 1.04)
    hitos = random.randint(0, 3) if estado != "Cerrado" else 0
    if estado == "En riesgo": hitos += random.randint(1, 3)
    pid = f"PY-{26000 + i}"
    proyectos.append([pid, f"{random.choice(TEMAS[u])} {SUFIJO[cli[0]]}", cli[0], cli[1], u, cli[3], reg, random.choice(GESTORES), tipo,
                      ini.isoformat(), fin.isoformat(), estado, contr, round(fact, 3), round(ci, 3), round(eac, 3),
                      round(mg_p * 100, 1), round(mg_b * 100, 1), round(av * 100, 1), hitos,
                      random.choices(["Bajo", "Medio", "Alto"], weights=[5, 3, 2] if estado != "En riesgo" else [1, 3, 6])[0]])
    # seguimiento mensual: ingreso y coste reconocidos, margen acumulado
    mlist = [m for m in MESES if ini.replace(day=1) <= m <= min(fin, corte)]
    if not mlist: continue
    acc_i = acc_c = 0
    for k, m in enumerate(mlist):
        share = 1 / len(mlist) * random.uniform(.7, 1.3)
        ing = contr * av * share
        mg_t = mg_b + drift * (k + 1) / len(mlist)
        cost = ing * (1 - mg_t) * random.gauss(1, .03)
        acc_i += ing; acc_c += cost
        seguim.append([pid, m.isoformat(), m.year, m.month, u, reg, round(ing, 4), round(cost, 4),
                       round(acc_i, 3), round(acc_c, 3), round(100 * (1 - acc_c / acc_i), 2) if acc_i else 0,
                       random.randint(400, 9000) if u != "Espacio" else random.randint(800, 4000)])
w("proyectos", ["Proyecto ID", "Proyecto", "Cliente ID", "Cliente", "Unidad de negocio", "País", "Región", "Gestor", "Tipo de contrato",
                "Fecha inicio", "Fecha fin prevista", "Estado", "Importe contratado", "Facturado acumulado", "Coste incurrido",
                "Coste estimado total", "Margen previsto %", "Margen presupuestado %", "Avance %", "Hitos retrasados", "Nivel de riesgo"], proyectos)
w("seguimiento_proyectos", ["Proyecto ID", "Fecha", "Año", "Mes", "Unidad de negocio", "Región", "Ingreso reconocido", "Coste del mes",
                            "Ingreso acumulado", "Coste acumulado", "Margen acumulado %", "Horas imputadas"], seguim)

# 4) Cuentas por cobrar -------------------------------------------------------------------
corte = dt.date(2026, 11, 30)
cxc = []
for i in range(1, 4201):
    p = random.choice(proyectos)
    cli = CLI[p[2]]
    em = corte - dt.timedelta(days=int(random.expovariate(1 / 70)) + 1)
    ven = em + dt.timedelta(days=cli[7])
    dias = max(0, (corte - ven).days)
    if p[6] == "Oriente Medio y Asia": dias = int(dias * 1.6) + (25 if dias else 0)
    if cli[5] in ("BB", "B"): dias = int(dias * 1.4)
    tramo = "No vencido" if dias == 0 else "1-30" if dias <= 30 else "31-90" if dias <= 90 else "91-180" if dias <= 180 else ">180"
    est = "Pendiente" if dias < 45 else random.choices(["Reclamado", "En disputa", "Plan de pagos", "Pendiente"], weights=[4, 2, 1, 3])[0]
    cxc.append([f"FV-{2600000 + i}", cli[0], cli[1], p[0], p[4], cli[3], cli[4], PAISES[cli[3]][1], em.isoformat(), ven.isoformat(),
                round(random.lognormvariate(-1.6, 1.0), 4), dias, tramo, est])
w("cuentas_por_cobrar", ["Factura", "Cliente ID", "Cliente", "Proyecto ID", "Unidad de negocio", "País", "Región", "Sociedad",
                         "Fecha emisión", "Fecha vencimiento", "Importe", "Días vencido", "Tramo antigüedad", "Estado de cobro"], cxc)

# 5) Proveedores y cuentas por pagar --------------------------------------------------------
prov_n = ["Quarzo Ingeniería", "Fotónica Ebro", "Nubalia Cloud", "Ensambles Duero", "Talleres Alcotán", "Datavía Consultores", "Circuitos Basalto",
          "Logística Garbí", "Ciberluz Security", "Antenas Moncayo", "Software Tramuntana", "Servicios Albufera", "Electrónica Cierzo",
          "Mecatrónica Sil", "Tecnoservicios Guadiana", "Kinetik Robotics", "Optrel Systems", "Vantis Engineering", "Helix Microsystems",
          "Borealis Composites", "Sierra Data Labs", "Pacífico Telecom Services", "Andes Field Services", "Desert Falcon Contracting",
          "Lumen Licensing", "Orbitex Space Parts", "Marea Facility Services", "Teide Viajes Corporativos", "Atalaya Formación",
          "Granito Alquileres", "Cobalto Hardware", "Iris Talent Partners", "Faro Auditores", "Brío Marketing", "Nimbo Licencias SaaS",
          "Volta Energía Servicios", "Saeta Transportes Especiales", "Cristal Óptica Avanzada", "Mistral Subcontratación TI", "Arce Mantenimientos"]
CAT = ["Subcontratación técnica", "Hardware y componentes", "Licencias de software", "Servicios cloud", "Viajes", "Alquileres",
       "Consultoría externa", "Formación", "Logística", "Mantenimiento"]
proveedores = [[f"PRV-{500 + i}", n, random.choice(CAT), random.choice(paises), random.choice([30, 45, 60, 60, 90])] for i, n in enumerate(prov_n)]
w("proveedores", ["Proveedor ID", "Proveedor", "Categoría", "País", "Plazo de pago (días)"], proveedores)
cxp = []
for i in range(1, 3601):
    pr = random.choice(proveedores); p = random.choice(proyectos)
    em = corte - dt.timedelta(days=int(random.expovariate(1 / 55)) + 1)
    ven = em + dt.timedelta(days=pr[4]); dias = max(0, (corte - ven).days)
    cxp.append([f"FC-{880000 + i}", pr[0], pr[1], pr[2], p[0], p[4], PAISES[p[5]][1], em.isoformat(), ven.isoformat(),
                round(random.lognormvariate(-2.2, 1.0), 4), dias,
                "Pagada" if random.random() < .35 and dias == 0 else ("Vencida" if dias > 0 else "Pendiente")])
w("cuentas_por_pagar", ["Factura proveedor", "Proveedor ID", "Proveedor", "Categoría", "Proyecto ID", "Unidad de negocio", "Sociedad",
                        "Fecha emisión", "Fecha vencimiento", "Importe", "Días vencido", "Estado"], cxp)

# 6) Tesorería diaria por sociedad 2026 -----------------------------------------------------
SOCS = sorted({v[1] for v in PAISES.values()})
tes = []
for s in SOCS:
    peso = sum(v[2] for v in PAISES.values() if v[1] == s)
    saldo = 900 * peso + 15; linea = round(600 * peso + 20, 1)
    d = dt.date(2026, 1, 2)
    while d <= dt.date(2026, 12, 15):
        if d.weekday() < 5:
            c = (60 * peso + 1) * random.uniform(.3, 1.7) * (1.8 if d.day in (10, 25) else 1)
            p = (60 * peso + 1) * random.uniform(.3, 1.75) * (2.2 if d.day in (27, 28) else 1) * (1.5 if d.month in (6, 12) and d.day > 20 else 1)
            if "Gulf" in s and d.month >= 7: c *= .8
            if "Andina" in s and d.month >= 3: c *= .85
            objetivo = 900 * peso + 15
            if ("Andina" in s or "Gulf" in s) and d.month >= 6: objetivo = -0.08 * objetivo  # tensión de liquidez
            p = max(0.0, p + 0.07 * (saldo - objetivo))
            saldo += c - p
            disp = 0.0 if saldo > 0 else min(linea, -saldo + 5)
            tes.append([d.isoformat(), d.year, d.month, s, round(c, 3), round(p, 3), round(c - p, 3), round(saldo, 3), round(disp, 2), round(linea - disp, 2)])
        d += dt.timedelta(days=1)
w("tesoreria_diaria", ["Fecha", "Año", "Mes", "Sociedad", "Cobros", "Pagos", "Flujo neto", "Saldo de caja", "Línea de crédito dispuesta", "Línea de crédito disponible"], tes)

# 7) Gastos de estructura por centro de coste ------------------------------------------------
CECOS = []
for u in UNIDADES:
    for area in ["Dirección", "Ingeniería", "Operaciones", "Comercial", "Calidad"]:
        CECOS.append((f"CC-{len(CECOS) + 101}", f"{area} - {u.split(' -')[0]}", u))
for area in ["Finanzas corporativas", "Personas", "Sistemas internos", "Legal y cumplimiento", "Comunicación"]:
    CECOS.append((f"CC-{len(CECOS) + 101}", area, "Corporativo"))
CONC = {"Viajes y dietas": .12, "Licencias de software": .18, "Alquileres y suministros": .2, "Consultoría externa": .15,
        "Formación": .05, "Marketing y eventos": .06, "Servicios cloud": .14, "Mantenimiento de instalaciones": .1}
gastos = []
for m in MESES:
    for cc, nom, u in CECOS:
        base = random.uniform(.15, .6) if u != "Corporativo" else random.uniform(.4, 1.1)
        for con, sh in CONC.items():
            b = base * sh * (1 + .04 * (m.year - 2024))
            r = b * random.gauss(1, .08)
            if con == "Licencias de software" and u.startswith("Tecnolog") and m.year == 2026: r *= 1.28
            if con == "Viajes y dietas" and u == "Defensa y Seguridad" and m.year >= 2025: r *= 1.18
            if con == "Servicios cloud" and m >= dt.date(2026, 5, 1): r *= 1.15
            gastos.append([m.isoformat(), m.year, m.month, cc, nom, u, con, round(r, 4), round(b, 4)])
w("gastos_estructura", ["Fecha", "Año", "Mes", "Centro de coste ID", "Centro de coste", "Unidad de negocio", "Concepto", "Gasto real", "Gasto presupuesto"], gastos)

# 8) Plantilla y productividad --------------------------------------------------------------
plant = []
for m in MESES:
    for u, (base, _) in UNIDADES.items():
        for pais, (reg, soc, peso) in PAISES.items():
            hc = int(base * 95 * peso * (1 + .03 * (m.year - 2024)) * random.gauss(1, .02))
            if u == "Defensa y Seguridad" and reg == "Europa": hc = int(hc * (1 + .008 * ((m.year - 2024) * 12 + m.month)))
            util = random.gauss(.78, .03)
            if u == "Transporte" and reg == "Latinoamérica" and m >= dt.date(2025, 9, 1): util -= .12
            if u.startswith("Tecnolog") and m == dt.date(2026, 10, 1): util -= .06
            coste = hc * random.uniform(4.1, 4.6) / 1000 * (1.04 if m.year == 2026 else 1) * (.55 if reg == "Latinoamérica" else .7 if reg == "Oriente Medio y Asia" else 1)
            altas = max(0, int(hc * random.uniform(.005, .02))); bajas = max(0, int(hc * random.uniform(.004, .016) * (1.5 if u.startswith("Tecnolog") else 1)))
            plant.append([m.isoformat(), m.year, m.month, u, reg, pais, hc, altas, bajas, round(hc * 140 * util), round(hc * 140), round(util * 100, 1), round(coste, 4)])
w("plantilla", ["Fecha", "Año", "Mes", "Unidad de negocio", "Región", "País", "Plantilla (FTE)", "Altas", "Bajas", "Horas facturables",
                "Horas disponibles", "Utilización %", "Coste de personal"], plant)

# 9) Pipeline comercial ----------------------------------------------------------------------
ETAPAS = [("Cualificación", 10), ("Oferta en preparación", 25), ("Oferta presentada", 40), ("Short-list", 60), ("Negociación final", 80)]
pipe = []
for i in range(1, 901):
    u = random.choices(list(UNIDADES), weights=[30, 12, 15, 35, 8])[0]
    cli = random.choice(cands(u))
    et, prob = random.choice(ETAPAS)
    imp = round(min(random.lognormvariate(2.4, 1.0), 400), 2)
    if u == "Defensa y Seguridad" and cli[4] == "Europa": imp = round(imp * 1.8, 2)
    cierre = dt.date(2026, 12, 1) + dt.timedelta(days=random.randint(0, 540))
    pipe.append([f"OP-{70000 + i}", f"{random.choice(TEMAS[u])} {SUFIJO[cli[0]]}", cli[0], cli[1], u, cli[3], cli[4], random.choice(GESTORES),
                 et, prob, imp, round(imp * prob / 100, 3), cierre.isoformat(), f"{cierre.year}-T{(cierre.month - 1) // 3 + 1}",
                 round(random.uniform(.06, .24) * 100, 1), random.choice(["Nuevo cliente", "Ampliación", "Renovación"])])
w("pipeline_comercial", ["Oportunidad ID", "Oportunidad", "Cliente ID", "Cliente", "Unidad de negocio", "País", "Región", "Responsable",
                         "Etapa", "Probabilidad %", "Importe", "Importe ponderado", "Fecha cierre prevista", "Trimestre cierre",
                         "Margen estimado %", "Tipo"], pipe)
print("Grupo:", NOMBRE_GRUPO)



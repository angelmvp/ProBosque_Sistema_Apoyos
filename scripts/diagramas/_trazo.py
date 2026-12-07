"""Dibujo SVG del ciclo de vida. Lo ejecuta generar_diagramas.py con PROG definido; no se corre solo."""
import html
CFG = {
 "CC": ("capturando_carbono", "Capturando Carbono", "¿Cumple el mínimo del 70 %?"),
 "PS": ("plantaciones_sustentables", "Plantaciones Sustentables", "¿Plantó el 100 % del predio?"),
 "RHF": ("restauracion_hidrologico_forestal", "Restauración Hidrológico-Forestal", "¿Cumple el mínimo del 70 %?"),
}
CLAVE, NOMBRE, MINIMO = CFG[PROG]

E = lambda s: html.escape(s, quote=True)
MX, MW = 400, 360
MC = MX + MW / 2
RX, RW = 860, 290
FX, FW = 960, 190
LX, LW = 20, 300
H, GAP = 58, 46
VW = 1210

bg, fg = [], []
nodes, bands = {}, []
st = {"Y": 0, "prev": None}


def txt(x, y, s, cls, anchor="middle"):
    fg.append(f'<text class="{cls}" x="{x:.0f}" y="{y:.0f}" text-anchor="{anchor}">{E(s)}</text>')


def lines(cx, cy, ls, first="t"):
    n = len(ls)
    y = cy - (n - 1) * 8 + 4
    for i, s in enumerate(ls):
        txt(cx, y + i * 16, s, first if i == 0 else "s")


def box(id, x, y, w, h, ls, cls="st"):
    nodes[id] = (x, y, w, h)
    fg.append(f'<rect class="{cls}" x="{x:.0f}" y="{y:.0f}" width="{w}" height="{h}" rx="8"/>')
    lines(x + w / 2, y + h / 2, ls, "ft" if cls in ("fin", "ok") else "t")


def dia(id, cx, y, w, h, ls):
    nodes[id] = (cx - w / 2, y, w, h)
    pts = f"{cx},{y} {cx+w/2},{y+h/2} {cx},{y+h} {cx-w/2},{y+h/2}"
    fg.append(f'<polygon class="dc" points="{pts}"/>')
    lines(cx, y + h / 2, ls)


def arrow(pts, cls="ar"):
    d = "M" + " L".join(f"{x:.0f} {y:.0f}" for x, y in pts)
    fg.insert(0, f'<path class="{cls}" d="{d}" marker-end="url(#{"ah2" if "alt" in cls or "tr" in cls else "ah"})"/>')


def pill(x, y, s, anchor="start"):
    w = len(s) * 6.9 + 14
    x0 = x if anchor == "start" else x - w
    fg.append(f'<rect class="pl" x="{x0:.0f}" y="{y-10:.0f}" width="{w:.0f}" height="20" rx="10"/>')
    txt(x0 + w / 2, y + 4, s, "pt")


def cy(id):
    x, y, w, h = nodes[id]
    return y + h / 2


def R(id):
    x, y, w, h = nodes[id]
    return x + w


def B(id):
    x, y, w, h = nodes[id]
    return y + h


def band(name, hus):
    bands.append((name, hus, st["Y"]))
    st["Y"] += 46


def step(id, ls, state=None, lab=None, kind="box", h=None):
    Y = st["Y"]
    if kind == "dia":
        w, hh = 300, 92
    elif kind == "ok":
        w, hh = 220, 48
    else:
        w, hh = MW, h or (H if len(ls) < 3 else 70)
    if st["prev"]:
        y0 = B(st["prev"])
        arrow([(MC, y0), (MC, Y)])
        mid = (y0 + Y) / 2
        if state:
            pill(MC + 10, mid, state)
        if lab:
            txt(MC - 10, mid + 4, lab, "el", "end")
    if kind == "dia":
        dia(id, MC, Y, w, hh, ls)
    elif kind == "ok":
        box(id, MC - w / 2, Y, w, hh, ls, "ok")
    else:
        box(id, MX, Y, w, hh, ls)
    st["prev"] = id
    st["Y"] = Y + hh + GAP


def final(id, ref_y, ls):
    box(id, FX, ref_y - 24, FW, 48, ls, "fin")


def right_to_final(src, fid, label, ls, from_x=None):
    y = cy(src)
    final(fid, y, ls)
    x0 = from_x if from_x else R(src)
    arrow([(x0, y), (FX, y)], "ar")
    txt((x0 + FX) / 2, y - 8, label, "el")


# ---------------- Capturando Carbono ----------------
band("1 · Convocatoria y solicitud", "tramo común · HU-02 a HU-06")
step("n1", ["HU-03 · Publicar la convocatoria", "Dirección general · /admin/publicaciones"])
step("n2", ["HU-02 · Consultar convocatorias", f"Público · /programas/{CLAVE}"])
step("n3", ["HU-04 · Llenar la solicitud (501A y 502)", "Solicitante · /solicitudes/nueva"])
step("n4", ["HU-05 · Cargar documentos de identidad", "Solicitante · asistente de solicitud"], state="borrador")
step("n5", ["HU-06 · Propiedad, requisitos y envío", "Solicitante · …/confirmacion (acuse)"])

band("2 · Recepción y revisión técnica", "tramo común · HU-07 a HU-11")
step("n6", ["HU-07 · Recepción regional y folio", "Delegación regional · /recepcion"], state="enviada")
step("d1", ["¿Documentos completos?", "HU-08"], kind="dia", state="recibida")
step("n7", ["HU-09 · Visita técnica y diagnóstico", "Coord. técnico y técnico de campo · /visitas"], lab="sí")
step("n8", ["HU-10 · Polígono georreferenciado", "Técnico de campo · /poligonos"])
step("n9", ["HU-11 · Dictamen técnico", "Técnico dictaminador · /dictamenes"])

band("3 · Dictamen jurídico y selección", "tramo común · HU-12 a HU-16")
step("n10", ["HU-12 · Dictamen jurídico", "Unidad jurídica · /juridico"], state="dictaminada")
step("n11", ["HU-13 · Puntaje", "Dirección · /priorizacion"], state="factible")
step("n12", ["HU-14 · Priorización y lista de espera", "Dirección · /priorizacion"])
step("n13", ["HU-15 · Comité con votos y acta", "Dirección general · /comite"])
step("n14", ["HU-16 · Publicación de resultados", "Dirección · /resultados"], state="aprobada")

if PROG == "CC":
    band("4 · Contrato y apoyo", "tramo nuevo · HU-17, 18, 19 y 22")
    step("n15", ["HU-17 · Elaborar y liberar el contrato", "Dirección → Unidad jurídica · /contratos"])
    step("n16", ["HU-18 · Firma autógrafa y validación", "Solicitante → Delegación · …/contrato"], lab="contrato liberado")
    step("n17", ["HU-22 · Cálculo del apoyo y calendario", "Finanzas · /apoyos"], state="contratada")
    step("d2", ["¿Superficie mayor a 5 ha?", "regla de CC · HU-22"], kind="dia")

    band("5 · Cumplimiento", "tramo nuevo · HU-20, 21 y 25")
    step("n18", ["HU-20 · Informe final con evidencias", "Solicitante · …/contrato", "solo Capturando Carbono"], lab="no: un pago del 100 %")
    step("n19", ["HU-21 · Verificación en campo y minuta", "Delegación regional · /verificaciones"])
    step("d3", [MINIMO, "HU-21"], kind="dia")

    band("6 · Pago y cierre", "tramo nuevo · HU-23, 24, 26 y 35")
    step("n20", ["HU-23 · Solicitud de pago (última)", "Dirección · /pagos · condición verificación"], state="verificada", lab="sí")
    step("n21", ["HU-24 · Pago con cheque o depósito", "Finanzas · /pagos"])
    step("n22", ["HU-26 · Cierre del ejercicio", "Dirección general · /cierre"], state="pagada")
    step("ok", ["concluida", "estado final"], kind="ok")
else:
    band("4 · Contrato y primer pago", "tramo nuevo · HU-17, 18, 19, 22, 23 y 24")
    step("n15", ["HU-17 · Elaborar y liberar el contrato", "Dirección → Unidad jurídica · /contratos"])
    step("n16", ["HU-18 · Firma autógrafa y validación", "Solicitante → Delegación · …/contrato"], lab="contrato liberado")
    step("n17", ["HU-22 · Cálculo del apoyo y calendario", "Finanzas · /apoyos", "70 % al firmar · 30 % al verificar"], state="contratada")
    step("m1", ["HU-23 · Solicitud de pago (1.ª, 70 %)", "Dirección · /pagos · condición firma del contrato"])
    step("m2", ["HU-24 · Pago de la 1.ª ministración", "Finanzas · /pagos · cheque o depósito"])

    band("5 · Cumplimiento", "tramo nuevo · HU-21 y 25")
    step("n19", ["HU-21 · Verificación en campo y minuta", "Delegación regional · /verificaciones", "sin informe final (solo CC lo pide)"], state="contratada + pago parcial")
    step("d3", [MINIMO, "HU-21"], kind="dia")

    band("6 · Pago final y cierre", "tramo nuevo · HU-23, 24, 26 y 35")
    step("n20", ["HU-23 · Solicitud de pago (última, 30 %)", "Dirección · /pagos · condición verificación"], state="verificada", lab="sí")
    step("n21", ["HU-24 · Pago con cheque o depósito", "Finanzas · /pagos"])
    step("n22", ["HU-26 · Cierre del ejercicio", "Dirección general · /cierre"], state="pagada")
    step("ok", ["concluida", "estado final"], kind="ok")
TOTAL = st["Y"] - GAP + 30

# ---- ramas a la derecha ----
# HU-08 faltantes
y = cy("d1")
box("a1", RX, y - 35, RW, 70, ["HU-08 · Faltantes y plazo", "Solicitante subsana · /plazos"], "alt")
arrow([(MC + 150, y), (RX, y)])
txt((MC + 150 + RX) / 2, y - 8, "no", "el")
pill(RX, y - 47, "con_faltantes")
arrow([(900, B("a1")), (900, cy("n7")), (R("n7"), cy("n7"))], "ar alt")
txt(894, (B("a1") + cy("n7")) / 2 + 4, "subsana", "el", "end")
final("f1", cy("n7"), ["desechada", "plazo vencido"])
arrow([(1080, B("a1")), (1080, cy("n7") - 24)])
# dictámenes
right_to_final("n9", "f2", "no viable", ["no_procedente", "estado final"])
right_to_final("n10", "f3", "no factible", ["no_procedente", "estado final"])
# comité
y = cy("n13")
box("a2", RX, y - 27, RW, 54, ["lista_espera", "espera un lugar · insumo de HU-35"], "alt")
arrow([(R("n13"), y - 10), (RX, y - 10)], "ar alt")
txt((R("n13") + RX) / 2, y - 18, "sin presupuesto", "el")
final("f4", cy("n14"), ["no_aprobada", "estado final"])
arrow([(R("n13"), y + 14), (810, y + 14), (810, cy("n14")), (FX, cy("n14"))])
txt(820, cy("n14") - 8, "votación en contra", "el", "start")
# HU-17 observado (bucle a la izquierda)
y = cy("n15")
arrow([(MX, y + 12), (366, y + 12), (366, y - 12), (MX, y - 12)], "ar alt")
txt(358, y + 4, "observado: ajuste", "el", "end")
# HU-18 plazo vencido
right_to_final("n16", "f5", "plazo de firma vencido", ["baja", "libera el recurso → HU-35"])
if PROG == "CC":
    # >5 ha: 1a ministración
    y = cy("d2")
    box("p1", RX, y - 35, RW, 70, ["HU-23 → HU-24 · 1.ª ministración 70 %", "Dirección solicita · Finanzas paga", "/pagos · condición firma del contrato"])
    arrow([(MC + 150, y), (RX, y)])
    txt((MC + 150 + RX) / 2, y - 8, "sí", "el")
    arrow([(1005, B("p1")), (1005, cy("n18")), (R("n18"), cy("n18"))])
    pill(1013, (B("p1") + cy("n18")) / 2, "contratada + pago parcial")

# incumplimiento y sustitución
y = cy("d3")
box("a3", RX, y - 35, RW, 70, ["HU-25 · Incumplimiento con evidencia", "Unidad jurídica · /incumplimientos", "suspendida (puede volver) o baja"], "alt")
arrow([(MC + 150, y), (RX, y)], "ar alt")
txt((MC + 150 + RX) / 2, y - 8, "no", "el")
pill(RX, y - 47, "posible_incumplimiento")
by = B("a3") + 60
box("a4", RX, by, RW, 70, ["HU-35 · Sustitución con lista de espera", "Dirección general · /sustituciones", "toma la 1.ª de lista_espera"], "alt")
arrow([(1005, B("a3")), (1005, by)], "ar alt")
pill(1013, (B("a3") + by) / 2, "baja")
yy = cy("a4")
arrow([(RX + RW, yy), (1185, yy), (1185, cy("n15")), (R("n15"), cy("n15"))], "ar alt")
txt(1175, cy("n15") - 8, "la sustituta pasa a aprobada", "el", "end")
# nota de cierre
txt(RX, cy("n22") - 4, "Se bloquea con pagos pendientes o casos", "nt", "start")
txt(RX, cy("n22") + 12, "sin resolver (HU-26-CA-2)", "nt", "start")

# ---- carril izquierdo: transversales y CLABE ----
box("l1", LX, nodes["n2"][1] - 6, LW, 70, ["HU-01 · Acceso por rol y bitácora", "Todos los roles · /ingresar", "transversal"], "tr")
box("l2", LX, nodes["n4"][1] - 6, LW, 70, ["HU-28 · Consulta por folio", "Solicitante · /mi-resultado", "en cualquier momento"], "tr")
y = cy("n16")
box("l3", LX, y - 35, LW, 70, ["HU-19 · Registrar la CLABE", "Solicitante · …/datos-bancarios", "opcional"], "alt")
arrow([(MX, y), (LX + LW, y)], "ar alt")
arrow([(170, B("l3")), (170, B("l3") + 22), (352, B("l3") + 22), (352, cy("n21")), (MX, cy("n21"))], "ar alt")
txt(344, cy("n21") + 4, "habilita el pago por depósito", "el", "end")
if PROG != "CC":
    arrow([(352, cy("m2")), (MX, cy("m2"))], "ar alt")
    txt(344, cy("m2") + 4, "depósito", "el", "end")

# ---- bandas ----
for i, (name, hus, y0) in enumerate(bands):
    y1 = bands[i + 1][2] - 12 if i + 1 < len(bands) else TOTAL
    bg.append(f'<rect class="bd{i%2}" x="0" y="{y0-12}" width="{VW}" height="{y1-y0+12}"/>')
    bg.append(f'<text class="bh" x="20" y="{y0+16}">{E(name)}</text>')
    bg.append(f'<text class="bs" x="20" y="{y0+33}">{E(hus)}</text>')

svg = f'''<svg viewBox="0 -12 {VW} {TOTAL+12}" role="img" aria-label="Diagrama de flujo del ciclo de vida de una solicitud de {NOMBRE}, de la publicación de la convocatoria (HU-03) al estado concluida (HU-26), con las ramas de faltantes, dictámenes negativos, lista de espera, baja, incumplimiento y sustitución.">
<defs>
<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="mk"/></marker>
<marker id="ah2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" class="mk2"/></marker>
</defs>
{chr(10).join(bg)}
{chr(10).join(fg)}
</svg>'''


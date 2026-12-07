"""Página HTML del ciclo de vida. La ejecuta generar_diagramas.py con SVG, PROG, TRAZA y SALIDA definidos."""
import html
E = lambda s: html.escape(s, quote=True)
svg = SVG
NOMBRE = {"CC": "Capturando Carbono", "PS": "Plantaciones Sustentables", "RHF": "Restauración Hidrológico-Forestal"}[PROG]
CLAVE = {"CC": "capturando_carbono", "PS": "plantaciones_sustentables", "RHF": "restauracion_hidrologico_forestal"}[PROG]
LEAD = {
 "CC": "Ciclo de vida completo de una solicitud del programa, en 6 fases y 28 historias de usuario. Lo propio de CC: el informe final antes de la verificación (HU-20) y el pago según la superficie (hasta 5 ha, un pago del 100 %; más de 5 ha, 70 % al firmar y 30 % al verificar).",
 "PS": "Ciclo de vida completo de una solicitud del programa, en 6 fases y 27 historias de usuario. Lo propio de PS: no hay informe final; siempre son dos pagos (70 % al firmar y 30 % al verificar), y la verificación exige el 100 % de la superficie plantada. Tope de 50 ha. Montos y mínimos por confirmar con el área.",
 "RHF": "Ciclo de vida completo de una solicitud del programa, en 6 fases y 27 historias de usuario. Lo propio de RHF: no hay informe final; siempre son dos pagos (70 % al firmar y 30 % al verificar), y la verificación exige el 70 % de cumplimiento. Tope de 50 ha; la superficie mínima (0.25 o 0.5 ha), los montos y mínimos por confirmar con el área.",
}[PROG]

# HU, etapa, necesidad que cubre, rol, pantalla, camino
rows = [
    ("HU-01", "Acceso por rol y bitácora", "Que cada área vea solo lo suyo y quede registro de quién hizo qué", "Todos", "/ingresar", "Transversal"),
    ("HU-02", "Consultar convocatorias", "Que el público conozca el programa, sus requisitos y fechas", "Público", f"/programas/{CLAVE}", "Principal"),
    ("HU-03", "Publicar la convocatoria", "Abrir el ejercicio con presupuesto, cupos y tarifa", "Dirección general", "/admin/publicaciones", "Principal"),
    ("HU-04", "Llenar la solicitud", "Capturar los datos de la persona y del predio (FO-PB-501A y 502)", "Solicitante", "/solicitudes/nueva", "Principal"),
    ("HU-05", "Documentos de identidad", "Integrar la identificación al expediente", "Solicitante", "asistente de solicitud", "Principal"),
    ("HU-06", "Propiedad, requisitos y envío", "Acreditar la propiedad y enviar con acuse", "Solicitante", "/solicitudes/{id}/confirmacion", "Principal"),
    ("HU-07", "Recepción regional", "Recibir la solicitud, asignar folio y dar acuse", "Delegación regional", "/recepcion", "Principal"),
    ("HU-08", "Faltantes y plazo", "Pedir lo que falta con plazo; desechar si no llega", "Delegación regional, Solicitante", "/plazos", "Alterno"),
    ("HU-09", "Visita técnica", "Conocer el predio y diagnosticarlo", "Coordinador técnico, Técnico de campo", "/visitas", "Principal"),
    ("HU-10", "Polígono", "Georreferenciar la superficie a apoyar", "Técnico de campo", "/poligonos", "Principal"),
    ("HU-11", "Dictamen técnico", "Decidir la viabilidad técnica", "Técnico dictaminador", "/dictamenes", "Principal"),
    ("HU-12", "Dictamen jurídico", "Revisar la legalidad y si la persona tiene incumplimientos", "Unidad jurídica", "/juridico", "Principal"),
    ("HU-13", "Puntaje", "Calificar cada solicitud con los criterios de la convocatoria", "Dirección", "/priorizacion", "Principal"),
    ("HU-14", "Priorización", "Ordenar por puntaje dentro del presupuesto y formar la lista de espera", "Dirección", "/priorizacion", "Principal"),
    ("HU-15", "Comité", "Aprobar con votos y dejar acta", "Dirección general", "/comite", "Principal"),
    ("HU-16", "Publicación", "Dar a conocer los resultados", "Dirección", "/resultados", "Principal"),
    ("HU-17", "Contrato", "Formalizar el apoyo con revisión jurídica", "Dirección, Unidad jurídica", "/contratos", "Principal"),
    ("HU-18", "Firma", "Firma de la persona beneficiaria y su validación; baja si vence el plazo", "Solicitante, Delegación regional", "/solicitudes/{id}/contrato, /contratos/{id}", "Principal"),
    ("HU-19", "CLABE", "Habilitar el pago por depósito", "Solicitante", "/solicitudes/{id}/datos-bancarios", "Alterno"),
    ("HU-20", "Informe final (solo CC)", "Comprobar los trabajos con evidencias antes de verificar", "Solicitante", "/solicitudes/{id}/contrato", "Principal"),
    ("HU-21", "Verificación en campo", "Confirmar en campo el cumplimiento mínimo (70 %)", "Delegación regional", "/verificaciones", "Principal"),
    ("HU-22", "Cálculo y calendario", "Calcular el monto y las ministraciones (100 % o 70/30)", "Finanzas", "/apoyos", "Principal"),
    ("HU-23", "Solicitud de pago", "Pedir cada pago con su soporte completo", "Dirección", "/pagos", "Principal"),
    ("HU-24", "Pago", "Registrar el pago con cheque o depósito", "Finanzas", "/pagos", "Principal"),
    ("HU-25", "Incumplimientos", "Suspender o dar de baja con evidencia", "Unidad jurídica", "/incumplimientos", "Alterno"),
    ("HU-26", "Cierre del ejercicio", "Cerrar la convocatoria y consolidar sus resultados", "Dirección general", "/cierre", "Principal"),
    ("HU-28", "Consulta del resultado", "Que la persona solicitante siga su trámite por folio", "Solicitante", "/mi-resultado", "Transversal"),
    ("HU-35", "Sustitución", "Reasignar el recurso liberado a la lista de espera", "Dirección general", "/sustituciones", "Alterno"),
]
if PROG != "CC":
    rows = [r for r in rows if r[0] != "HU-20"]
    MIN = "100 % de la superficie plantada" if PROG == "PS" else "70 %"
    rows = [(a, b, c.replace("(70 %)", f"({MIN})").replace("(100 % o 70/30)", "(70 % al firmar y 30 % al verificar)"), d, e, f) for a, b, c, d, e, f in rows]
TZ = TRAZA["programas"][PROG]


def corto(t):
    t = (t or "").split(" para ")[0].strip()
    return t[:1].upper() + t[1:]


def nec_cell(hu):
    if hu == "HU-01":
        return '<span class="w0">Habilitador: sin necesidad numerada</span>'
    o = TZ["historias"][hu]
    if not o["necesidades"]:
        return f'<span class="warn">El backlog no la marca para {PROG}</span>'
    return "<br>".join(f'<b>{E(n["id"])}</b> · {E(corto(TZ["necesidades"][n["id"]]["texto"]))}' for n in o["necesidades"])


def mod_cell(hu):
    o = TZ["historias"][hu]
    if not o["necesidades"]:
        return E(o["modulo"])
    ok = all(n["coincide"] for n in o["necesidades"])
    ms = ", ".join(sorted({m for n in o["necesidades"] for m in n["modulos_matriz"]}))
    return f'{E(o["modulo"])} <span class="{"okm" if ok else "warn"}">{"coincide" if ok else "difiere"}</span><br><span class="w0">matriz: {E(ms)}</span>'


tr = "".join(
    f'<tr><td class="hu">{E(a)}</td><td>{E(b)}</td><td>{nec_cell(a)}</td><td>{mod_cell(a)}</td><td>{E(d)}</td><td><code>{E(e)}</code></td><td><span class="c {f.lower()}">{E(f)}</span></td></tr>'
    for a, b, c, d, e, f in rows)
sin_marca = [h for h, o in TZ["historias"].items() if h != "HU-01" and not o["necesidades"] and any(r[0] == h for r in rows)]
usadas = {n["id"] for h, o in TZ["historias"].items() if any(r[0] == h for r in rows) for n in o["necesidades"]}
fuera = "".join(f'<tr><td class="hu">{E(k)}</td><td>{E(corto(v["texto"]))}</td><td>{E(v["historias"] or "—")}</td><td>{E(v["estado"] or "")}</td></tr>'
                for k, v in sorted(TZ["necesidades"].items()) if k not in usadas)
dif = (f'<p class="lead"><b>Por confirmar con el equipo:</b> el backlog no marca para {PROG}: {", ".join(sin_marca)}. Están en el diagrama porque el sistema las aplica a los tres programas (ciclo de vida común); falta decidir si se marcan en el backlog o se documentan como transversales.</p>' if sin_marca else "")

page = f'''<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{NOMBRE} · ciclo de vida</title>
<meta name="claude:search" content="Diagrama de flujo del ciclo de vida de una solicitud del programa {NOMBRE}, de la convocatoria al cierre, con cajas, flechas, decisiones y las historias de usuario que cubren cada paso. Incluye las ramas alternas y una tabla de trazabilidad de historia a necesidad, rol y pantalla. Parecido a un diagrama de flujo de procesos o de estados.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
/* VOICE: sobrio, de expediente técnico; se proyecta en una demo.
   IDEA: la hoja de proceso que se pega en la pared de la oficina forestal.
   PICTURE: el diagrama completo, de arriba abajo, con las fases como franjas.
   COLOUR and TYPE: verde bosque dominante, ámbar para caminos alternos, rojo para finales negativos; Inter.
   LAYOUT: encabezado verde a todo lo ancho, leyenda, diagrama, tabla de trazabilidad. */
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#0c1410);--ink:light-dark(#14201a,#e4ece7);--mut:light-dark(#5a6a61,#9fb2a7);
--g:light-dark(#1d5a3c,#5fbf8a);--gfill:light-dark(#ffffff,#13221a);--band0:light-dark(#f3f7f4,#101b15);--band1:light-dark(#ffffff,#0c1410);
--alt:light-dark(#a35b00,#f0a948);--altfill:light-dark(#fff8ee,#2a1e0d);--red:light-dark(#a8322a,#ff8a7f);--redfill:light-dark(#fdf0ef,#2c1412);
--line:light-dark(#d5ded9,#26362d);--pill:light-dark(#e7f1eb,#173025)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}}
.band{{padding:clamp(24px,3.5vw,48px) max(5vw,16px)}}
header{{background:light-dark(#1d5a3c,#123a27);color:#fff}}
header h1{{font-size:clamp(30px,4vw,46px);line-height:1.05;margin:0 0 10px;text-wrap:balance;font-weight:700}}
header p{{margin:0;max-width:70ch;color:#d6e8dd}}
.wrap{{max-width:1240px;margin:0 auto}}
.legend{{display:flex;flex-wrap:wrap;gap:10px 22px;font-size:14px;color:var(--mut);margin-bottom:18px}}
.legend span{{display:inline-flex;align-items:center;gap:8px}}
.sw{{width:26px;height:16px;border-radius:4px;border:2px solid var(--g);background:var(--gfill)}}
.sw.a{{border-color:var(--alt);border-style:dashed;background:var(--altfill)}}
.sw.t{{border-color:var(--mut);border-style:dashed;background:transparent}}
.sw.f{{border-color:var(--red);background:var(--redfill);border-radius:9px}}
.sw.d{{transform:rotate(45deg) scale(.7);border-radius:2px}}
.sw.p{{border:0;background:var(--pill);border-radius:9px;font:11px ui-monospace,monospace;width:auto;padding:0 6px;color:var(--g);height:18px;line-height:18px}}
.scroll{{overflow-x:auto}}
.dg{{min-width:900px;max-width:1210px;margin:0 auto}}
.dg svg{{width:100%;height:auto;display:block}}
svg .st{{fill:var(--gfill);stroke:var(--g);stroke-width:2}}
svg .alt{{fill:var(--altfill);stroke:var(--alt);stroke-width:2;stroke-dasharray:6 4}}
svg .tr{{fill:none;stroke:var(--mut);stroke-width:1.5;stroke-dasharray:4 4}}
svg .fin{{fill:var(--redfill);stroke:var(--red);stroke-width:2}}
svg .ok{{fill:var(--g);stroke:var(--g)}}
svg .dc{{fill:var(--gfill);stroke:var(--g);stroke-width:2}}
svg .bd0{{fill:var(--band0)}} svg .bd1{{fill:var(--band1)}}
svg .bh{{fill:var(--g);font:700 14px Inter,sans-serif}}
svg .bs{{fill:var(--mut);font:500 12px Inter,sans-serif}}
svg .t{{fill:var(--ink);font:600 13.5px Inter,sans-serif}}
svg .s{{fill:var(--mut);font:400 11.5px Inter,sans-serif}}
svg .ft{{fill:var(--red);font:700 13px ui-monospace,Consolas,monospace}}
svg .ok+text.ft{{fill:#fff;font-size:15px}} svg .ok+text.ft+text.s{{fill:light-dark(#d6e8dd,#0c1410)}}
svg .el{{fill:var(--mut);font:italic 500 12px Inter,sans-serif}}
svg .nt{{fill:var(--mut);font:400 11.5px Inter,sans-serif}}
svg .pl{{fill:var(--pill)}}
svg .pt{{fill:var(--g);font:600 11px ui-monospace,Consolas,monospace}}
svg .ar{{fill:none;stroke:var(--ink);stroke-width:1.6}}
svg .ar.alt{{stroke:var(--alt);stroke-dasharray:5 4}}
svg .mk{{fill:var(--ink)}} svg .mk2{{fill:var(--alt)}}
h2{{font-size:26px;line-height:1.15;margin:0 0 6px}}
.lead{{color:var(--mut);margin:0 0 18px;max-width:75ch}}
table{{width:100%;border-collapse:collapse;font-size:14.5px}}
th{{text-align:left;font-weight:600;color:var(--mut);border-bottom:2px solid var(--line);padding:8px 10px}}
td{{border-bottom:1px solid var(--line);padding:8px 10px;vertical-align:top}}
td.hu{{font-weight:700;color:var(--g);white-space:nowrap}}
code{{font:12.5px ui-monospace,Consolas,monospace;overflow-wrap:anywhere}}
.c{{font-size:12.5px;font-weight:600;padding:2px 8px;border-radius:9px;white-space:nowrap;background:var(--pill);color:var(--g)}}
.c.alterno{{background:var(--altfill);color:var(--alt)}} .c.transversal{{background:transparent;color:var(--mut);border:1px dashed var(--mut)}}
.warn{{color:var(--alt);font-weight:600}}.okm{{color:var(--g);font-weight:600;font-size:12.5px}}.w0{{color:var(--mut);font-size:12.5px}}
.foot{{font-size:13.5px;color:var(--mut);max-width:80ch}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;color:var(--mut)}}.stack td:empty{{display:none}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>
<header class="band"><div class="wrap">
<h1>{NOMBRE}: de la convocatoria a <em>concluida</em></h1>
<p>{LEAD}</p>
</div></header>
<section class="band"><div class="wrap">
<div class="legend">
<span><i class="sw"></i>Paso del camino principal</span>
<span><i class="sw d"></i>Decisión</span>
<span><i class="sw a"></i>Camino alterno</span>
<span><i class="sw t"></i>Transversal</span>
<span><i class="sw f"></i>Estado final negativo</span>
<span><i class="sw p">estado</i>Estado de la solicitud al pasar</span>
</div>
<figure style="margin:0"><div class="scroll"><div class="dg">{svg}</div></div>
<figcaption class="foot" style="margin-top:12px">Cada caja dice la historia que lo cubre, el rol que lo hace y la pantalla donde se muestra. Las franjas 1 a 3 son el tramo común (HU-01 a HU-16); las 4 a 6, el tramo de la rama <code>3ProgramasCompletos</code>. La sustitución (HU-35) regresa al contrato (HU-17) con la persona que sigue en la lista de espera.</figcaption></figure>
</div></section>
<section class="band" style="background:var(--band0)"><div class="wrap">
<h2>Trazabilidad: historia, necesidad y pantalla</h2>
<p class="lead">Una fila por historia del diagrama. «Necesidad del programa» sale del backlog (<code>Backlog_PROBOSQUE_v5.xlsx</code>, columna «Necesidades de origen»), filtrada a {PROG}; «Módulo» compara el módulo de la historia en el backlog con los que la matriz de módulos (<code>PROBOSQUE_Modulos_Trazabilidad.xlsx</code>, hoja «Necesidades») asigna a esa necesidad.</p>{dif}
<table class="stack"><thead><tr><th>HU</th><th>Paso</th><th>Necesidad del programa</th><th>Módulo</th><th>Rol</th><th>Pantalla</th><th>Camino</th></tr></thead><tbody>{tr}</tbody></table>
<h2 style="margin-top:36px">Necesidades de {PROG} fuera de este ciclo</h2><p class="lead">Están en la matriz pero ninguna historia del diagrama las cubre: son las variantes por programa y las transversales que quedaron para después (plan, sección 7).</p><table class="stack"><thead><tr><th>Necesidad</th><th>Mecanismo</th><th>Historias del backlog</th><th>Estado en la matriz</th></tr></thead><tbody>{fuera}</tbody></table>
<p class="foot" style="margin-top:18px">Fuente: el backlog y la matriz de módulos (cortes al 2026-12-07), <code>docs/plan-flujos-completos-3.md</code> (secciones 2.1 a 2.3), <code>docs/3-programas-completos/</code> y las rutas de <code>frontend/src/app</code>, corte 2026-12-07. Montos, mínimos y calendarios marcados «por confirmar» en <code>docs/decisiones.md</code>.</p>
</div></section>
</body></html>'''
open(SALIDA, "w", encoding="utf-8").write(page)

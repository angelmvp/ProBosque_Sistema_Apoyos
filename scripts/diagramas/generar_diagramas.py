"""Regenera los diagramas de ciclo de vida de CC, PS y RHF (docs/diagramas/ciclo-de-vida-*.html).

NO ES PARTE DEL FLUJO NORMAL DEL EQUIPO. No lo corras por tu cuenta: los HTML de
docs/diagramas/ ya están con commit y son la referencia para la demo. Este script
solo se ejecuta cuando la persona a cargo de la sesión (o el modelo que la asiste,
con su autorización) decide regenerarlos, por ejemplo al confirmar un mínimo de
cumplimiento o un calendario de pagos. Las reglas dibujadas salen de
docs/plan-flujos-completos-3.md y la trazabilidad de scripts/diagramas/trazabilidad.json,
extraída a mano del backlog (Backlog_PROBOSQUE_v5.xlsx) y de la matriz de módulos
(PROBOSQUE_Modulos_Trazabilidad.xlsx). Si esas fuentes cambian, hay que actualizar
el JSON y las cajas de _trazo.py antes de regenerar; sin ese contexto el resultado
puede contradecir lo ya presentado.

Uso, desde la raíz del repo (solo Python estándar, sin Docker):
    python scripts/diagramas/generar_diagramas.py --confirmo-regenerar [CC PS RHF]

Después, revisa cada HTML en el navegador antes de hacer commit.
"""
import json
import runpy
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DOCS = AQUI.parent.parent / "docs" / "diagramas"
PROGRAMAS = ("CC", "PS", "RHF")
BANDERA = "--confirmo-regenerar"


def main(args):
    if BANDERA not in args:
        print(__doc__)
        print(f"No se generó nada. Para regenerar, agrega {BANDERA}.")
        return 1
    elegidos = [a.upper() for a in args if a != BANDERA] or list(PROGRAMAS)
    malos = [p for p in elegidos if p not in PROGRAMAS]
    if malos:
        print(f"Programa desconocido: {', '.join(malos)}. Usa CC, PS o RHF.")
        return 2
    traza = json.loads((AQUI / "trazabilidad.json").read_text(encoding="utf-8"))
    DOCS.mkdir(parents=True, exist_ok=True)
    for prog in elegidos:
        svg = runpy.run_path(str(AQUI / "_trazo.py"), init_globals={"PROG": prog})["svg"]
        salida = DOCS / f"ciclo-de-vida-{prog.lower()}.html"
        runpy.run_path(str(AQUI / "_pagina.py"),
                       init_globals={"SVG": svg, "PROG": prog, "TRAZA": traza, "SALIDA": str(salida)})
        print(f"{prog}: {salida.relative_to(AQUI.parent.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

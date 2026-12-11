"""Línea de órdenes:  python -m tradinglab <orden>

  demo            recorrido completo con la mejor fuente disponible (almacén > muestra real > sintéticos)
  demo-sintetica  recorrido con datos sintéticos deterministas (DEMOSTRACIÓN)
  inspeccionar F  esquema, contratos, primera/última vela, duplicados de un archivo
  importar C      importa (o reanuda) una carpeta de CSV/Parquet y genera cobertura.csv
  investigar      ciclo de investigación (hipótesis -> un cambio -> validación) sin tocar el periodo final
  evaluar-final   evaluación única del periodo bloqueado (pide --confirmo)
  descargar       intenta bajar la muestra pública de noviembre de 2026
  pruebas         ejecuta las pruebas automáticas
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

from .config import DIR_ENTRADA, DIR_SALIDAS


def _consola_segura():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(errors="replace")
        except Exception:
            pass


def main(argv=None) -> int:
    _consola_segura()
    ap = argparse.ArgumentParser(prog="tradinglab", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="orden")
    d = sub.add_parser("demo"); d.add_argument("--fuente", default="auto"); d.add_argument("--salida", default=None)
    sub.add_parser("demo-sintetica").add_argument("--salida", default=None)
    i = sub.add_parser("inspeccionar"); i.add_argument("archivo")
    im = sub.add_parser("importar"); im.add_argument("carpeta", nargs="?", default=str(DIR_ENTRADA))
    im.add_argument("--zona", default="UTC", help="zona horaria de archivos SIN zona (p. ej. America/Chicago)")
    inv = sub.add_parser("investigar"); inv.add_argument("--fuente", default="auto"); inv.add_argument("--estrategia", default=None)
    ev = sub.add_parser("evaluar-final"); ev.add_argument("--fuente", default="auto"); ev.add_argument("--confirmo", action="store_true")
    ev.add_argument("--estrategia", default=None)
    sub.add_parser("descargar")
    sub.add_parser("pruebas")
    a = ap.parse_args(argv)
    try:
        if a.orden in (None, "demo"):
            from .pipeline import recorrido
            r = recorrido(getattr(a, "fuente", "auto"), getattr(a, "salida", None))
            _final(r)
        elif a.orden == "demo-sintetica":
            from .pipeline import recorrido
            r = recorrido("sintetico", a.salida or DIR_SALIDAS / "demo_sintetica")
            _final(r)
        elif a.orden == "inspeccionar":
            from . import datos as D
            print(json.dumps(D.inspeccionar(D.leer_archivo(a.archivo), Path(a.archivo).name), ensure_ascii=False, indent=2))
        elif a.orden == "importar":
            from .importador import importar
            importar(a.carpeta, zona_si_ingenua=a.zona)
        elif a.orden == "investigar":
            from .investigacion import investigar_cli
            investigar_cli(a.fuente, a.estrategia)
        elif a.orden == "evaluar-final":
            from .investigacion import evaluar_final_cli
            evaluar_final_cli(a.fuente, a.confirmo, a.estrategia)
        elif a.orden == "descargar":
            from .descargador import descargar
            descargar()
        elif a.orden == "pruebas":
            import unittest
            raiz = Path(__file__).resolve().parent.parent
            suite = unittest.defaultTestLoader.discover(str(raiz / "tests"), top_level_dir=str(raiz))
            ok = unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
            return 0 if ok else 1
        return 0
    except Exception as e:
        if type(e).__name__ == "PeriodoBloqueado":
            print("\nAVISO: " + str(e))
            return 2
        DIR_SALIDAS.mkdir(parents=True, exist_ok=True)
        log = DIR_SALIDAS / "ultimo_error.log"
        log.write_text(traceback.format_exc(), encoding="utf-8")
        print("\nERROR: " + str(e))
        print(f"Detalle técnico guardado en: {log}")
        return 1


def _final(r):
    print("\n" + "=" * 70)
    print("TERMINADO")
    print(f"  Informe HTML:      {r['ruta_html']}")
    print(f"  Operaciones (CSV): {r['ruta_ops']}")
    print(f"  Fallos del espejo contable: {r['fallos_espejo']}")
    print("=" * 70)


if __name__ == "__main__":
    sys.exit(main())

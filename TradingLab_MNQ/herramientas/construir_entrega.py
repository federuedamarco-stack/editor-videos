"""Construye la entrega portátil:
  entregas/crear_tradinglab.py  -> generador autónomo con TODO el código fuente dentro
  entregas/TradingLab_MNQ.zip   -> proyecto listo para descomprimir en Windows (con datos de muestra y ejemplos)

Uso: python herramientas/construir_entrega.py
"""
from __future__ import annotations

import hashlib
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENTREGAS = RAIZ / "entregas"
TEXTO = [
    "INICIAR_WINDOWS.bat", "README.md", "ESTADO.md", "requirements.txt",
    "tradinglab/*.py", "tests/*.py", "herramientas/*.py",
    "datos/entrada/LEEME.txt", "datos/muestra/LEEME.txt",
]
BINARIOS = ["datos/muestra/*.parquet"]
EJEMPLOS = {  # resultados reales del último recorrido, para verlos sin instalar nada
    "salidas/informe.html": "ejemplos/informe_noviembre_2026.html",
    "salidas/operaciones.csv": "ejemplos/operaciones_noviembre_2026.csv",
    "salidas/investigacion/informe_investigacion.html": "ejemplos/informe_investigacion.html",
    "salidas/demo_sintetica/informe.html": "ejemplos/informe_DEMOSTRACION_sintetico.html",
}


def _lista(patrones):
    out = []
    for p in patrones:
        out += sorted(x for x in RAIZ.glob(p) if x.is_file() and "__pycache__" not in x.parts)
    return out


PLANTILLA = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""crear_tradinglab.py - generador AUTÓNOMO de TradingLab MNQ (versión {version}, {fecha}).

Contiene todo el código fuente del proyecto. Al ejecutarlo crea la carpeta
TradingLab_MNQ junto a este archivo (o en la ruta que pases como argumento)
sin descargar nada. Después: doble clic en TradingLab_MNQ\\INICIAR_WINDOWS.bat

  python crear_tradinglab.py                 -> crea ./TradingLab_MNQ
  python crear_tradinglab.py "D:\\Mis datos\\Lab" -> crea en esa carpeta
  python crear_tradinglab.py --forzar        -> sobrescribe los archivos de código si ya existen

Los datos de muestra (Parquet) no van dentro de este archivo: cópialos a
TradingLab_MNQ\\datos\\muestra\\ o la demo usará datos sintéticos (DEMOSTRACIÓN).
Huella del contenido: {huella}
"""
import sys
from pathlib import Path

ARCHIVOS = {archivos}


def main(argv):
    forzar = "--forzar" in argv
    args = [a for a in argv if not a.startswith("--")]
    destino = Path(args[0]) if args else Path(__file__).resolve().parent / "TradingLab_MNQ"
    if destino.exists() and any(destino.iterdir()) and not forzar:
        if (destino / "tradinglab").exists():
            print(f"Ya existe un proyecto en {{destino}}. Usa --forzar para sobrescribir el código (tus datos y salidas se conservan).")
            return 1
    for rel, contenido in ARCHIVOS.items():
        p = destino / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        nl = "\\r\\n" if rel.endswith(".bat") else "\\n"
        with open(p, "w", encoding="utf-8", newline=nl) as f:
            f.write(contenido)
    for d in ("datos/entrada", "datos/muestra", "salidas"):
        (destino / d).mkdir(parents=True, exist_ok=True)
    print(f"Proyecto creado en: {{destino}}  ({{len(ARCHIVOS)}} archivos)")
    print("Siguiente paso: doble clic en INICIAR_WINDOWS.bat (o: python -m tradinglab demo dentro de la carpeta)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
'''


def construir(log=print) -> dict:
    from tradinglab import __version__
    ENTREGAS.mkdir(exist_ok=True)
    textos = _lista(TEXTO)
    archivos = {}
    for p in textos:
        rel = p.relative_to(RAIZ).as_posix()
        archivos[rel] = p.read_text(encoding="utf-8")
    h = hashlib.sha256("".join(k + v for k, v in sorted(archivos.items())).encode()).hexdigest()[:16]
    cuerpo = "{\n" + "".join(f"    {k!r}: {v!r},\n" for k, v in archivos.items()) + "}"
    gen = PLANTILLA.format(version=__version__, fecha=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                           huella=h, archivos=cuerpo)
    ruta_gen = ENTREGAS / "crear_tradinglab.py"
    ruta_gen.write_text(gen, encoding="utf-8")
    compile(gen, str(ruta_gen), "exec")  # el generador debe ser Python válido
    ruta_zip = ENTREGAS / "TradingLab_MNQ.zip"
    tmp = ruta_zip.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, contenido in archivos.items():
            datos = contenido.replace("\n", "\r\n") if rel.endswith(".bat") else contenido
            z.writestr("TradingLab_MNQ/" + rel, datos.encode("utf-8"))
        for p in _lista(BINARIOS):
            z.write(p, "TradingLab_MNQ/" + p.relative_to(RAIZ).as_posix())
        for origen, destino in EJEMPLOS.items():
            if (RAIZ / origen).exists():
                z.write(RAIZ / origen, "TradingLab_MNQ/" + destino)
        for d in ("salidas/", "datos/entrada/", "experimentos/"):
            z.writestr("TradingLab_MNQ/" + d, b"")
        z.write(ruta_gen, "crear_tradinglab.py")
    tmp.replace(ruta_zip)
    with zipfile.ZipFile(ruta_zip) as z:
        nombres = z.namelist()
        assert z.testzip() is None, "ZIP corrupto"
    log(f"Generador: {ruta_gen} ({ruta_gen.stat().st_size // 1024} KB, {len(archivos)} archivos de texto, huella {h})")
    log(f"ZIP:       {ruta_zip} ({ruta_zip.stat().st_size // 1024} KB, {len(nombres)} entradas)")
    return {"zip": ruta_zip, "generador": ruta_gen, "entradas": nombres, "huella": h}


if __name__ == "__main__":
    sys.path.insert(0, str(RAIZ))
    construir()

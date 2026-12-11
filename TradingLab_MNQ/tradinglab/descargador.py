"""Descarga la muestra pública de MNQ 1m (si la red lo permite)."""
from __future__ import annotations

import urllib.request
from pathlib import Path

from .config import DIR_MUESTRA, URL_MUESTRA


def descargar(url: str = URL_MUESTRA, destino: Path | None = None, log=print) -> Path | None:
    destino = Path(destino or DIR_MUESTRA / url.rsplit("/", 1)[-1])
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists() and destino.stat().st_size > 0:
        log(f"Ya existe {destino}")
        return destino
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "TradingLab-MNQ/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            datos = r.read()
        if not datos.startswith(b"PAR1"):
            log("La descarga no es un Parquet válido; se descarta.")
            return None
        tmp = destino.with_suffix(".part")
        tmp.write_bytes(datos)
        tmp.replace(destino)
        log(f"Descargado {destino} ({len(datos)} bytes)")
        return destino
    except Exception as e:
        log(f"No se pudo descargar {url}: {e}. Se seguirá con los datos disponibles o sintéticos.")
        return None

"""Registro de experimentos y bloqueo del periodo final de evaluación.

Registro: experimentos/registro.jsonl, una línea por experimento (también los
descartados y fallidos), con huella de datos, versión del código, parámetros,
filtros, periodo y métricas. Nunca se borra ni se reescribe.

Bloqueo: experimentos/bloqueo_final.json. Para cada universo de datos
(instrumento + primera sesión) se congela, la primera vez, la fecha de inicio
del periodo final (último 20 % de las sesiones). La investigación y el
optimizador sólo reciben sesiones anteriores. Evaluar el periodo final exige
confirmación explícita y cada acceso queda anotado.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .config import DIR_EXPERIMENTOS, RAIZ

FRACCION_FINAL = 0.20
FRACCION_VALIDACION = 0.20


def version_codigo() -> str:
    h = hashlib.sha256()
    for p in sorted((RAIZ / "tradinglab").glob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()[:12]


def _ahora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dir(carpeta):
    return Path(carpeta) if carpeta else Path(globals()["DIR_EXPERIMENTOS"])


def registrar(entrada: dict, carpeta: Path | None = None) -> str:
    carpeta = _dir(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    e = {"cuando": _ahora(), "version_codigo": version_codigo(), **entrada}
    e["id"] = hashlib.sha1(json.dumps(e, sort_keys=True, default=str).encode()).hexdigest()[:10]
    with open(carpeta / "registro.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(e, ensure_ascii=False, default=str) + "\n")
    return e["id"]


def leer_registro(carpeta: Path | None = None) -> pd.DataFrame:
    p = _dir(carpeta) / "registro.jsonl"
    if not p.exists():
        return pd.DataFrame()
    filas = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    return pd.json_normalize(filas)


class PeriodoBloqueado(Exception):
    pass


class Particion:
    """Divide las sesiones en desarrollo / validación / final (bloqueado)."""

    def __init__(self, dias, universo: str, carpeta: Path | None = None):
        carpeta = _dir(carpeta)
        self.carpeta = carpeta
        self.universo = universo
        self._todos = list(dias)
        fechas = [d.fecha for d in self._todos]
        carpeta.mkdir(parents=True, exist_ok=True)
        self._ruta = carpeta / "bloqueo_final.json"
        est = json.loads(self._ruta.read_text(encoding="utf-8")) if self._ruta.exists() else {}
        if universo not in est:
            n = len(fechas)
            n_final = max(1, int(round(n * FRACCION_FINAL)))
            inicio = fechas[n - n_final] if n > 1 else fechas[-1] + pd.Timedelta(days=1)
            est[universo] = {"inicio_final": str(pd.Timestamp(inicio).date()), "creado": _ahora(),
                             "sesiones_al_crear": n, "accesos": []}
            self._ruta.write_text(json.dumps(est, ensure_ascii=False, indent=2), encoding="utf-8")
        self.estado = est[universo]
        self.inicio_final = pd.Timestamp(self.estado["inicio_final"])
        inv = [d for d in self._todos if d.fecha < self.inicio_final]
        n_val = max(1, int(round(len(inv) * FRACCION_VALIDACION / (1 - FRACCION_FINAL)))) if len(inv) > 2 else 0
        self.desarrollo = inv[:len(inv) - n_val]
        self.validacion = inv[len(inv) - n_val:]
        self._final = [d for d in self._todos if d.fecha >= self.inicio_final]

    @property
    def investigacion(self):
        """Todo lo que el optimizador puede mirar: desarrollo + validación."""
        return self.desarrollo + self.validacion

    def rangos(self) -> dict:
        f = lambda ds: f"{ds[0].fecha:%Y-%m-%d} .. {ds[-1].fecha:%Y-%m-%d} ({len(ds)} sesiones)" if ds else "vacío"
        return {"desarrollo": f(self.desarrollo), "validacion": f(self.validacion), "final_bloqueado": f(self._final),
                "accesos_al_final": len(self.estado["accesos"])}

    def final(self, confirmo: bool, motivo: str):
        if not confirmo:
            raise PeriodoBloqueado("El periodo final está bloqueado. Evalúalo una sola vez con: "
                                   "python -m tradinglab evaluar-final --confirmo")
        est = json.loads(self._ruta.read_text(encoding="utf-8"))
        est[self.universo]["accesos"].append({"cuando": _ahora(), "motivo": motivo})
        self._ruta.write_text(json.dumps(est, ensure_ascii=False, indent=2), encoding="utf-8")
        self.estado = est[self.universo]
        return self._final


def universo_de(info: dict, dias) -> str:
    return f"{info.get('instrumento', '?')}|{dias[0].fecha:%Y-%m-%d}" if dias else "vacío"

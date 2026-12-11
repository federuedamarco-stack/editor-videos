"""Simulador GENÉRICO de cuenta de evaluación (fondeo).

Reglas configurables (valores por defecto típicos de una cuenta de 50 000 USD):
 * objetivo de beneficio, pérdida diaria máxima (comprobada tras cada operación),
 * drawdown máximo dinámico sobre el máximo de cierre de día, que se congela al
   llegar al saldo inicial, mínimo de días operados y regla de consistencia.
No reproduce las condiciones de ninguna empresa concreta: ajusta ReglasFondeo a la tuya.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class ReglasFondeo:
    saldo: float = 50_000
    objetivo: float = 3_000
    perdida_diaria: float = 1_000
    drawdown: float = 2_000
    dias_minimos: int = 5
    consistencia: float = 0.5      # el mejor día no puede superar este % del beneficio al aprobar (0 = sin regla)
    dias_maximos: int = 60         # horizonte de la simulación


def _simular(dias_ops: list[np.ndarray], r: ReglasFondeo, contratos: int):
    saldo, pico, n_oper, mejor = r.saldo, r.saldo, 0, 0.0
    for k, ops in enumerate(dias_ops[: r.dias_maximos]):
        dia = 0.0
        for p in ops * contratos:
            dia += p
            if dia <= -r.perdida_diaria:
                return "suspende_perdida_diaria", k + 1
            limite = min(pico - r.drawdown, r.saldo)  # dinámico hasta congelarse en el saldo inicial
            if saldo + dia <= limite:
                return "suspende_drawdown", k + 1
        saldo += dia
        if len(ops):
            n_oper += 1
        mejor = max(mejor, dia)
        pico = max(pico, saldo)
        ben = saldo - r.saldo
        if ben >= r.objetivo and n_oper >= r.dias_minimos and (r.consistencia <= 0 or mejor <= r.consistencia * ben):
            return "aprueba", k + 1
    return "sin_terminar", min(len(dias_ops), r.dias_maximos)


def simular(ops: pd.DataFrame, fechas, reglas: ReglasFondeo | None = None, contratos=(1, 2, 3, 5, 10),
            caminos: int = 2000, semilla: int = 11) -> pd.DataFrame:
    """Remuestreo de días completos (con reemplazo), incluidos los días sin operaciones."""
    r = reglas or ReglasFondeo()
    por_dia = {pd.Timestamp(f): np.array([], dtype=float) for f in fechas}
    if len(ops):
        for f, g in ops.groupby("fecha_sesion"):
            por_dia[pd.Timestamp(f)] = g["pnl_neto"].to_numpy(float)
    bolsa = list(por_dia.values())
    if not bolsa:
        return pd.DataFrame()
    rng = np.random.RandomState(semilla)
    filas = []
    for c in contratos:
        res = []
        for _ in range(caminos):
            idx = rng.randint(0, len(bolsa), size=r.dias_maximos)
            res.append(_simular([bolsa[i] for i in idx], r, c))
        est = pd.Series([x[0] for x in res]).value_counts(normalize=True)
        dias_ok = [d for e, d in res if e == "aprueba"]
        hist = _simular(bolsa, r, c)
        filas.append({"contratos_MNQ": c, "prob_aprobar_%": 100 * est.get("aprueba", 0.0),
                      "prob_suspender_%": 100 * (est.get("suspende_drawdown", 0.0) + est.get("suspende_perdida_diaria", 0.0)),
                      "sin_terminar_%": 100 * est.get("sin_terminar", 0.0),
                      "dias_mediana_hasta_aprobar": float(np.median(dias_ok)) if dias_ok else np.nan,
                      "historico_en_orden": f"{hist[0]} (día {hist[1]})"})
    t = pd.DataFrame(filas)
    t.attrs["reglas"] = asdict(r)
    return t

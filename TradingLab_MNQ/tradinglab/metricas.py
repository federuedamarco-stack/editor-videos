"""Métricas de resultados."""
from __future__ import annotations

import numpy as np
import pandas as pd


def resumen(ops: pd.DataFrame, n_dias: int | None = None) -> dict:
    if ops is None or len(ops) == 0:
        return {"operaciones": 0, "pnl_neto": 0.0, "acierto_pct": 0.0, "factor_beneficio": 0.0, "expectativa": 0.0,
                "max_drawdown": 0.0, "media_ganadora": 0.0, "media_perdedora": 0.0, "max_perdidas_seguidas": 0,
                "dias_operados": 0, "ops_por_dia": 0.0, "ambiguas_pct": 0.0, "r_medio": 0.0, "sharpe_diario": 0.0,
                "fiabilidad": "sin operaciones"}
    p = ops["pnl_neto"].to_numpy(float)
    gan, per = p[p > 0], p[p <= 0]
    eq = np.cumsum(p)
    dd = float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max())
    rachas, act = 0, 0
    for x in p:
        act = act + 1 if x <= 0 else 0
        rachas = max(rachas, act)
    diario = ops.groupby("fecha_sesion")["pnl_neto"].sum()
    nd = n_dias or len(diario)
    serie = np.r_[diario.to_numpy(float), np.zeros(max(0, nd - len(diario)))]
    sharpe = float(serie.mean() / serie.std(ddof=1) * np.sqrt(252)) if len(serie) > 2 and serie.std(ddof=1) > 0 else 0.0
    n = len(p)
    return {
        "operaciones": n, "pnl_neto": float(p.sum()), "acierto_pct": 100.0 * len(gan) / n,
        "factor_beneficio": float(gan.sum() / -per.sum()) if per.sum() < 0 else float("inf"),
        "expectativa": float(p.mean()), "max_drawdown": dd,
        "media_ganadora": float(gan.mean()) if len(gan) else 0.0, "media_perdedora": float(per.mean()) if len(per) else 0.0,
        "max_perdidas_seguidas": int(rachas), "dias_operados": int(len(diario)),
        "ops_por_dia": n / max(nd, 1), "ambiguas_pct": 100.0 * float(ops["ambigua"].mean()),
        "r_medio": float(np.nanmean(ops["r_multiple"])), "sharpe_diario": sharpe,
        "fiabilidad": "NO fiable (<30 operaciones)" if n < 30 else "orientativa (30-100)" if n < 100 else "aceptable (>=100)",
    }


def curva(ops: pd.DataFrame) -> pd.DataFrame:
    if ops is None or len(ops) == 0:
        return pd.DataFrame(columns=["ts", "equity"])
    return pd.DataFrame({"ts": pd.to_datetime(ops["ts_salida"]), "equity": ops["pnl_neto"].cumsum().to_numpy()})

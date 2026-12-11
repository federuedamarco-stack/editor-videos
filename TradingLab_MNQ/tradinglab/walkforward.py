"""Walk-forward: optimizar en una ventana, operar la siguiente con lo elegido, avanzar.

Sólo recibe sesiones de investigación (nunca el periodo final bloqueado).
Como el motor no arrastra estado entre días, cada combinación se ejecuta una
vez sobre todas las sesiones y luego se recorta por ventanas: resultado
idéntico y mucho más rápido.
"""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

from . import estrategias as E
from . import metricas as M
from .motor import ejecutar

REJILLAS = {
    "pivotes": {"rr": [1.5, 2.0, 3.0], "izq": [2, 3]},
    "orb": {"minutos": [5, 15, 30], "rr": [1.0, 1.5, 2.0]},
    "ib_ruptura": {"mult": [0.5, 1.0, 1.5], "ib_max_atr": [0.5, 0.7, 1.0]},
    "vwap_retroceso": {"rr": [1.5, 2.0, 3.0], "estirado_atr": [0.08, 0.12, 0.2]},
    "ruptura_previo": {"rr": [1.0, 2.0, 3.0], "stop_atr": [0.1, 0.15, 0.25]},
    "falsa_ruptura": {"rr": [1.0, 2.0, 3.0], "exceso_ticks": [4, 8, 16]},
}


def combinaciones(nombre: str):
    rej = REJILLAS.get(nombre, {})
    claves = list(rej)
    for vals in itertools.product(*[rej[k] for k in claves]):
        p = dict(zip(claves, vals))
        if nombre == "pivotes":
            p["der"] = p["izq"]
        yield p


def ventanas(n: int):
    n_train = min(120, max(5, n // 2))
    n_test = min(40, max(2, n // 7))
    return n_train, n_test


def walkforward(nombre: str, dias, cfg=None, min_ops: int = 2):
    fechas = [d.fecha for d in dias]
    n = len(fechas)
    n_train, n_test = ventanas(n)
    if n < n_train + n_test:
        return pd.DataFrame(), pd.DataFrame(), {"texto": f"Pocas sesiones ({n}) para walk-forward."}
    cache = {}
    for p in combinaciones(nombre):
        clave = tuple(sorted(p.items()))
        ops = ejecutar(E.crear(nombre, **p), dias, cfg).operaciones
        cache[clave] = ops
    pliegues, oos = [], []
    for i in range(n_train, n, n_test):
        tr = set(fechas[i - n_train:i])
        te = set(fechas[i:i + n_test])
        mejor, mejor_val, mejor_tr = None, -np.inf, None
        for clave, ops in cache.items():
            sub = ops[ops["fecha_sesion"].isin(tr)] if len(ops) else ops
            if len(sub) < min_ops:
                continue
            val = sub["pnl_neto"].sum()
            if val > mejor_val:
                mejor, mejor_val, mejor_tr = clave, val, sub
        if mejor is None:
            pliegues.append({"desde_test": min(te), "hasta_test": max(te), "parametros": "ninguna combinación con operaciones",
                             "pnl_train": 0.0, "ops_test": 0, "pnl_test": 0.0})
            continue
        ops_te = cache[mejor]
        ops_te = ops_te[ops_te["fecha_sesion"].isin(te)]
        oos.append(ops_te.assign(pliegue=len(pliegues) + 1))
        pliegues.append({"desde_test": min(te), "hasta_test": max(te), "parametros": dict(mejor),
                         "pnl_train": float(mejor_val), "ops_train": int(len(mejor_tr)), "ops_test": int(len(ops_te)),
                         "pnl_test": float(ops_te["pnl_neto"].sum())})
    tabla = pd.DataFrame(pliegues)
    oos_df = pd.concat(oos, ignore_index=True) if oos else pd.DataFrame()
    m = M.resumen(oos_df)
    dias_tr = n_train * len(tabla)
    dias_te = sum(len(set(fechas[i:i + n_test])) for i in range(n_train, n, n_test))
    ef = (m["pnl_neto"] / max(dias_te, 1)) / (tabla["pnl_train"].sum() / max(dias_tr, 1)) if len(tabla) and tabla["pnl_train"].sum() > 0 else np.nan
    estables = tabla["parametros"].astype(str).nunique() if len(tabla) else 0
    res = {"pliegues": len(tabla), "train": n_train, "test": n_test, "pnl_oos": m["pnl_neto"], "ops_oos": m["operaciones"],
           "eficiencia": ef, "parametros_distintos": estables,
           "texto": (f"{len(tabla)} pliegues (entreno {n_train} sesiones, prueba {n_test}). Fuera de muestra: "
                     f"{m['operaciones']} operaciones, {m['pnl_neto']:.2f} USD. Eficiencia WF "
                     f"{'n/d' if ef != ef else f'{ef:.2f}'} (1 = rinde fuera igual que dentro). "
                     f"Parámetros elegidos distintos: {estables}.")}
    return tabla, oos_df, res

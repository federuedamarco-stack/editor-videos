"""Indicadores causales: cada valor en el índice k usa sólo velas 0..k.

Convención: una orden que se coloca para la vela k sólo puede usar valores
del índice k-1 (información cerrada antes de que abra k).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def agrupar_minutos(min_sesion: np.ndarray, n: int) -> np.ndarray:
    """Identificador de vela de n minutos (alineada al reloj) para cada vela de 1 minuto."""
    return (min_sesion // n).astype(np.int64)


def velas_n_minutos(h: np.ndarray, l: np.ndarray, min_sesion: np.ndarray, n: int):
    """Agrega a n minutos. Devuelve (alto, bajo, idx_conocida): idx_conocida es el
    índice de la vela de 1 minuto en cuyo CIERRE se sabe que la vela de n minutos
    terminó: su último minuto (si existe) o la primera vela del grupo siguiente.
    Un grupo que aún no ha terminado (final de los datos) se descarta."""
    g = agrupar_minutos(min_sesion, n)
    if len(g) == 0:
        return np.array([]), np.array([]), np.array([], dtype=int)
    cortes = np.flatnonzero(np.r_[True, g[1:] != g[:-1]])
    fin = np.r_[cortes[1:], len(g)] - 1
    alto = np.maximum.reduceat(h, cortes)
    bajo = np.minimum.reduceat(l, cortes)
    completo_reloj = (min_sesion[fin] % n) == (n - 1)
    conocida = np.where(completo_reloj, fin, fin + 1)
    validos = conocida < len(g)
    return alto[validos], bajo[validos], conocida[validos]


def pivotes(alto: np.ndarray, bajo: np.ndarray, izq: int, der: int):
    """Pivotes clásicos. Un máximo pivote en j exige alto[j] > los `izq` anteriores
    y >= los `der` posteriores. Sólo se CONFIRMA en j+der.
    Devuelve listas de (j_pivote, j_confirmacion, precio)."""
    n = len(alto)
    ph, pl = [], []
    for j in range(izq, n - der):
        a = alto[j]
        if a > alto[j - izq:j].max() and a >= alto[j + 1:j + der + 1].max():
            ph.append((j, j + der, float(a)))
        b = bajo[j]
        if b < bajo[j - izq:j].min() and b <= bajo[j + 1:j + der + 1].min():
            pl.append((j, j + der, float(b)))
    return ph, pl


def serie_ultimo_pivote(lista, idx_cierre: np.ndarray, n1m: int):
    """Para cada vela de 1 minuto k: precio del último pivote confirmado con
    información cerrada hasta k (inclusive) y su índice de confirmación."""
    val = np.full(n1m, np.nan)
    previo = np.full(n1m, np.nan)  # pivote anterior al último (para estructura HH/HL)
    ult, ant = np.nan, np.nan
    eventos = sorted((int(idx_cierre[jc]), p) for _, jc, p in lista)
    e = 0
    for k in range(n1m):
        while e < len(eventos) and eventos[e][0] <= k:
            ant, ult = ult, eventos[e][1]
            e += 1
        val[k], previo[k] = ult, ant
    return val, previo


def vwap(h, l, c, v, desde_mask: np.ndarray) -> np.ndarray:
    """VWAP acumulado desde la primera vela donde desde_mask es True (incluye la vela k)."""
    tp = (h + l + c) / 3.0
    w = np.where(desde_mask, v.astype(float), 0.0)
    w = np.where(np.cumsum(desde_mask) > 0, w, 0.0)
    num = np.cumsum(tp * w)
    den = np.cumsum(w)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(den > 0, num / den, np.nan)
    return out


def rango_ventana(h, l, min_sesion, desde: int, hasta: int):
    """Máximo/mínimo de la ventana [desde, hasta) en minutos de sesión.
    Devuelve (alto, bajo, idx_ultima_vela) o None si no hay velas."""
    m = (min_sesion >= desde) & (min_sesion < hasta)
    if not m.any():
        return None
    idx = np.flatnonzero(m)
    return float(h[idx].max()), float(l[idx].min()), int(idx[-1])


def atr_diario(rangos: pd.Series, n: int = 10) -> pd.Series:
    """Media de los n rangos RTH ANTERIORES (desplazada una sesión: sin anticipación)."""
    return rangos.rolling(n, min_periods=1).mean().shift(1)

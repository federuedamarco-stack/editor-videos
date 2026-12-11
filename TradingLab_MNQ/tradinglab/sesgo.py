"""Estudio del sesgo diario con velas diarias: ¿qué regla, conocida a la apertura,
acierta la dirección del día? Sirve para elegir la ÚNICA dirección en la que
operar 1-2 veces al día. Sin costes: es una medida de ventaja bruta."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import ZONA_MERCADO


def cargar_diario(ruta) -> pd.DataFrame:
    d = pd.read_parquet(ruta) if str(ruta).endswith(".parquet") else pd.read_csv(ruta)
    d["ts"] = pd.to_datetime(d["ts"], utc=True)
    d["fecha_sesion"] = (d["ts"].dt.tz_convert(ZONA_MERCADO).dt.tz_localize(None) + pd.Timedelta(hours=6)).dt.normalize()
    return d.sort_values("ts").reset_index(drop=True)


def reglas_direccion(d: pd.DataFrame) -> dict[str, pd.Series]:
    """Cada regla devuelve +1/-1/0 usando SÓLO datos de sesiones previas y la apertura del día."""
    c1, o1, h1, l1 = d["close"].shift(1), d["open"].shift(1), d["high"].shift(1), d["low"].shift(1)
    sma5 = d["close"].rolling(5).mean().shift(1)
    sma20 = d["close"].rolling(20).mean().shift(1)
    return {
        "continuar_dia_anterior": np.sign(c1 - o1),
        "invertir_dia_anterior": -np.sign(c1 - o1),
        "seguir_hueco_apertura": np.sign(d["open"] - c1),
        "cerrar_hueco_apertura": -np.sign(d["open"] - c1),
        "apertura_vs_mitad_ayer": np.sign(d["open"] - (h1 + l1) / 2),
        "cierre_ayer_vs_media5": np.sign(c1 - sma5),
        "cierre_ayer_vs_media20": np.sign(c1 - sma20),
        "cierre_ayer_en_tercio": np.sign(((c1 - l1) / (h1 - l1) - 0.5).where(((c1 - l1) / (h1 - l1) - 0.5).abs() > 1 / 6, 0)),
    }


def estudiar(d: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    mov = d["close"] - d["open"]
    dir_dia = np.sign(mov)
    mitad = len(d) // 2
    filas = []
    for nombre, s in reglas_direccion(d).items():
        m = (s != 0) & s.notna()
        acierto = (s[m] == dir_dia[m]).mean() * 100
        puntos = (s[m] * mov[m])
        a1 = (s[m][:mitad] == dir_dia[m][:mitad]).mean() * 100
        a2 = (s[m][mitad:] == dir_dia[m][mitad:]).mean() * 100
        n = int(m.sum())
        z = (acierto / 100 - 0.5) / np.sqrt(0.25 / max(n, 1))
        filas.append({"regla": nombre, "dias": n, "acierto_%": acierto, "puntos_medios_apertura_cierre": puntos.mean(),
                      "acierto_1a_mitad_%": a1, "acierto_2a_mitad_%": a2, "z_vs_azar": z,
                      "lectura": "posible ventaja estable" if abs(z) > 2 and (a1 - 50) * (a2 - 50) > 0 else "indistinguible del azar"})
    tabla = pd.DataFrame(filas).sort_values("acierto_%", ascending=False)
    hueco = d["open"] - d["close"].shift(1)
    grandes = d.loc[hueco.abs().nlargest(6).index, ["fecha_sesion", "open"]].assign(hueco=hueco)
    venc = grandes["fecha_sesion"].apply(_cerca_vencimiento)
    grandes["semana_de_vencimiento"] = venc
    info = {"sesiones": len(d), "desde": str(d["fecha_sesion"].iloc[0].date()), "hasta": str(d["fecha_sesion"].iloc[-1].date()),
            "dias_alcistas_%": float((dir_dia > 0).mean() * 100), "grandes_huecos": grandes}
    return tabla, info


def _cerca_vencimiento(f: pd.Timestamp) -> bool:
    """¿Está la fecha a menos de 8 días del tercer viernes de mar/jun/sep/dic?"""
    for mes in (3, 6, 9, 12):
        primero = pd.Timestamp(year=f.year, month=mes, day=1)
        tercer_viernes = primero + pd.Timedelta(days=(4 - primero.dayofweek) % 7 + 14)
        if abs((f - tercer_viernes).days) <= 8:
            return True
    return False


def consistencia_con_1m(diario: pd.DataFrame, df1m_prep: pd.DataFrame) -> pd.DataFrame:
    """Compara la vela diaria con la agregación de las velas de 1 minuto."""
    a = df1m_prep.groupby("fecha_sesion").agg(open_1m=("open", "first"), high_1m=("high", "max"), low_1m=("low", "min"),
                                              close_1m=("close", "last"), volume_1m=("volume", "sum")).reset_index()
    m = diario.merge(a, on="fecha_sesion")
    m["coincide"] = ((m["open"] == m["open_1m"]) & (m["high"] == m["high_1m"]) & (m["low"] == m["low_1m"])
                     & (m["close"] == m["close_1m"]) & (m["volume"] == m["volume_1m"]))
    return m[["fecha_sesion", "open", "open_1m", "close", "close_1m", "volume", "volume_1m", "coincide"]]

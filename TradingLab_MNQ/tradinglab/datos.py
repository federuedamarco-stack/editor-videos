"""Lectura, normalización, inspección y selección de contrato.

Formato interno (una fila por vela de 1 minuto y contrato):
    ts (UTC, inicio de la vela) | symbol | open | high | low | close | volume
Columnas derivadas por `preparar_sesiones`:
    ts_et | fecha_sesion | min_sesion (minutos desde las 18:00 ET) | rth
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import numpy as np
import pandas as pd

from .config import ZONA_MERCADO

ALIAS = {
    "ts": ["ts", "timestamp", "datetime", "date_time", "time", "ts_event", "fecha", "fecha_hora", "date"],
    "open": ["open", "o", "apertura", "first"],
    "high": ["high", "h", "maximo", "máximo", "max"],
    "low": ["low", "l", "minimo", "mínimo", "min"],
    "close": ["close", "c", "cierre", "last", "settle"],
    "volume": ["volume", "vol", "v", "volumen"],
    "symbol": ["symbol", "contract", "contrato", "instrument", "ticker", "raw_symbol", "simbolo", "símbolo"],
}
SIN_CONTRATO = "CONTINUO"
MESES_CME = "FGHJKMNQUVXZ"


class ErrorDatos(Exception):
    pass


# ---------------------------------------------------------------------------
# lectura
# ---------------------------------------------------------------------------
def _leer_crudo(ruta: Path) -> pd.DataFrame:
    suf = ruta.suffix.lower()
    if suf in (".parquet", ".pq") or ruta.name.endswith(".parquet_2"):
        try:
            return pd.read_parquet(ruta)
        except ImportError as e:  # sin pyarrow
            raise ErrorDatos("Para leer Parquet instala pyarrow (pip install pyarrow) o convierte el archivo a CSV.") from e
    if suf in (".csv", ".txt"):
        with open(ruta, "r", encoding="utf-8-sig", errors="replace") as f:
            cabecera = f.readline()
        sep = ";" if cabecera.count(";") > cabecera.count(",") else ","
        return pd.read_csv(ruta, sep=sep, encoding="utf-8-sig")
    raise ErrorDatos(f"Formato no soportado: {ruta.name} (usa .csv o .parquet)")


def normalizar(df: pd.DataFrame, zona_si_ingenua: str = "UTC", simbolo_defecto: str | None = None) -> pd.DataFrame:
    """Renombra columnas, convierte la hora a UTC y valida OHLC."""
    df = df.copy()
    if isinstance(df.index, pd.DatetimeIndex) and not any(c.lower() in ALIAS["ts"] for c in df.columns):
        df = df.reset_index().rename(columns={df.index.name or "index": "ts"})
    bajas = {c: c.strip().lower() for c in df.columns}
    df = df.rename(columns=bajas)
    # fecha y hora en columnas separadas
    if "ts" not in df.columns and {"date", "time"} <= set(df.columns):
        df["ts"] = df["date"].astype(str) + " " + df["time"].astype(str)
        df = df.drop(columns=["date", "time"])
    ren = {}
    for destino, alias in ALIAS.items():
        if destino in df.columns:
            continue
        for a in alias:
            if a in df.columns and a not in ren:
                ren[a] = destino
                break
    df = df.rename(columns=ren)
    faltan = [c for c in ("ts", "open", "high", "low", "close") if c not in df.columns]
    if faltan:
        raise ErrorDatos(f"Faltan columnas {faltan}. Columnas encontradas: {list(df.columns)}")
    ts = df["ts"]
    if pd.api.types.is_numeric_dtype(ts) and not pd.api.types.is_datetime64_any_dtype(ts):
        mx = float(ts.max())
        unidad = "ns" if mx > 1e17 else "us" if mx > 1e14 else "ms" if mx > 1e11 else "s"
        ts = pd.to_datetime(ts, unit=unidad, utc=True)
    else:
        if not pd.api.types.is_datetime64_any_dtype(ts):
            ts = pd.to_datetime(ts, utc=False)
        if getattr(ts.dt, "tz", None) is None:
            ts = ts.dt.tz_localize(zona_si_ingenua, ambiguous="infer", nonexistent="shift_forward")
        ts = ts.dt.tz_convert("UTC")
    df["ts"] = ts.astype("datetime64[ns, UTC]")
    if "volume" not in df.columns:
        df["volume"] = 0
    if "symbol" not in df.columns:
        df["symbol"] = simbolo_defecto or SIN_CONTRATO
    df["symbol"] = df["symbol"].astype(str)
    for c in ("open", "high", "low", "close"):
        df[c] = pd.to_numeric(df[c], errors="coerce").astype(float)
    df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0).astype("int64")
    df = df.dropna(subset=["open", "high", "low", "close"])
    cols = ["ts", "symbol", "open", "high", "low", "close", "volume"]
    extra = [c for c in ("trade_count",) if c in df.columns]
    return df[cols + extra].sort_values(["ts", "symbol"]).reset_index(drop=True)


def leer_archivo(ruta, zona_si_ingenua: str = "UTC") -> pd.DataFrame:
    ruta = Path(ruta)
    if not ruta.exists():
        raise ErrorDatos(f"No existe el archivo {ruta}")
    return normalizar(_leer_crudo(ruta), zona_si_ingenua=zona_si_ingenua)


def huella(df: pd.DataFrame) -> str:
    """Hash corto y estable del contenido (para registrar experimentos)."""
    h = hashlib.sha256()
    h.update(pd.util.hash_pandas_object(df[["ts", "symbol", "open", "high", "low", "close", "volume"]], index=False).values.tobytes())
    return h.hexdigest()[:16]


# ---------------------------------------------------------------------------
# sesiones
# ---------------------------------------------------------------------------
def preparar_sesiones(df: pd.DataFrame) -> pd.DataFrame:
    """Añade hora de Nueva York, día de sesión (Globex abre a las 18:00 ET) y RTH.

    Los cambios de horario (DST) se resuelven con la base de datos de zonas
    horarias: la apertura RTH es 13:30 UTC en verano y 14:30 UTC en invierno.
    """
    df = df.copy()
    et = df["ts"].dt.tz_convert(ZONA_MERCADO)
    df["ts_et"] = et
    minuto = et.dt.hour * 60 + et.dt.minute
    df["min_sesion"] = ((minuto - 18 * 60) % 1440).astype("int32")
    df["fecha_sesion"] = (et.dt.tz_localize(None) + pd.Timedelta(hours=6)).dt.normalize()
    # 09:30-16:00 ET -> minutos de sesión 930..1319
    df["rth"] = (df["min_sesion"] >= 930) & (df["min_sesion"] < 1320)
    return df


def _clave_vencimiento(sym: str):
    m = re.search(r"([FGHJKMNQUVXZ])(\d{1,2})$", sym.upper())
    if not m:
        return (9999, 99, sym)
    anio = int(m.group(2))
    anio = 2000 + anio if anio >= 10 else 2020 + anio  # 'H5' -> 2025 ; 'H25' -> 2025
    if len(m.group(2)) == 1 and anio < 2019:
        anio += 10
    return (anio, MESES_CME.index(m.group(1)), sym)


def seleccionar_contrato(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Elige UN contrato por día de sesión sin mirar el futuro.

    Regla documentada: para la sesión D se usa el contrato con MÁS VOLUMEN en
    la sesión anterior (D-1), dato ya conocido al abrir D. En la primera sesión
    se usa el vencimiento más próximo. Los contratos nunca se mezclan: precios
    y volúmenes del elegido se usan tal cual, y su identidad queda en 'symbol'.
    Devuelve (velas del contrato elegido, tabla de decisiones por día).
    """
    simbolos = sorted(df["symbol"].unique(), key=_clave_vencimiento)
    fechas = sorted(df["fecha_sesion"].unique())
    if len(simbolos) == 1:
        dec = pd.DataFrame({"fecha_sesion": fechas, "contrato": simbolos[0], "motivo": "único contrato en los datos", "cambio_contrato": False})
        return df.copy(), dec
    vol = df.groupby(["fecha_sesion", "symbol"])["volume"].sum().unstack(fill_value=0)
    filas, previo = [], None
    for i, f in enumerate(fechas):
        presentes = set(df.loc[df["fecha_sesion"] == f, "symbol"].unique())
        if i == 0:
            elegido = sorted(presentes, key=_clave_vencimiento)[0]
            motivo = "primera sesión: vencimiento más próximo"
        else:
            v_ant = vol.loc[fechas[i - 1]]
            candidatos = v_ant[v_ant.index.isin(presentes)]
            if candidatos.sum() > 0:
                elegido = candidatos.idxmax()
                motivo = f"más volumen en la sesión anterior ({int(candidatos.max())})"
            else:
                elegido = sorted(presentes, key=_clave_vencimiento)[0]
                motivo = "sin volumen previo: vencimiento más próximo"
        filas.append({"fecha_sesion": f, "contrato": elegido, "motivo": motivo,
                      "cambio_contrato": previo is not None and elegido != previo})
        previo = elegido
    dec = pd.DataFrame(filas)
    m = df.merge(dec[["fecha_sesion", "contrato"]], on="fecha_sesion")
    sel = m[m["symbol"] == m["contrato"]].drop(columns=["contrato"]).reset_index(drop=True)
    return sel, dec


# ---------------------------------------------------------------------------
# inspección
# ---------------------------------------------------------------------------
def inspeccionar(df: pd.DataFrame, nombre: str = "") -> dict:
    instr = "desconocido"
    m = re.search(r"\b(mnq|nq|mes|es)\b", nombre.lower().replace(".", " "))
    if m:
        instr = m.group(1).upper()
    dup_exactos = int(df.duplicated(["ts", "symbol"]).sum())
    por_ts = df.groupby("ts")["symbol"].nunique()
    minutos_multi = int((por_ts > 1).sum())
    d = df.sort_values("ts")
    dif = d.drop_duplicates("ts")["ts"].diff().dt.total_seconds().div(60)
    huecos = int((dif > 90).sum())
    return {
        "archivo": nombre,
        "instrumento": instr,
        "contratos": sorted(df["symbol"].unique().tolist(), key=_clave_vencimiento),
        "contrato_identificado": not (df["symbol"].nunique() == 1 and df["symbol"].iloc[0] == SIN_CONTRATO),
        "primera_vela_utc": str(d["ts"].iloc[0]),
        "ultima_vela_utc": str(d["ts"].iloc[-1]),
        "primera_vela_et": str(d["ts"].iloc[0].tz_convert(ZONA_MERCADO)),
        "ultima_vela_et": str(d["ts"].iloc[-1].tz_convert(ZONA_MERCADO)),
        "zona_horaria_origen": "UTC (marcas con zona en el archivo)" if str(df["ts"].dt.tz) == "UTC" else str(df["ts"].dt.tz),
        "filas": int(len(df)),
        "duplicados_exactos_ts_contrato": dup_exactos,
        "minutos_con_varios_vencimientos": minutos_multi,
        "huecos_mayores_90min": huecos,
        "ohlc_incoherentes": int(((df["high"] < df[["open", "close"]].max(axis=1)) | (df["low"] > df[["open", "close"]].min(axis=1))).sum()),
        "precios_fuera_de_tick": int(((df[["open", "high", "low", "close"]] / 0.25) % 1 != 0).any(axis=1).sum()),
        "huella": huella(df),
    }


# ---------------------------------------------------------------------------
# datos sintéticos deterministas (DEMOSTRACIÓN)
# ---------------------------------------------------------------------------
def generar_sinteticos(semilla: int = 7, inicio: str = "2025-02-17", fin: str = "2025-04-11") -> pd.DataFrame:
    """Genera velas de 1 minuto con dos vencimientos solapados (MNQH5/MNQM5),
    cambio de horario de marzo, huecos de apertura y días con tendencia.
    Siempre produce exactamente los mismos datos para la misma semilla."""
    rng = np.random.RandomState(semilla)
    dias = pd.bdate_range(inicio, fin)
    filas = []
    precio = 21000.0
    fin_h5 = pd.Timestamp("2025-03-21")
    roll_desde, roll_hasta = pd.Timestamp("2025-03-06"), fin_h5
    base_spread = 160.0
    for k, d in enumerate(dias):
        apertura_et = pd.Timestamp(d - pd.Timedelta(days=1)).replace(hour=18)
        n = 23 * 60
        mins = np.arange(n)
        et = pd.DatetimeIndex(apertura_et + pd.to_timedelta(mins, unit="m")).tz_localize(ZONA_MERCADO, ambiguous="NaT", nonexistent="NaT")
        valid = ~et.isna()
        # régimen diario: tendencia, rango o reversión
        reg = rng.choice(["tendencia", "rango", "reversion"], p=[0.4, 0.35, 0.25])
        deriva = rng.choice([-1, 1]) * rng.uniform(0.04, 0.12) if reg != "rango" else 0.0
        vol = np.where((mins >= 930) & (mins < 1320), 5.5, 2.2)
        vol = vol * np.where((mins >= 930) & (mins < 990), 1.6, 1.0)
        pasos = rng.standard_t(4, size=n) * vol * 0.55
        tendencia = np.where((mins >= 930) & (mins < 1320), deriva, deriva * 0.1)
        if reg == "reversion":
            tendencia = np.where(mins >= 1110, -2 * tendencia, tendencia)
        if k % 9 == 4:  # hueco de apertura
            precio += rng.choice([-1, 1]) * rng.uniform(60, 140)
        cierre = precio + np.cumsum(pasos + tendencia)
        apert = np.r_[precio, cierre[:-1]]
        rango = np.abs(rng.normal(0, vol * 0.6, size=n))
        alto = np.maximum(apert, cierre) + rango * rng.uniform(0.2, 1.0, size=n)
        bajo = np.minimum(apert, cierre) - rango * rng.uniform(0.2, 1.0, size=n)
        volumen = (rng.gamma(2.0, 400, size=n) * np.where((mins >= 930) & (mins < 1320), 4, 1)).astype(int) + 20
        precio = float(cierre[-1])
        sesion = pd.DataFrame({"ts": et[valid].tz_convert("UTC"), "open": apert[valid], "high": alto[valid],
                               "low": bajo[valid], "close": cierre[valid], "volume": volumen[valid]})
        # el contrato M5 es el principal tras el vencimiento; H5 hasta su roll
        if d <= roll_hasta:
            h5 = sesion.copy(); h5["symbol"] = "MNQH5"
            if d >= roll_desde:
                frac = min(1.0, (d - roll_desde).days / 6)
                h5["volume"] = (h5["volume"] * (1.2 - frac)).clip(lower=1).astype(int)
            filas.append(h5)
        if d >= roll_desde:
            m5 = sesion.copy(); m5["symbol"] = "MNQM5"
            for c in ("open", "high", "low", "close"):
                m5[c] = m5[c] + base_spread
            if d <= roll_hasta:
                frac = min(1.0, (d - roll_desde).days / 6)
                m5["volume"] = (m5["volume"] * (0.1 + frac)).clip(lower=1).astype(int)
            filas.append(m5)
    df = pd.concat(filas, ignore_index=True)
    for c in ("open", "high", "low", "close"):
        df[c] = (df[c] / 0.25).round() * 0.25
    df["high"] = df[["open", "high", "close"]].max(axis=1)
    df["low"] = df[["open", "low", "close"]].min(axis=1)
    return normalizar(df)

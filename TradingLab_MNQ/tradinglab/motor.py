"""Motor de ejecución único para todas las estrategias.

Recorre velas de 1 minuto. En cada vela, por este orden:
 1. gestiona la posición abierta (cierre por hora, hueco, stop, objetivo);
 2. activa las señales cuyo índice de activación es esta vela;
 3. intenta llenar la orden pendiente;
 4. si se llena, comprueba qué puede ocurrir en la MISMA vela de entrada.

Qué se puede deducir con velas de 1 minuto (sin ticks):
 * Si la entrada está entre la apertura y un nivel tocado, ese nivel se tocó
   DESPUÉS de entrar (el precio es continuo): el toque es seguro.
 * Si stop y objetivo se tocan en la misma vela, el orden es desconocido: se
   resuelve con la regla `ambiguedad` y la operación queda marcada.
 * Si la vela abre más allá del stop (hueco), se sale a la apertura.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd

from .config import Configuracion, minuto_sesion
from .indicadores import atr_diario


# ---------------------------------------------------------------------------
# estructuras
# ---------------------------------------------------------------------------
@dataclass
class Senal:
    idx_activa: int          # la orden está viva desde la APERTURA de esta vela
    lado: int                # +1 compra / -1 venta
    tipo: str                # 'stop' | 'limite' | 'mercado'
    precio: Optional[float]  # nivel de la orden (None a mercado)
    stop: float
    objetivo: float
    idx_expira: int          # última vela en la que puede llenarse
    motivo: str = ""
    info: dict = field(default_factory=dict)
    sid: str = ""            # identificador estable (fecha-índice-orden)


@dataclass
class DiaSesion:
    fecha: pd.Timestamp
    contrato: str
    cambio_contrato: bool
    ts: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    v: np.ndarray
    ms: np.ndarray           # minuto de sesión (0 = 18:00 ET)
    previo: Optional[dict]   # niveles de la sesión anterior DEL MISMO contrato
    atr: float               # media de rangos RTH previos

    @property
    def n(self) -> int:
        return len(self.o)


def construir_dias(df_prep_total: pd.DataFrame, decisiones: pd.DataFrame) -> list[DiaSesion]:
    """df_prep_total: todas las velas (todos los contratos) con columnas de sesión."""
    d = df_prep_total
    rth = d[d["rth"]]
    est = rth.groupby(["symbol", "fecha_sesion"]).agg(
        rth_open=("open", "first"), rth_high=("high", "max"), rth_low=("low", "min"),
        rth_close=("close", "last"), barras=("open", "size")).reset_index()
    ses = d.groupby(["symbol", "fecha_sesion"]).agg(ses_high=("high", "max"), ses_low=("low", "min"),
                                                     ses_close=("close", "last")).reset_index()
    est = est.merge(ses, on=["symbol", "fecha_sesion"], how="right").sort_values(["symbol", "fecha_sesion"])
    est["rango_rth"] = est["rth_high"] - est["rth_low"]
    est["atr"] = est.groupby("symbol")["rango_rth"].transform(lambda s: atr_diario(s))
    prev_cols = ["fecha_sesion", "rth_open", "rth_high", "rth_low", "rth_close", "ses_high", "ses_low", "ses_close"]
    est_prev = est.copy()
    for col in prev_cols:
        est_prev["prev_" + col] = est_prev.groupby("symbol")[col].shift(1)
    tabla = {(r.symbol, r.fecha_sesion): r for r in est_prev.itertuples(index=False)}
    dias = []
    grupos = {k: g for k, g in d.groupby(["symbol", "fecha_sesion"], sort=True)}
    for r in decisiones.itertuples(index=False):
        g = grupos.get((r.contrato, r.fecha_sesion))
        if g is None or len(g) == 0:
            continue
        info = tabla.get((r.contrato, r.fecha_sesion))
        previo = None
        if info is not None and not pd.isna(getattr(info, "prev_fecha_sesion")) and not pd.isna(getattr(info, "prev_rth_high")):
            previo = {k: getattr(info, "prev_" + k) for k in prev_cols}
        atr = float(info.atr) if info is not None and not pd.isna(info.atr) else float("nan")
        dias.append(DiaSesion(
            fecha=pd.Timestamp(r.fecha_sesion), contrato=r.contrato, cambio_contrato=bool(r.cambio_contrato),
            ts=g["ts"].dt.tz_convert(None).to_numpy(), o=g["open"].to_numpy(float), h=g["high"].to_numpy(float),
            l=g["low"].to_numpy(float), c=g["close"].to_numpy(float), v=g["volume"].to_numpy(float),
            ms=g["min_sesion"].to_numpy(np.int64), previo=previo, atr=atr))
    return dias


@dataclass
class Resultado:
    estrategia: str
    params: dict
    operaciones: pd.DataFrame
    ejecuciones: pd.DataFrame
    senales: pd.DataFrame


# ---------------------------------------------------------------------------
# motor
# ---------------------------------------------------------------------------
def _precio_llenado(s: Senal, o, h, l, tick, cst):
    """Devuelve (precio, forma) o (None, None). forma: 'apertura' | 'nivel'."""
    slip_stop = cst.slippage_ticks_stop * tick
    slip_lim = cst.slippage_ticks_limite * tick
    if s.tipo == "mercado":
        return o + s.lado * slip_stop, "apertura"
    if s.tipo == "stop":
        if s.lado > 0:
            if o >= s.precio:
                return o + slip_stop, "apertura"
            if h >= s.precio:
                return min(s.precio + slip_stop, h), "nivel"
        else:
            if o <= s.precio:
                return o - slip_stop, "apertura"
            if l <= s.precio:
                return max(s.precio - slip_stop, l), "nivel"
        return None, None
    if s.tipo == "limite":
        if s.lado > 0:
            if o <= s.precio:
                return o, "apertura"
            toca = l < s.precio if cst.limite_requiere_atravesar else l <= s.precio
            if toca:
                return s.precio + slip_lim, "nivel"
        else:
            if o >= s.precio:
                return o, "apertura"
            toca = h > s.precio if cst.limite_requiere_atravesar else h >= s.precio
            if toca:
                return s.precio - slip_lim, "nivel"
        return None, None
    raise ValueError(s.tipo)


def ejecutar(estrategia, dias: list[DiaSesion], cfg: Configuracion | None = None) -> Resultado:
    cfg = cfg or Configuracion()
    ins, cst, reg = cfg.instrumento, cfg.costes, cfg.reglas
    tick, vp, q = ins.tick, ins.valor_punto, reg.contratos
    slip = cst.slippage_ticks_stop * tick
    m_ult_entrada = minuto_sesion(reg.hora_ultima_entrada)
    m_salida = minuto_sesion(reg.hora_salida)
    ops, fills, log_s = [], [], []
    for dia in dias:
        senales = sorted(estrategia.senales(dia), key=lambda s: s.idx_activa)
        for k, s in enumerate(senales):
            if not s.sid:
                s.sid = f"{dia.fecha:%Y%m%d}-{s.idx_activa:04d}-{k}"
        por_idx: dict[int, list] = {}
        for s in senales:
            por_idx.setdefault(s.idx_activa, []).append(s)
        pos = None
        pendiente = None
        n_ops = 0
        dir_dia = 0

        def registrar(s, estado):
            log_s.append({"sid": s.sid, "fecha_sesion": dia.fecha, "lado": s.lado, "tipo": s.tipo, "precio": s.precio,
                          "stop": s.stop, "objetivo": s.objetivo, "idx_activa": s.idx_activa, "estado": estado, "motivo": s.motivo})

        def cerrar(i, precio, motivo, ambigua=False, forma_orden="mercado"):
            nonlocal pos
            p = pos
            precio = ins.redondear(min(max(precio, dia.l[i]), dia.h[i]))  # un llenado nunca sale del rango de la vela
            fills.append({"op_id": p["op_id"], "ts": dia.ts[i], "lado": -p["lado"], "cantidad": q, "precio": precio,
                          "comision": cst.comision_lado * q, "tipo": "salida", "orden": forma_orden,
                          "vela_open": dia.o[i], "vela_high": dia.h[i], "vela_low": dia.l[i], "vela_close": dia.c[i]})
            puntos = (precio - p["precio_entrada"]) * p["lado"]
            bruto = puntos * vp * q
            com = 2 * cst.comision_lado * q
            riesgo = abs(p["precio_entrada"] - p["stop"])
            hi = max(p["max"], dia.h[i]) if motivo != "tiempo" else p["max"]
            lo = min(p["min"], dia.l[i]) if motivo != "tiempo" else p["min"]
            mfe = (hi - p["precio_entrada"]) if p["lado"] > 0 else (p["precio_entrada"] - lo)
            mae = (p["precio_entrada"] - lo) if p["lado"] > 0 else (hi - p["precio_entrada"])
            ops.append({**{k: v for k, v in p.items() if k not in ("max", "min", "info")},
                        "ts_salida": dia.ts[i], "precio_salida": precio, "motivo_salida": motivo,
                        "puntos": puntos, "pnl_bruto": bruto, "comisiones": com, "pnl_neto": bruto - com,
                        "r_multiple": puntos / riesgo if riesgo > 0 else np.nan,
                        "ambigua": bool(p["ambigua"] or ambigua), "mfe_puntos": mfe, "mae_puntos": mae,
                        "barras": i - p["idx_entrada"] + 1, **{"f_" + k: v for k, v in p["info"].items()}})
            pos = None

        for i in range(dia.n):
            o, h, l = dia.o[i], dia.h[i], dia.l[i]
            cerrada = False
            # 1. gestionar posición
            if pos is not None:
                L = pos["lado"]
                if dia.ms[i] >= m_salida:
                    cerrar(i, o - L * slip, "tiempo"); cerrada = True
                else:
                    st, ob = pos["stop"], pos["objetivo"]
                    gap_stop = (o <= st) if L > 0 else (o >= st)
                    gap_obj = (o >= ob) if L > 0 else (o <= ob)
                    if gap_stop:
                        pos["gap"] = True
                        cerrar(i, o - L * slip, "stop_hueco", forma_orden="stop"); cerrada = True
                    elif gap_obj:
                        cerrar(i, o, "objetivo_hueco", forma_orden="limite"); cerrada = True
                    else:
                        t_st = (l <= st) if L > 0 else (h >= st)
                        if cst.limite_requiere_atravesar:
                            t_ob = (h > ob) if L > 0 else (l < ob)
                        else:
                            t_ob = (h >= ob) if L > 0 else (l <= ob)
                        if t_st and t_ob:
                            if reg.ambiguedad == "pesimista":
                                cerrar(i, max(st - slip, l) if L > 0 else min(st + slip, h), "stop", True, "stop")
                            else:
                                cerrar(i, ob, "objetivo", True, "limite")
                            cerrada = True
                        elif t_st:
                            cerrar(i, max(st - slip, l) if L > 0 else min(st + slip, h), "stop", forma_orden="stop"); cerrada = True
                        elif t_ob:
                            cerrar(i, ob, "objetivo", forma_orden="limite"); cerrada = True
                        else:
                            pos["max"] = max(pos["max"], h); pos["min"] = min(pos["min"], l)
            # 2. activar señales
            for s in por_idx.get(i, []):
                if pos is not None or cerrada:
                    registrar(s, "descartada_posicion_abierta")
                elif n_ops >= reg.max_operaciones_dia:
                    registrar(s, "descartada_limite_diario")
                elif reg.una_direccion and dir_dia and s.lado != dir_dia:
                    registrar(s, "descartada_direccion_del_dia")
                elif dia.ms[i] >= m_ult_entrada:
                    registrar(s, "descartada_fuera_de_hora")
                else:
                    if pendiente is not None:
                        registrar(pendiente, "sustituida")
                    pendiente = s
            # 3. expirar
            if pendiente is not None and (i > pendiente.idx_expira or dia.ms[i] >= m_ult_entrada):
                registrar(pendiente, "expirada"); pendiente = None
            # 4. llenar
            if pendiente is not None and pos is None and not cerrada:
                s = pendiente
                precio, forma = _precio_llenado(s, o, h, l, tick, cst)
                if precio is not None:
                    precio = ins.redondear(min(max(precio, l), h))  # nunca fuera del rango de la vela
                    pendiente = None
                    n_ops += 1
                    dir_dia = dir_dia or s.lado
                    registrar(s, "ejecutada")
                    op_id = f"{getattr(estrategia, 'nombre', 'est')}|{s.sid}"
                    fills.append({"op_id": op_id, "ts": dia.ts[i], "lado": s.lado, "cantidad": q, "precio": precio,
                                  "comision": cst.comision_lado * q, "tipo": "entrada", "orden": s.tipo,
                                  "vela_open": o, "vela_high": h, "vela_low": l, "vela_close": dia.c[i]})
                    pos = {"op_id": op_id, "sid": s.sid, "estrategia": getattr(estrategia, "nombre", "est"),
                           "fecha_sesion": dia.fecha, "contrato": dia.contrato, "lado": s.lado, "tipo_entrada": s.tipo,
                           "precio_orden": float("nan") if s.precio is None else float(s.precio), "ts_entrada": dia.ts[i], "idx_entrada": i, "precio_entrada": precio,
                           "stop": s.stop, "objetivo": s.objetivo, "motivo_entrada": s.motivo, "ambigua": False,
                           "gap": forma == "apertura" and s.tipo != "mercado", "max": h, "min": l, "info": dict(s.info),
                           "cambio_contrato": dia.cambio_contrato}
                    # 5. misma vela de entrada
                    L, st, ob = s.lado, s.stop, s.objetivo
                    t_st = (l <= st) if L > 0 else (h >= st)
                    t_ob = ((h > ob) if L > 0 else (l < ob)) if cst.limite_requiere_atravesar else ((h >= ob) if L > 0 else (l <= ob))
                    if forma == "apertura":
                        seguro_st, seguro_ob = False, False  # ambos posteriores a la entrada pero sin orden entre ellos
                        unico_seguro = True
                    elif s.tipo == "stop":   # se entró subiendo (compra) / bajando (venta): el objetivo vino después
                        seguro_st, seguro_ob, unico_seguro = False, True, False
                    else:                    # limitada: el stop vino después
                        seguro_st, seguro_ob, unico_seguro = True, False, False
                    pes = reg.ambiguedad == "pesimista"
                    salida_st = min(st - slip, precio) if L > 0 else max(st + slip, precio)
                    salida_st = max(salida_st, l) if L > 0 else min(salida_st, h)
                    if t_st and t_ob:
                        if pes:
                            cerrar(i, salida_st, "stop_misma_vela", True, "stop")
                        else:
                            cerrar(i, ob, "objetivo_misma_vela", True, "limite")
                    elif t_st and (seguro_st or unico_seguro or pes):
                        cerrar(i, salida_st, "stop_misma_vela", not (seguro_st or unico_seguro), "stop")
                    elif t_ob and (seguro_ob or unico_seguro or not pes):
                        cerrar(i, ob, "objetivo_misma_vela", not (seguro_ob or unico_seguro), "limite")
        if pos is not None:
            cerrar(dia.n - 1, dia.c[-1], "fin_de_datos_sesion")
        if pendiente is not None:
            registrar(pendiente, "expirada_fin_sesion")
        # señales nunca activadas (índice fuera del día)
    operaciones = pd.DataFrame(ops)
    if len(operaciones):
        operaciones.insert(0, "n", range(1, len(operaciones) + 1))
    return Resultado(getattr(estrategia, "nombre", "est"), dict(getattr(estrategia, "params", {})),
                     operaciones, pd.DataFrame(fills), pd.DataFrame(log_s))

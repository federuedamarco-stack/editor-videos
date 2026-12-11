"""Estrategias. Todas devuelven `Senal` y se ejecutan con el MISMO motor.

Regla de oro (verificada por las pruebas): una señal con idx_activa = k+1
sólo usa información de las velas 0..k del día y de sesiones anteriores.
"""
from __future__ import annotations

import math

import numpy as np

from .config import minuto_sesion
from .indicadores import pivotes, rango_ventana, serie_ultimo_pivote, velas_n_minutos, vwap
from .motor import DiaSesion, Senal

TICK = 0.25
M_RTH = minuto_sesion("09:30")  # 930
OPERADORES = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b,
              ">=": lambda a, b: a >= b, "==": lambda a, b: a == b, "!=": lambda a, b: a != b}


def r4(x):
    return round(round(x / TICK) * TICK, 10)


class Contexto:
    """Cálculos comunes y causales de un día (VWAP desde 09:30, etc.)."""

    def __init__(self, dia: DiaSesion):
        self.dia = dia
        self.vwap = vwap(dia.h, dia.l, dia.c, dia.v, dia.ms >= M_RTH)
        idx_rth = np.flatnonzero(dia.ms >= M_RTH)
        self.i_rth = int(idx_rth[0]) if len(idx_rth) else None
        atr = dia.atr
        if not (atr > 0):
            atr = float(np.nan)
        self.atr = atr

    def atr_o(self, defecto=150.0):
        return self.atr if self.atr == self.atr else defecto

    def caracteristicas(self, k: int, lado: int, riesgo: float) -> dict:
        d, a = self.dia, self.atr_o()
        f = {"hora_min": int(d.ms[k] - M_RTH), "dia_semana": int(d.fecha.dayofweek), "riesgo_atr": riesgo / a,
             "cambio_contrato": int(d.cambio_contrato)}
        vw = self.vwap[k]
        f["con_vwap"] = (1 if (d.c[k] - vw) * lado > 0 else -1) if vw == vw else 0
        f["dist_vwap_atr"] = ((d.c[k] - vw) * lado / a) if vw == vw else 0.0
        f["tendencia30_atr"] = (d.c[k] - d.c[max(0, k - 30)]) * lado / a
        if self.i_rth is not None and k >= self.i_rth:
            seg = slice(self.i_rth, k + 1)
            f["rango_rth_atr"] = (d.h[seg].max() - d.l[seg].min()) / a
        else:
            f["rango_rth_atr"] = 0.0
        p = d.previo
        if p:
            f["dir_ayer"] = int(math.copysign(1, (p["rth_close"] - p["rth_open"]) * lado)) if p["rth_close"] != p["rth_open"] else 0
            ap = d.o[self.i_rth] if self.i_rth is not None and k >= self.i_rth else d.c[k]
            f["hueco_atr"] = (ap - p["rth_close"]) * lado / a
            rango = max(p["rth_high"] - p["rth_low"], TICK)
            f["pos_vs_ayer"] = (d.c[k] - (p["rth_high"] + p["rth_low"]) / 2) * lado / rango
        else:
            f["dir_ayer"], f["hueco_atr"], f["pos_vs_ayer"] = 0, 0.0, 0.0
        return f


class Estrategia:
    nombre = "base"
    defaults: dict = {}
    descripcion = ""

    def __init__(self, filtros=None, **params):
        desconocidos = set(params) - set(self.defaults)
        if desconocidos:
            raise ValueError(f"{self.nombre}: parámetros desconocidos {desconocidos}")
        self.params = {**self.defaults, **params}
        self.filtros = list(filtros or [])  # [(caracteristica, operador, valor)] -> se CONSERVA la señal si se cumple

    def etiqueta(self) -> str:
        fl = "".join(f"[{a}{o}{v}]" for a, o, v in self.filtros)
        return self.nombre + fl

    def _generar(self, dia: DiaSesion, ctx: Contexto) -> list[Senal]:
        raise NotImplementedError

    def senales(self, dia: DiaSesion) -> list[Senal]:
        ctx = Contexto(dia)
        out = []
        if ctx.atr != ctx.atr:  # sin histórico previo (primera sesión): no se opera con valores inventados
            return out
        for s in self._generar(dia, ctx):
            k = s.idx_activa - 1
            if k < 0 or s.idx_activa >= dia.n:
                continue
            ref = s.precio if s.precio is not None else dia.c[k]
            s.info = {**ctx.caracteristicas(k, s.lado, abs(ref - s.stop)), **s.info}
            if all(OPERADORES[o](s.info.get(a, 0), v) for a, o, v in self.filtros):
                out.append(s)
        return out

    # utilidades
    def _ventana(self, dia, desde, hasta):
        a, b = minuto_sesion(desde), minuto_sesion(hasta)
        return np.flatnonzero((dia.ms >= a) & (dia.ms < b))

    def _idx_hasta(self, dia, hasta):
        idx = np.flatnonzero(dia.ms < minuto_sesion(hasta))
        return int(idx[-1]) if len(idx) else -1


# ---------------------------------------------------------------------------
class Pivotes(Estrategia):
    """ESTRATEGIA ORIGINAL. Estructura de pivotes en velas de `tf` minutos.
    Máximos y mínimos crecientes -> compra stop 1 tick sobre el último máximo
    pivote; stop 1 tick bajo el último mínimo pivote; objetivo rr x riesgo.
    Espejo para ventas. Pivote confirmado sólo `der` velas después."""
    nombre = "pivotes"
    descripcion = "Ruptura del último pivote a favor de la estructura (HH/HL o LH/LL) en velas de 5 min"
    defaults = {"tf": 5, "izq": 2, "der": 2, "rr": 2.0, "desde": "09:45", "hasta": "12:30",
                "riesgo_min": 8.0, "riesgo_max": 80.0}

    def _generar(self, dia, ctx):
        p = self.params
        alto, bajo, fin = velas_n_minutos(dia.h, dia.l, dia.ms, p["tf"])
        ph, pl = pivotes(alto, bajo, p["izq"], p["der"])
        uph, pph = serie_ultimo_pivote(ph, fin, dia.n)
        upl, ppl = serie_ultimo_pivote(pl, fin, dia.n)
        eventos = sorted({int(fin[jc]) for _, jc, _ in ph + pl})
        ventana = set(self._ventana(dia, p["desde"], p["hasta"]).tolist())
        i_fin = self._idx_hasta(dia, p["hasta"])
        out = []
        for k in eventos:
            if k not in ventana or k + 1 >= dia.n:
                continue
            if any(math.isnan(x) for x in (uph[k], pph[k], upl[k], ppl[k])):
                continue
            alcista = uph[k] > pph[k] and upl[k] > ppl[k]
            bajista = uph[k] < pph[k] and upl[k] < ppl[k]
            if alcista and dia.c[k] < uph[k]:
                ent, st = r4(uph[k] + TICK), r4(upl[k] - TICK)
                lado = 1
            elif bajista and dia.c[k] > upl[k]:
                ent, st = r4(upl[k] - TICK), r4(uph[k] + TICK)
                lado = -1
            else:
                continue
            riesgo = abs(ent - st)
            if not (p["riesgo_min"] <= riesgo <= p["riesgo_max"]):
                continue
            out.append(Senal(k + 1, lado, "stop", ent, st, r4(ent + lado * p["rr"] * riesgo), i_fin,
                             "estructura alcista" if lado > 0 else "estructura bajista"))
        return out


class ORB(Estrategia):
    """Rango de apertura: primer cierre de 1 min fuera del rango 09:30-09:30+min.
    Entrada a mercado en la vela siguiente, stop en el lado opuesto o en la mitad."""
    nombre = "orb"
    descripcion = "Ruptura del rango de apertura (cierre de 1 min fuera), stop en mitad del rango"
    defaults = {"minutos": 15, "rr": 1.5, "stop": "mitad", "hasta": "11:30", "rango_max_atr": 0.6}

    def _generar(self, dia, ctx):
        p = self.params
        ini = M_RTH
        r = rango_ventana(dia.h, dia.l, dia.ms, ini, ini + p["minutos"])
        if r is None:
            return []
        hi, lo, i0 = r
        if (hi - lo) > p["rango_max_atr"] * ctx.atr_o():
            return []
        i_fin = self._idx_hasta(dia, p["hasta"])
        for k in range(i0 + 1, i_fin):
            lado = 1 if dia.c[k] > hi else -1 if dia.c[k] < lo else 0
            if lado:
                st = r4((hi + lo) / 2) if p["stop"] == "mitad" else (lo - TICK if lado > 0 else hi + TICK)
                riesgo = abs(dia.c[k] - st)
                if riesgo <= 0:
                    return []
                return [Senal(k + 1, lado, "mercado", None, r4(st), r4(dia.c[k] + lado * p["rr"] * riesgo), k + 1,
                              f"cierre fuera del rango {p['minutos']}m")]
        return []


class IBRuptura(Estrategia):
    """Initial balance (09:30-10:30). Primer cierre fuera del IB -> entrada a mercado.
    Stop en la mitad del IB, objetivo = mult x rango del IB."""
    nombre = "ib_ruptura"
    descripcion = "Ruptura del initial balance (09:30-10:30) con stop en la mitad del IB"
    defaults = {"mult": 1.0, "hasta": "13:30", "ib_max_atr": 0.7, "ib_min_atr": 0.15}

    def _generar(self, dia, ctx):
        p = self.params
        r = rango_ventana(dia.h, dia.l, dia.ms, M_RTH, M_RTH + 60)
        if r is None:
            return []
        hi, lo, i0 = r
        ib = hi - lo
        a = ctx.atr_o()
        if not (p["ib_min_atr"] * a <= ib <= p["ib_max_atr"] * a):
            return []
        i_fin = self._idx_hasta(dia, p["hasta"])
        for k in range(i0 + 1, i_fin):
            lado = 1 if dia.c[k] > hi else -1 if dia.c[k] < lo else 0
            if lado:
                st = r4((hi + lo) / 2)
                ref = hi if lado > 0 else lo
                return [Senal(k + 1, lado, "mercado", None, st, r4(ref + lado * p["mult"] * ib), k + 1, "ruptura IB",
                              {"ib_atr": ib / a})]
        return []


class VWAPRetroceso(Estrategia):
    """Tendencia respecto al VWAP. A la hora `decision` se fija la dirección del día
    (precio sobre/bajo VWAP y VWAP con pendiente a favor). Después se compra
    (vende) con limitada en el VWAP + desplazamiento cuando el precio está estirado."""
    nombre = "vwap_retroceso"
    descripcion = "Dirección del día por VWAP a las 10:00; entrada limitada en retroceso al VWAP"
    defaults = {"decision": "10:00", "hasta": "14:00", "estirado_atr": 0.12, "despl_ticks": 4,
                "stop_atr": 0.12, "rr": 2.0, "cada": 5, "vida": 30}

    def _generar(self, dia, ctx):
        p = self.params
        idx = np.flatnonzero(dia.ms >= minuto_sesion(p["decision"]))
        if not len(idx) or ctx.i_rth is None:
            return []
        kd = int(idx[0]) - 1
        if kd < ctx.i_rth + 10:
            return []
        vw = ctx.vwap
        pend = vw[kd] - vw[max(ctx.i_rth, kd - 20)]
        if dia.c[kd] > vw[kd] and pend > 0:
            lado = 1
        elif dia.c[kd] < vw[kd] and pend < 0:
            lado = -1
        else:
            return []
        a = ctx.atr_o()
        i_fin = self._idx_hasta(dia, p["hasta"])
        out = []
        for k in range(kd, i_fin, p["cada"]):
            if (dia.c[k] - vw[k]) * lado < p["estirado_atr"] * a:
                continue
            ent = r4(vw[k] + lado * p["despl_ticks"] * TICK)
            st = r4(ent - lado * p["stop_atr"] * a)
            out.append(Senal(k + 1, lado, "limite", ent, st, r4(ent + lado * p["rr"] * abs(ent - st)),
                             min(k + p["vida"], i_fin), "retroceso al VWAP"))
        return out


class RupturaPrevio(Estrategia):
    """Ruptura del máximo/mínimo RTH del día anterior (mismo contrato): primer cierre
    de 1 min por encima del máximo previo -> compra a mercado. Sólo si el día abrió
    dentro del rango previo."""
    nombre = "ruptura_previo"
    descripcion = "Ruptura del máximo/mínimo del día anterior con apertura dentro del rango"
    defaults = {"stop_atr": 0.15, "rr": 2.0, "desde": "09:35", "hasta": "13:00"}

    def _generar(self, dia, ctx):
        p, prev = self.params, dia.previo
        if not prev or ctx.i_rth is None:
            return []
        H, L = prev["rth_high"], prev["rth_low"]
        ap = dia.o[ctx.i_rth]
        if not (L < ap < H):
            return []
        a = ctx.atr_o()
        for k in self._ventana(dia, p["desde"], p["hasta"]):
            lado = 1 if dia.c[k] > H else -1 if dia.c[k] < L else 0
            if lado:
                nivel = H if lado > 0 else L
                st = r4(nivel - lado * p["stop_atr"] * a)
                riesgo = abs(dia.c[k] - st)
                return [Senal(int(k) + 1, lado, "mercado", None, st, r4(dia.c[k] + lado * p["rr"] * riesgo), int(k) + 1,
                              "ruptura máximo previo" if lado > 0 else "ruptura mínimo previo")]
        return []


class FalsaRuptura(Estrategia):
    """Falsa ruptura del máximo/mínimo del día anterior: el precio supera el nivel
    al menos `exceso_ticks` y, en `max_velas` velas, cierra de nuevo dentro.
    Entrada a mercado en contra de la ruptura; stop sobre el extremo; objetivo rr."""
    nombre = "falsa_ruptura"
    descripcion = "Falsa ruptura del máximo/mínimo previo: cierre de vuelta dentro, operar en contra"
    defaults = {"exceso_ticks": 8, "max_velas": 15, "buffer_ticks": 4, "rr": 2.0, "desde": "09:35",
                "hasta": "14:00", "riesgo_max_atr": 0.35}

    def _generar(self, dia, ctx):
        p, prev = self.params, dia.previo
        if not prev:
            return []
        H, L = prev["rth_high"], prev["rth_low"]
        a = ctx.atr_o()
        ex = p["exceso_ticks"] * TICK
        idx = self._ventana(dia, p["desde"], p["hasta"])
        arriba = abajo = None  # índice donde empezó la ruptura
        ext_hi, ext_lo = -np.inf, np.inf
        for k in idx:
            k = int(k)
            if arriba is None and dia.h[k] >= H + ex:
                arriba, ext_hi = k, dia.h[k]
            if abajo is None and dia.l[k] <= L - ex:
                abajo, ext_lo = k, dia.l[k]
            if arriba is not None:
                ext_hi = max(ext_hi, dia.h[k])
                if k - arriba > p["max_velas"]:
                    arriba, ext_hi = None, -np.inf
                elif k > arriba and dia.c[k] < H:
                    st = r4(ext_hi + p["buffer_ticks"] * TICK)
                    riesgo = st - dia.c[k]
                    if 0 < riesgo <= p["riesgo_max_atr"] * a:
                        return [Senal(k + 1, -1, "mercado", None, st, r4(dia.c[k] - p["rr"] * riesgo), k + 1,
                                      "falsa ruptura del máximo previo")]
                    arriba, ext_hi = None, -np.inf
            if abajo is not None:
                ext_lo = min(ext_lo, dia.l[k])
                if k - abajo > p["max_velas"]:
                    abajo, ext_lo = None, np.inf
                elif k > abajo and dia.c[k] > L:
                    st = r4(ext_lo - p["buffer_ticks"] * TICK)
                    riesgo = dia.c[k] - st
                    if 0 < riesgo <= p["riesgo_max_atr"] * a:
                        return [Senal(k + 1, 1, "mercado", None, st, r4(dia.c[k] + p["rr"] * riesgo), k + 1,
                                      "falsa ruptura del mínimo previo")]
                    abajo, ext_lo = None, np.inf
        return []


class Inversa(Estrategia):
    """Inversa EJECUTABLE de otra estrategia: mismo nivel, lado contrario.
    Compra stop -> venta limitada en el mismo precio; el stop de la inversa es el
    objetivo de la original y su objetivo es el stop original. A mercado sigue a mercado."""
    defaults = {}

    def __init__(self, base: Estrategia):
        super().__init__()
        self.base = base
        self.nombre = base.nombre + "_inversa"
        self.params = {"base": base.etiqueta(), **base.params}

    def senales(self, dia):
        out = []
        for s in self.base.senales(dia):
            tipo = {"stop": "limite", "limite": "stop", "mercado": "mercado"}[s.tipo]
            out.append(Senal(s.idx_activa, -s.lado, tipo, s.precio, s.objetivo, s.stop, s.idx_expira,
                             "inversa de: " + s.motivo, dict(s.info), s.sid))
        return out


CATALOGO = {c.nombre: c for c in (Pivotes, ORB, IBRuptura, VWAPRetroceso, RupturaPrevio, FalsaRuptura)}


def crear(nombre: str, filtros=None, **params) -> Estrategia:
    if nombre not in CATALOGO:
        raise ValueError(f"Estrategia desconocida: {nombre}. Disponibles: {list(CATALOGO)}")
    return CATALOGO[nombre](filtros=filtros, **params)

"""Espejo contable y comparación con la inversa ejecutable.

* verificar_espejo: recalcula, SÓLO a partir del libro de ejecuciones (fills),
  el resultado de cada operación y lo compara con el que dio el motor.
  También comprueba ticks, rango de la vela, signos y comisiones.
* comparar_inversa: el "espejo" de una estrategia es la operación contraria
  pagando costes (resultado = -bruto_original - comisiones). La inversa
  ejecutable coloca órdenes reales y puede divergir. Se localiza la primera
  operación que diverge y se explica la causa con lo que permiten ver las velas de 1 minuto.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Configuracion

TOL = 1e-6


def verificar_espejo(res, cfg: Configuracion | None = None) -> pd.DataFrame:
    cfg = cfg or Configuracion()
    ins, cst = cfg.instrumento, cfg.costes
    ops, fills = res.operaciones, res.ejecuciones
    filas = []
    if ops is None or len(ops) == 0:
        return pd.DataFrame(columns=["n", "op_id", "pnl_motor", "pnl_espejo", "diferencia", "estado", "problemas"])
    grupos = {k: g for k, g in fills.groupby("op_id", sort=False)}
    for op in ops.itertuples(index=False):
        g = grupos.get(op.op_id)
        problemas = []
        if g is None:
            filas.append({"n": op.n, "op_id": op.op_id, "pnl_motor": op.pnl_neto, "pnl_espejo": np.nan,
                          "diferencia": np.nan, "estado": "FALLO", "problemas": "sin ejecuciones en el libro"})
            continue
        posicion, efectivo, com = 0, 0.0, 0.0
        for f in g.itertuples(index=False):
            posicion += f.lado * f.cantidad
            efectivo += -f.lado * f.cantidad * f.precio * ins.valor_punto
            com += f.comision
            if abs((f.precio / ins.tick) - round(f.precio / ins.tick)) > 1e-9:
                problemas.append(f"precio {f.precio} fuera de tick")
            if f.precio < f.vela_low - TOL or f.precio > f.vela_high + TOL:
                problemas.append(f"{f.tipo} a {f.precio} fuera de la vela [{f.vela_low},{f.vela_high}]")
            if abs(f.comision - cst.comision_lado * f.cantidad) > TOL:
                problemas.append("comisión distinta de la tarifa")
        if posicion != 0:
            problemas.append(f"posición final {posicion} != 0")
        if len(g) != 2:
            problemas.append(f"{len(g)} ejecuciones (se esperaban 2)")
        ent = g[g["tipo"] == "entrada"]
        if len(ent) and int(ent["lado"].iloc[0]) != int(op.lado):
            problemas.append("lado de entrada distinto")
        if pd.Timestamp(op.ts_salida) < pd.Timestamp(op.ts_entrada):
            problemas.append("salida anterior a la entrada")
        pnl_esp = efectivo - com
        dif = op.pnl_neto - pnl_esp
        if abs(dif) > TOL:
            problemas.append(f"diferencia de resultado {dif:.6f}")
        filas.append({"n": op.n, "op_id": op.op_id, "pnl_motor": round(op.pnl_neto, 6), "pnl_espejo": round(pnl_esp, 6),
                      "diferencia": round(dif, 9), "estado": "OK" if not problemas else "FALLO",
                      "problemas": "; ".join(problemas)})
    return pd.DataFrame(filas)


def _explicar(o, inv, cfg) -> str:
    """Explica por qué la inversa ejecutable no reproduce el espejo."""
    tick = cfg.instrumento.tick
    partes = []
    if inv is None:
        partes.append("la inversa NO llegó a ejecutarse: ")
        if o["tipo_entrada"] == "stop":
            partes.append(f"la original entró con una orden stop en {o['precio_orden']}; la inversa usa una LIMITADA en el mismo precio "
                          "y con velas de 1 minuto sólo se da por llena si el precio la atraviesa. "
                          f"Precio de entrada original {o['precio_entrada']} (deslizamiento incluido).")
        elif o["tipo_entrada"] == "limite":
            partes.append("la original era limitada; la inversa es stop y no se disparó o ya estaba en posición por otra señal.")
        else:
            partes.append("la inversa seguía en una operación anterior o alcanzó el límite diario / dirección del día.")
        return "".join(partes)
    d_ent = (inv["precio_entrada"] - o["precio_entrada"])
    d_sal = (inv["precio_salida"] - o["precio_salida"])
    if abs(d_ent) > 1e-9:
        partes.append(f"entrada {o['precio_entrada']} vs {inv['precio_entrada']} ({d_ent / tick:+.0f} ticks: "
                      f"{o['tipo_entrada']} con deslizamiento frente a {inv['tipo_entrada']})")
    if abs(d_sal) > 1e-9:
        partes.append(f"salida {o['precio_salida']} vs {inv['precio_salida']} ({d_sal / tick:+.0f} ticks)")
    if o["motivo_salida"] != inv["motivo_salida"]:
        partes.append(f"motivo de salida '{o['motivo_salida']}' frente a '{inv['motivo_salida']}'")
    if o["ts_salida"] != inv["ts_salida"]:
        partes.append(f"hora de salida distinta ({pd.Timestamp(o['ts_salida'])} vs {pd.Timestamp(inv['ts_salida'])})")
    if bool(o["ambigua"]) or bool(inv["ambigua"]):
        partes.append("stop y objetivo cabían en la MISMA vela de 1 minuto: el orden real es desconocido y la regla pesimista "
                      "se aplica en contra de cada lado")
    partes.append(f"comisiones pagadas por ambas: {o['comisiones']:.2f} + {inv['comisiones']:.2f} USD")
    return "; ".join(partes)


def comparar_inversa(res_o, res_i, cfg: Configuracion | None = None, tolerancia: float = 0.01):
    """Devuelve (tabla por operación, dict con la primera divergencia)."""
    cfg = cfg or Configuracion()
    o_ops = res_o.operaciones
    i_ops = res_i.operaciones
    if len(o_ops) == 0:
        return pd.DataFrame(), {"hay_divergencia": False, "texto": "La estrategia original no tiene operaciones."}
    i_por_sid = {r["sid"]: r for r in i_ops.to_dict("records")} if len(i_ops) else {}
    filas = []
    for o in o_ops.to_dict("records"):
        inv = i_por_sid.get(o["sid"])
        espejo = -o["pnl_bruto"] - o["comisiones"]
        fila = {"n": o["n"], "sid": o["sid"], "fecha_sesion": o["fecha_sesion"], "lado_original": o["lado"],
                "orden_original": o["tipo_entrada"], "precio_orden": o["precio_orden"],
                "entrada_original": o["precio_entrada"], "salida_original": o["precio_salida"],
                "motivo_original": o["motivo_salida"], "pnl_original": o["pnl_neto"], "pnl_espejo": espejo}
        if inv is None:
            fila.update({"orden_inversa": None, "entrada_inversa": None, "salida_inversa": None, "motivo_inversa": "no ejecutada",
                         "pnl_inversa": 0.0})
        else:
            fila.update({"orden_inversa": inv["tipo_entrada"], "entrada_inversa": inv["precio_entrada"],
                         "salida_inversa": inv["precio_salida"], "motivo_inversa": inv["motivo_salida"], "pnl_inversa": inv["pnl_neto"]})
        fila["diferencia"] = fila["pnl_inversa"] - espejo
        fila["diverge"] = (inv is None) or abs(fila["diferencia"]) > tolerancia
        fila["causa"] = _explicar(o, inv, cfg) if fila["diverge"] else ""
        filas.append(fila)
    extra = set(i_por_sid) - set(o_ops["sid"])
    for sid in sorted(extra):
        inv = i_por_sid[sid]
        filas.append({"n": None, "sid": sid, "fecha_sesion": inv["fecha_sesion"], "lado_original": -inv["lado"],
                      "orden_original": "no ejecutada", "pnl_original": 0.0, "pnl_espejo": 0.0,
                      "orden_inversa": inv["tipo_entrada"], "entrada_inversa": inv["precio_entrada"],
                      "salida_inversa": inv["precio_salida"], "motivo_inversa": inv["motivo_salida"],
                      "pnl_inversa": inv["pnl_neto"], "diferencia": inv["pnl_neto"], "diverge": True,
                      "causa": "la inversa operó una señal que la original no ejecutó (la original estaba en posición o su stop no se disparó)"})
    tabla = pd.DataFrame(filas).sort_values(["fecha_sesion", "sid"]).reset_index(drop=True)
    div = tabla[tabla["diverge"]]
    resumen = {
        "operaciones_original": int(len(o_ops)), "operaciones_inversa": int(len(i_ops)),
        "pnl_original": float(o_ops["pnl_neto"].sum()), "pnl_espejo": float(tabla["pnl_espejo"].sum()),
        "pnl_inversa": float(i_ops["pnl_neto"].sum()) if len(i_ops) else 0.0,
        "divergentes": int(len(div)), "hay_divergencia": bool(len(div)),
        "coste_espejo_vs_ejecutable": float(tabla["diferencia"].sum()),
    }
    if len(div):
        p = div.iloc[0]
        resumen["primera"] = p.to_dict()
        resumen["texto"] = (f"Primera divergencia: señal {p['sid']} del {pd.Timestamp(p['fecha_sesion']):%Y-%m-%d}. "
                            f"Espejo {p['pnl_espejo']:.2f} USD, inversa ejecutable {p['pnl_inversa']:.2f} USD "
                            f"(diferencia {p['diferencia']:+.2f}). Causa: {p['causa']}")
    else:
        resumen["texto"] = "La inversa ejecutable reproduce el espejo en todas las operaciones."
    return tabla, resumen

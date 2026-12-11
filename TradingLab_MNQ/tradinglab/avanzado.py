"""Secciones avanzadas del informe: divergencia en detalle, sesgo diario,
walk-forward, ciclo de investigación, fondeo y conclusiones."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import estrategias as E
from . import informe as INF
from . import metricas as M
from .config import DIR_MUESTRA, ZONA_MERCADO
from .fondeo import ReglasFondeo, simular
from .investigacion import investigar, seccion as seccion_investigacion, tabla_ciclos
from .motor import ejecutar
from .walkforward import walkforward


def _csv(df, ruta):
    df.to_csv(ruta, sep=";", decimal=",", index=False, encoding="utf-8-sig")


def detalle_divergencia(ev, dias) -> str:
    t = ev["tabla_inv"]
    if t is None or len(t) == 0 or not t["diverge"].any():
        return "<p>No hay divergencias que detallar.</p>"
    p = t[t["diverge"]].iloc[0]
    o_ops, i_ops = ev["res"].operaciones, ev["inv"].operaciones
    o = o_ops[o_ops["sid"] == p["sid"]]
    i = i_ops[i_ops["sid"] == p["sid"]] if len(i_ops) else i_ops
    dia = next((d for d in dias if d.fecha == pd.Timestamp(p["fecha_sesion"])), None)
    if dia is None or len(o) == 0:
        return f"<div class='aviso'>{INF.esc(ev['res_inv'].get('texto', ''))}</div>"
    o = o.iloc[0]
    marcas = {}
    def marcar(idx, txt):
        marcas.setdefault(int(idx), []).append(txt)
    e_o, s_o = int(o["idx_entrada"]), int(o["idx_entrada"] + o["barras"] - 1)
    marcar(e_o, f"entrada ORIGINAL {o['precio_entrada']}"); marcar(s_o, f"salida ORIGINAL {o['precio_salida']} ({o['motivo_salida']})")
    ini, fin = e_o, s_o
    if len(i):
        i = i.iloc[0]
        e_i, s_i = int(i["idx_entrada"]), int(i["idx_entrada"] + i["barras"] - 1)
        marcar(e_i, f"entrada INVERSA {i['precio_entrada']}"); marcar(s_i, f"salida INVERSA {i['precio_salida']} ({i['motivo_salida']})")
        ini, fin = min(ini, e_i), max(fin, s_i)
    ini, fin = max(0, ini - 2), min(dia.n - 1, fin + 1)
    if fin - ini > 40:  # muestra el principio y el final
        idxs = list(range(ini, ini + 12)) + list(range(fin - 12, fin + 1))
    else:
        idxs = list(range(ini, fin + 1))
    st, ob = float(o["stop"]), float(o["objetivo"])
    filas = []
    for k in idxs:
        toca_st = dia.l[k] <= st <= dia.h[k]
        toca_ob = dia.l[k] <= ob <= dia.h[k]
        ded = ("stop Y objetivo dentro de la vela: orden desconocido con 1 minuto" if toca_st and toca_ob else
               "toca el stop original" if toca_st else "toca el objetivo original" if toca_ob else "")
        filas.append({"hora_NY": pd.Timestamp(dia.ts[k]).tz_localize("UTC").tz_convert(ZONA_MERCADO).strftime("%H:%M"),
                      "open": dia.o[k], "high": dia.h[k], "low": dia.l[k], "close": dia.c[k],
                      "eventos": " | ".join(marcas.get(k, [])), "deduccion": ded})
    cab = (f"<p><b>Señal {INF.esc(p['sid'])}</b> ({pd.Timestamp(p['fecha_sesion']):%Y-%m-%d}). Original: "
           f"{'COMPRA' if o['lado'] > 0 else 'VENTA'} con orden <b>{o['tipo_entrada']}</b> en {fmt_p(o['precio_orden'])}, "
           f"stop {st}, objetivo {ob}. Inversa: {'VENTA' if o['lado'] > 0 else 'COMPRA'} con orden "
           f"<b>{p['orden_inversa'] or '—'}</b>, stop {ob}, objetivo {st}. Comisión 2 × lado por operación; "
           f"deslizamiento 1 tick en stops y a mercado, 0 en limitadas.</p>"
           f"<div class='aviso'>{INF.esc(ev['res_inv'].get('texto', ''))}</div>")
    return cab + INF.tabla(pd.DataFrame(filas).rename(columns={"deduccion": "detalle"}))


def fmt_p(x):
    return "mercado" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x}"


def seccion_sesgo(dat) -> str:
    from .sesgo import cargar_diario, consistencia_con_1m, estudiar
    cand = sorted(DIR_MUESTRA.glob("*.1D.*.parquet"))
    if dat.es_demo or not cand:
        return "<p class='sec'>Sin archivo diario real (se omite en la demostración sintética).</p>"
    d = cargar_diario(cand[0])
    tabla, info = estudiar(d)
    cons = consistencia_con_1m(d, dat.df)
    ok = int(cons["coincide"].sum())
    g = info["grandes_huecos"].copy()
    g["fecha_sesion"] = g["fecha_sesion"].dt.strftime("%Y-%m-%d")
    return (f"<p>Archivo <code>{INF.esc(cand[0].name)}</code>: {info['sesiones']} sesiones ({info['desde']} → {info['hasta']}), "
            f"{info['dias_alcistas_%']:.1f}% alcistas (apertura→cierre). La vela diaria sigue la sesión del exchange (18:00 NY) "
            f"y coincide exactamente con la agregación de las velas de 1 minuto en {ok} de {len(cons)} sesiones comunes.</p>"
            "<p>¿Qué regla, conocida a la apertura, acierta la dirección del día? (sin costes; z &gt; 2 en valor absoluto y el "
            "mismo signo en ambas mitades sería una pista, no una prueba)</p>" + INF.tabla(tabla) +
            "<h3>Mayores huecos entre sesiones</h3><p>En una serie continua sin columna de contrato, un hueco grande en semana de "
            "vencimiento puede ser el empalme entre contratos y no un movimiento real.</p>" + INF.tabla(g))


def secciones_extra(dat, resultados, cfg, salida, log, part, dias_inv):
    sec = []
    sec.append(("Primera divergencia de la estrategia original, vela a vela", detalle_divergencia(resultados["pivotes"], dias_inv)))
    sec.append(("Sesgo diario: elegir UNA dirección por día", seccion_sesgo(dat)))
    # walk-forward
    log("Walk-forward ...")
    filas, todas = [], []
    for n in E.CATALOGO:
        t, oos, r = walkforward(n, dias_inv, cfg)
        filas.append({"estrategia": n, "pliegues": r.get("pliegues", 0), "ops_fuera_de_muestra": r.get("ops_oos", 0),
                      "pnl_fuera_de_muestra": r.get("pnl_oos", 0.0), "eficiencia_wf": r.get("eficiencia", np.nan),
                      "parametros_distintos": r.get("parametros_distintos", 0), "texto": r["texto"]})
        if len(t):
            todas.append(t.assign(estrategia=n))
    wf = pd.DataFrame(filas)
    _csv(pd.concat(todas, ignore_index=True) if todas else pd.DataFrame(), salida / "walkforward.csv")
    sec.append(("Walk-forward (sólo sesiones de investigación)",
                "<p>En cada pliegue se elige la combinación con más beneficio en la ventana de entreno y se aplica, sin tocarla, "
                "a la ventana siguiente. Si los parámetros elegidos cambian en cada pliegue, la estrategia no es estable.</p>"
                + INF.tabla(wf)))
    # investigación
    log("Ciclo de investigación ...")
    ciclos = investigar(dat, part, cfg, log=log)
    hist = pd.concat([c["historial"].assign(estrategia=c["nombre"]) for c in ciclos], ignore_index=True)
    (salida / "investigacion").mkdir(exist_ok=True)
    _csv(hist, salida / "investigacion" / "historial_investigacion.csv")
    sec.append(("Ciclo de investigación (desarrollo → validación; periodo final bloqueado)", seccion_investigacion(ciclos, part)))
    # fondeo con la versión final de cada estrategia en las sesiones de investigación
    log("Simulador de fondeo ...")
    reglas = ReglasFondeo()
    f_filas = []
    for c in ciclos:
        ops = ejecutar(c["estrategia_final"], dias_inv, cfg).operaciones
        t = simular(ops, [d.fecha for d in dias_inv], reglas, contratos=(1, 2, 3, 5), caminos=1500)
        if len(t):
            f_filas.append(t.assign(estrategia=c["estrategia_final"].etiqueta()))
    fondeo = pd.concat(f_filas, ignore_index=True) if f_filas else pd.DataFrame()
    if len(fondeo):
        fondeo = fondeo[["estrategia"] + [x for x in fondeo.columns if x != "estrategia"]]
    _csv(fondeo, salida / "fondeo.csv")
    r = reglas
    sec.append(("Simulador de fondeo (cuenta de evaluación genérica)",
                f"<p>Reglas: saldo {r.saldo:,.0f} USD, objetivo {r.objetivo:,.0f}, pérdida diaria máx. {r.perdida_diaria:,.0f}, "
                f"drawdown dinámico {r.drawdown:,.0f} (se congela en el saldo inicial), mínimo {r.dias_minimos} días, "
                f"consistencia {r.consistencia:.0%}, horizonte {r.dias_maximos} días. 1 500 caminos remuestreando días "
                "completos de las sesiones de investigación.</p><div class='aviso'><b>Cota OPTIMISTA.</b> Remuestrea las mismas sesiones en las "
                "que se eligieron los filtros, así que hereda el sobreajuste. Sólo es una cifra a tener en cuenta si la estrategia también "
                "aguanta en walk-forward y en el periodo final. Con pocas sesiones la incertidumbre es enorme.</div>" + INF.tabla(fondeo)))
    sec.append(("Periodo final bloqueado", seccion_final(dat, part)))
    sec.append(("Conclusiones automáticas", conclusiones(dat, resultados, ciclos, wf, part)))
    return sec


def conclusiones(dat, resultados, ciclos, wf, part) -> str:
    tc = tabla_ciclos(ciclos)
    mejor = tc.iloc[0] if len(tc) else None
    n_ses = len(part.investigacion)
    puntos = []
    if dat.es_demo:
        puntos.append("Datos SINTÉTICOS: estas conclusiones sólo prueban que el software funciona.")
    puntos.append(f"Sesiones de investigación: {n_ses} (desarrollo {len(part.desarrollo)}, validación {len(part.validacion)}). "
                  f"Periodo final bloqueado: {part.rangos()['final_bloqueado']}.")
    if n_ses < 120:
        puntos.append("Con menos de ~120 sesiones ningún ranking de rentabilidad es fiable: un mes sirve como prueba funcional. "
                      "Importa el histórico desde mayo de 2019 (opción 3 del menú) y repite.")
    fallos = sum(int((ev["espejo"]["estado"] != "OK").sum()) for ev in resultados.values())
    puntos.append(f"Espejo contable: {fallos} fallos en {sum(len(ev['espejo']) for ev in resultados.values())} operaciones verificadas.")
    amb = np.mean([ev["metricas"]["ambiguas_pct"] for ev in resultados.values() if ev["metricas"]["operaciones"]] or [0])
    puntos.append(f"De media un {amb:.1f}% de las operaciones son ambiguas con velas de 1 minuto (stop y objetivo en la misma vela); "
                  "su resultado depende de la regla pesimista y conviene confirmarlo con datos de tick.")
    if mejor is not None:
        puntos.append(f"Mejor en validación tras el ciclo: <b>{INF.esc(mejor['estrategia'])}</b> con {mejor['pnl_val_final']:.0f} USD en "
                      f"{int(mejor['ops_val_final'])} operaciones de validación. Antes de tomarla en serio: más datos, walk-forward "
                      "estable y UNA evaluación del periodo final (python -m tradinglab evaluar-final --confirmo).")
    inv_mejor = [(n, ev["res_inv"].get("pnl_inversa", 0.0), ev["res_inv"].get("pnl_espejo", 0.0)) for n, ev in resultados.items()]
    malos = [f"{n} (espejo {e:.0f} USD, ejecutable {i:.0f} USD)" for n, i, e in inv_mejor if e > 0]
    if malos:
        puntos.append("Estrategias perdedoras cuya inversa parecería ganar en el espejo: " + "; ".join(malos) +
                      ". La columna «ejecutable» es la que cuenta: invertir paga dos veces los costes y cambia el tipo de orden.")
    return "<ul>" + "".join(f"<li>{p}</li>" for p in puntos) + "</ul>"


def seccion_final(dat, part) -> str:
    from . import experimentos as X
    uni = X.universo_de(dat.info, dat.dias)
    reg = X.leer_registro()
    r = part.rangos()
    h = (f"<p>Periodo final: <b>{INF.esc(r['final_bloqueado'])}</b>. Accesos registrados: <b>{r['accesos_al_final']}</b>. "
         "Ni este informe, ni el walk-forward, ni el ciclo de investigación lo consultan. Sólo se evalúa con "
         "<code>python -m tradinglab evaluar-final --confirmo</code>; a partir del segundo acceso deja de ser una prueba limpia.</p>")
    if len(reg) and "tipo" in reg.columns:
        ev = reg[(reg["tipo"] == "evaluacion_final") & (reg.get("universo") == uni)]
        if len(ev):
            cols = {"cuando": "cuando", "acceso_n": "acceso_n", "estrategia": "estrategia", "metricas_final.operaciones": "operaciones",
                    "metricas_final.pnl_neto": "pnl_neto", "metricas_final.acierto_pct": "acierto_%", "metricas_final.fiabilidad": "fiabilidad"}
            t = ev[[c for c in cols if c in ev.columns]].rename(columns=cols)
            h += "<h3>Evaluaciones del periodo final ya realizadas</h3>" + INF.tabla(t)
    return h

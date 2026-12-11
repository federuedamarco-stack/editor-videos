"""Ciclo de investigación disciplinado.

1. En DESARROLLO se buscan grupos de operaciones (por una característica conocida
   en la entrada) donde se concentran las pérdidas.
2. Se formula la hipótesis y se prueba UN único cambio: un filtro que evita ese grupo.
3. Se re-ejecuta con el MISMO motor (quitar una operación puede habilitar otra) y se
   miden ganadoras eliminadas, pérdidas evitadas y operaciones nuevas.
4. Se valida en otro periodo (VALIDACIÓN). Sólo se conserva si mejora en ambos.
5. Todo se registra, también lo descartado. El periodo FINAL nunca se consulta aquí.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import estrategias as E
from . import experimentos as X
from . import informe as INF
from . import metricas as M
from .config import DIR_EXPERIMENTOS, DIR_SALIDAS
from .motor import ejecutar

CARACTERISTICAS = {
    "hora_min": "minutos desde las 09:30", "dia_semana": "día de la semana (0=lunes)", "riesgo_atr": "riesgo en ATR",
    "con_vwap": "a favor (1) o en contra (-1) del VWAP", "dist_vwap_atr": "distancia al VWAP a favor, en ATR",
    "tendencia30_atr": "movimiento de 30 min a favor, en ATR", "rango_rth_atr": "rango del día hasta la entrada, en ATR",
    "dir_ayer": "a favor (1) o en contra (-1) del día anterior", "hueco_atr": "hueco de apertura a favor, en ATR",
    "pos_vs_ayer": "posición respecto al rango de ayer, a favor",
}
MIN_AFECTADAS_VALIDACION = 2  # un cambio que en validación sólo toca 0-1 operaciones no se considera validado
NOMBRE_OP = {"<=": "≤", ">": ">", "==": "=", "!=": "≠", "<": "<", ">=": "≥"}


def candidatos(ops: pd.DataFrame) -> list[dict]:
    n = len(ops)
    out = []
    tasa_total = float((ops["pnl_neto"] <= 0).mean())
    for f in CARACTERISTICAS:
        col = "f_" + f
        if col not in ops:
            continue
        v = ops[col].astype(float)
        unicos = np.unique(v)
        if len(unicos) <= 1:
            continue
        umbrales = unicos[:-1] if len(unicos) <= 5 else np.unique(np.round(np.quantile(v, [0.25, 0.5, 0.75]), 4))
        for u in umbrales:
            for excl, conservar in (("<=", ">"), (">", "<=")):
                m = (v <= u) if excl == "<=" else (v > u)
                k = int(m.sum())
                if k < max(2, int(0.1 * n)) or k > 0.6 * n:
                    continue
                p = ops.loc[m, "pnl_neto"]
                out.append({"caracteristica": f, "excluir": f"{f} {NOMBRE_OP[excl]} {u:g}", "filtro": (f, conservar, float(u)),
                            "n_grupo": k, "perdedoras_grupo_%": 100 * float((p <= 0).mean()), "perdedoras_total_%": 100 * tasa_total,
                            "pnl_grupo": float(p.sum()), "mejora_esperada": float(-p.sum())})
    out.sort(key=lambda c: (-c["mejora_esperada"], -c["perdedoras_grupo_%"]))
    return out


def _comparar(base: pd.DataFrame, nuevo: pd.DataFrame) -> dict:
    sb = set(base["sid"]) if len(base) else set()
    sn = set(nuevo["sid"]) if len(nuevo) else set()
    elim = base[base["sid"].isin(sb - sn)] if len(base) else base
    nuevas = nuevo[nuevo["sid"].isin(sn - sb)] if len(nuevo) else nuevo
    return {"ganadoras_eliminadas": int((elim["pnl_neto"] > 0).sum()) if len(elim) else 0,
            "usd_ganadoras_eliminadas": float(elim.loc[elim["pnl_neto"] > 0, "pnl_neto"].sum()) if len(elim) else 0.0,
            "perdidas_evitadas": int((elim["pnl_neto"] <= 0).sum()) if len(elim) else 0,
            "usd_perdidas_evitadas": float(-elim.loc[elim["pnl_neto"] <= 0, "pnl_neto"].sum()) if len(elim) else 0.0,
            "operaciones_nuevas": int(len(nuevas)), "usd_operaciones_nuevas": float(nuevas["pnl_neto"].sum()) if len(nuevas) else 0.0,
            "delta_pnl": float((nuevo["pnl_neto"].sum() if len(nuevo) else 0) - (base["pnl_neto"].sum() if len(base) else 0))}


def ciclo(nombre: str, part: X.Particion, cfg=None, max_iter: int = 4, universo: str = "", huella: str = "", log=print):
    est = E.crear(nombre)
    params = dict(est.params)
    dev, val = part.desarrollo, part.validacion
    b_dev, b_val = ejecutar(est, dev, cfg).operaciones, ejecutar(est, val, cfg).operaciones
    inicio = {"dev": M.resumen(b_dev, len(dev)), "val": M.resumen(b_val, len(val))}
    X.registrar({"tipo": "linea_base", "estrategia": est.etiqueta(), "params": params, "universo": universo, "huella_datos": huella,
                 "periodos": part.rangos(), "metricas_dev": inicio["dev"], "metricas_val": inicio["val"]})
    historial, probados, n_hipotesis = [], set(), 0
    for it in range(1, max_iter + 1):
        if len(b_dev) < 6:
            historial.append({"iteracion": it, "hipotesis": "—", "cambio": "—", "decision": "PARADA",
                              "detalle": f"sólo {len(b_dev)} operaciones en desarrollo: no hay base para detectar patrones"})
            break
        cands = [c for c in candidatos(b_dev) if c["excluir"] not in probados]
        n_hipotesis += len(cands)
        if not cands or cands[0]["mejora_esperada"] <= 0:
            historial.append({"iteracion": it, "hipotesis": "—", "cambio": "—", "decision": "PARADA",
                              "detalle": "ningún grupo concentra pérdidas netas en desarrollo"})
            break
        c = cands[0]
        probados.add(c["excluir"])
        hip = (f"Las pérdidas se concentran cuando {CARACTERISTICAS[c['caracteristica']]} es {c['excluir'].split(' ', 1)[1]}: "
               f"{c['perdedoras_grupo_%']:.0f}% de esas {c['n_grupo']} operaciones pierden (frente a {c['perdedoras_total_%']:.0f}% "
               f"del total) y suman {c['pnl_grupo']:.0f} USD.")
        nueva = E.crear(nombre, filtros=est.filtros + [c["filtro"]], **params)
        n_dev, n_val = ejecutar(nueva, dev, cfg).operaciones, ejecutar(nueva, val, cfg).operaciones
        cd, cv = _comparar(b_dev, n_dev), _comparar(b_val, n_val)
        afectadas_val = cv["ganadoras_eliminadas"] + cv["perdidas_evitadas"] + cv["operaciones_nuevas"]
        conservar = cd["delta_pnl"] > 0 and cv["delta_pnl"] > 0 and afectadas_val >= MIN_AFECTADAS_VALIDACION
        motivo = ("mejora en desarrollo Y en validación" if conservar else
                  "no mejora en desarrollo" if cd["delta_pnl"] <= 0 else
                  f"evidencia insuficiente: en validación sólo cambia {afectadas_val} operación(es)" if cv["delta_pnl"] > 0 else
                  "sin efecto en validación (no hay evidencia independiente)" if cv["delta_pnl"] == 0 else
                  "empeora en validación: probable sobreajuste")
        fila = {"iteracion": it, "hipotesis": hip, "cambio": f"excluir {c['excluir']}",
                "decision": "CONSERVAR" if conservar else "DESCARTAR", "detalle": motivo,
                **{f"dev_{k}": v for k, v in cd.items()}, **{f"val_{k}": v for k, v in cv.items()},
                "hipotesis_examinadas": len(cands)}
        historial.append(fila)
        X.registrar({"tipo": "cambio_unico", "estrategia": nueva.etiqueta(), "base": est.etiqueta(), "params": params,
                     "filtro_probado": c["filtro"], "hipotesis": hip, "decision": fila["decision"], "motivo": motivo,
                     "dev": cd, "val": cv, "universo": universo, "huella_datos": huella,
                     "metricas_dev": M.resumen(n_dev, len(dev)), "metricas_val": M.resumen(n_val, len(val)),
                     "hipotesis_examinadas_acumuladas": n_hipotesis})
        log(f"    {nombre} it{it}: {fila['cambio']} -> {fila['decision']} ({motivo})")
        if conservar:
            est, b_dev, b_val = nueva, n_dev, n_val
    fin = {"dev": M.resumen(b_dev, len(dev)), "val": M.resumen(b_val, len(val))}
    return {"nombre": nombre, "estrategia_final": est, "historial": pd.DataFrame(historial), "inicio": inicio, "fin": fin,
            "hipotesis_examinadas": n_hipotesis, "ops_val": b_val, "ops_dev": b_dev}


def guardar_candidatas(universo: str, ciclos: list[dict]):
    p = X._dir(None) / "candidatas.json"
    est = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    est[universo] = [{"nombre": c["nombre"], "params": c["estrategia_final"].params, "filtros": c["estrategia_final"].filtros}
                     for c in ciclos]
    p.write_text(json.dumps(est, ensure_ascii=False, indent=2, default=list), encoding="utf-8")


def tabla_ciclos(ciclos) -> pd.DataFrame:
    filas = []
    for c in ciclos:
        filas.append({"estrategia": c["estrategia_final"].etiqueta(), "pnl_dev_inicial": c["inicio"]["dev"]["pnl_neto"],
                      "pnl_dev_final": c["fin"]["dev"]["pnl_neto"], "pnl_val_inicial": c["inicio"]["val"]["pnl_neto"],
                      "pnl_val_final": c["fin"]["val"]["pnl_neto"], "ops_val_final": c["fin"]["val"]["operaciones"],
                      "acierto_val_%": c["fin"]["val"]["acierto_pct"], "cambios_conservados": int((c["historial"].get("decision", pd.Series(dtype=str)) == "CONSERVAR").sum()),
                      "hipotesis_examinadas": c["hipotesis_examinadas"]})
    return pd.DataFrame(filas).sort_values("pnl_val_final", ascending=False)


def seccion(ciclos, part) -> str:
    r = part.rangos()
    h = [INF.tiles([("desarrollo", r["desarrollo"]), ("validación", r["validacion"]), ("final BLOQUEADO", r["final_bloqueado"]),
                    ("accesos al periodo final", r["accesos_al_final"])]),
         "<p>Cada fila es UN cambio probado. «Ganadoras eliminadas» y «pérdidas evitadas» se miden re-ejecutando el motor, "
         "no borrando filas. Con muchas hipótesis examinadas sobre pocas operaciones es fácil encontrar patrones casuales: "
         "por eso un cambio sólo se conserva si también mejora en validación.</p>",
         INF.tabla(tabla_ciclos(ciclos))]
    for c in ciclos:
        hist = c["historial"]
        if len(hist):
            cols = [x for x in ["iteracion", "hipotesis", "cambio", "dev_ganadoras_eliminadas", "dev_perdidas_evitadas",
                                "dev_operaciones_nuevas", "dev_delta_pnl", "val_ganadoras_eliminadas", "val_perdidas_evitadas",
                                "val_delta_pnl", "decision", "detalle"] if x in hist.columns]
            h.append(f"<h3>{INF.esc(c['nombre'])}</h3>" + INF.tabla(hist[cols]))
    return "".join(h)


def investigar(dat, part, cfg=None, nombres=None, log=print):
    from .experimentos import universo_de
    uni = universo_de(dat.info, dat.dias)
    ciclos = []
    for n in (nombres or list(E.CATALOGO)):
        ciclos.append(ciclo(n, part, cfg, universo=uni, huella=dat.info.get("huella", ""), log=log))
    guardar_candidatas(uni, ciclos)
    return ciclos


def investigar_cli(fuente="auto", estrategia=None):
    from .pipeline import cargar
    dat = cargar(fuente)
    part = X.Particion(dat.dias, X.universo_de(dat.info, dat.dias))
    print("Periodos:", part.rangos())
    ciclos = investigar(dat, part, nombres=[estrategia] if estrategia else None)
    sal = DIR_SALIDAS / "investigacion"
    sal.mkdir(parents=True, exist_ok=True)
    pd.concat([c["historial"].assign(estrategia=c["nombre"]) for c in ciclos], ignore_index=True) \
        .to_csv(sal / "historial_investigacion.csv", sep=";", decimal=",", index=False, encoding="utf-8-sig")
    reg = X.leer_registro()
    INF.guardar(sal / "informe_investigacion.html", INF.documento(
        "TradingLab MNQ — ciclo de investigación", dat.es_demo,
        [("Resultado del ciclo", seccion(ciclos, part)),
         ("Registro de experimentos (últimos 200)", INF.tabla(reg.tail(200)[[c for c in ["cuando", "id", "tipo", "estrategia", "decision", "motivo", "hipotesis"] if c in reg.columns]]))],
        f"Fuente: {dat.fuente}"))
    print(tabla_ciclos(ciclos).to_string(index=False))
    print(f"\nInforme: {sal / 'informe_investigacion.html'}")


def evaluar_final_cli(fuente="auto", confirmo=False, estrategia=None):
    from .pipeline import cargar
    dat = cargar(fuente)
    uni = X.universo_de(dat.info, dat.dias)
    part = X.Particion(dat.dias, uni)
    p = X._dir(None) / "candidatas.json"
    cand = json.loads(p.read_text(encoding="utf-8")).get(uni) if p.exists() else None
    if not cand:
        print("No hay candidatas para estos datos: ejecuta antes 'investigar'.")
        return
    if estrategia:
        cand = [c for c in cand if c["nombre"] == estrategia]
    previos = len(part.estado["accesos"])
    dias_final = part.final(confirmo, motivo="evaluación de " + ", ".join(c["nombre"] for c in cand))
    if previos:
        print(f"AVISO: el periodo final ya se había consultado {previos} vez/veces. Sus resultados ya NO son una prueba limpia.")
    filas = []
    for c in cand:
        est = E.crear(c["nombre"], filtros=[tuple(f) for f in c["filtros"]], **c["params"])
        ops = ejecutar(est, dias_final).operaciones
        m = M.resumen(ops, len(dias_final))
        filas.append({"estrategia": est.etiqueta(), **{k: m[k] for k in ("operaciones", "pnl_neto", "acierto_pct", "factor_beneficio", "max_drawdown", "fiabilidad")}})
        X.registrar({"tipo": "evaluacion_final", "estrategia": est.etiqueta(), "universo": uni, "acceso_n": previos + 1, "metricas_final": m})
    t = pd.DataFrame(filas)
    DIR_SALIDAS.mkdir(parents=True, exist_ok=True)
    t.to_csv(DIR_SALIDAS / "evaluacion_final.csv", sep=";", decimal=",", index=False, encoding="utf-8-sig")
    print(t.to_string(index=False))
    print(f"\nPeriodo final: {part.rangos()['final_bloqueado']}. Acceso nº {previos + 1} registrado en experimentos/bloqueo_final.json")

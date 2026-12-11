"""Recorrido completo: datos -> estrategias -> espejo -> inversa -> CSV -> informe."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from . import datos as D
from . import espejo as ESP
from . import estrategias as E
from . import informe as INF
from . import metricas as M
from .config import DIR_ALMACEN, DIR_MUESTRA, DIR_SALIDAS, ZONA_MERCADO, Configuracion
from .motor import construir_dias, ejecutar


@dataclass
class Datos:
    df: pd.DataFrame           # todas las velas preparadas (todos los contratos)
    decisiones: pd.DataFrame   # contrato elegido por sesión
    dias: list                 # DiaSesion del contrato elegido
    info: dict                 # inspección
    es_demo: bool
    fuente: str


def cargar(fuente: str = "auto", log=print) -> Datos:
    """fuente: 'auto' | 'sintetico' | 'almacen' | ruta a CSV/Parquet."""
    es_demo = False
    if fuente == "auto":
        hay_almacen = DIR_ALMACEN.exists() and (any(DIR_ALMACEN.glob("*.parquet")) or any(DIR_ALMACEN.glob("*.csv.gz")))
        if hay_almacen:
            fuente = "almacen"
        else:
            cand = sorted(DIR_MUESTRA.glob("*.1m.*.parquet")) + sorted(DIR_MUESTRA.glob("*1m*.csv"))
            fuente = str(cand[0]) if cand else "sintetico"
    if fuente == "sintetico":
        log("Usando datos SINTÉTICOS deterministas (DEMOSTRACIÓN).")
        df = D.generar_sinteticos()
        nombre, es_demo = "sinteticos_mnq_1m (DEMOSTRACIÓN)", True
    elif fuente == "almacen":
        from .importador import cargar_almacen
        df = cargar_almacen()
        nombre = "almacén importado"
    else:
        log(f"Leyendo {fuente}")
        df = D.leer_archivo(fuente)
        nombre = Path(fuente).name
    info = D.inspeccionar(df, nombre)
    if es_demo:
        info["instrumento"] = "MNQ (SINTÉTICO)"
    prep = D.preparar_sesiones(df)
    sel, dec = D.seleccionar_contrato(prep)
    dias = construir_dias(prep, dec)
    info["sesiones"] = len(dias)
    info["cambios_de_contrato"] = int(dec["cambio_contrato"].sum())
    return Datos(prep, dec, dias, info, es_demo, nombre)


def _a_csv(df: pd.DataFrame, ruta: Path):
    """CSV para Excel en español: separador ';' y coma decimal."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(ruta, sep=";", decimal=",", index=False, encoding="utf-8-sig")


def ops_para_csv(ops: pd.DataFrame) -> pd.DataFrame:
    o = ops.copy()
    for c in ("ts_entrada", "ts_salida"):
        t = pd.to_datetime(o[c]).dt.tz_localize("UTC")
        o[c + "_utc"] = t.dt.strftime("%Y-%m-%d %H:%M")
        o[c + "_ny"] = t.dt.tz_convert(ZONA_MERCADO).dt.strftime("%Y-%m-%d %H:%M")
        o = o.drop(columns=[c])
    o["fecha_sesion"] = pd.to_datetime(o["fecha_sesion"]).dt.strftime("%Y-%m-%d")
    o["lado"] = o["lado"].map({1: "COMPRA", -1: "VENTA"})
    return o


def evaluar(estrategia, dias, cfg=None):
    """Ejecuta, verifica el espejo contable y la inversa. Devuelve dict."""
    cfg = cfg or Configuracion()
    r = ejecutar(estrategia, dias, cfg)
    ver = ESP.verificar_espejo(r, cfg)
    inv = ejecutar(E.Inversa(estrategia), dias, cfg)
    ver_inv = ESP.verificar_espejo(inv, cfg)
    tabla_inv, res_inv = ESP.comparar_inversa(r, inv, cfg)
    return {"res": r, "espejo": ver, "inv": inv, "espejo_inv": ver_inv, "tabla_inv": tabla_inv, "res_inv": res_inv,
            "metricas": M.resumen(r.operaciones, len(dias)), "metricas_inv": M.resumen(inv.operaciones, len(dias))}


def seccion_datos(dat: Datos) -> str:
    i = dat.info
    filas = pd.DataFrame([{"campo": k, "valor": (", ".join(v) if isinstance(v, list) else v)} for k, v in i.items()])
    avisos = []
    if not i.get("contrato_identificado", True):
        avisos.append("El archivo no trae columna de contrato: es una serie continua cuyo método de empalme no consta. "
                      "No se puede saber qué vencimiento es cada vela; se trata como un único contrato 'CONTINUO'.")
    if i["sesiones"] < 120:
        avisos.append(f"Sólo {i['sesiones']} sesiones: sirve como PRUEBA FUNCIONAL del software, no para clasificar la rentabilidad de las estrategias.")
    dec = dat.decisiones.copy()
    dec["fecha_sesion"] = pd.to_datetime(dec["fecha_sesion"]).dt.strftime("%Y-%m-%d")
    cambios = dec[dec["cambio_contrato"]]
    return ("".join(f"<div class='aviso'>{INF.esc(a)}</div>" for a in avisos) + INF.tabla(filas) +
            "<h3>Selección de contrato por sesión</h3><p>Regla: en cada sesión se usa el contrato con más volumen en la sesión "
            "ANTERIOR (dato conocido antes de abrir). Nunca se suman volúmenes ni se mezclan precios de vencimientos distintos. "
            "Los niveles del día anterior se toman del MISMO contrato.</p>" +
            (INF.tabla(cambios) if len(cambios) else "<p class='sec'>Sin cambios de contrato en el periodo.</p>"))


def curvas_diarias(resultados: dict, fechas) -> tuple[list[str], dict]:
    eje = [pd.Timestamp(f).strftime("%d-%m-%y") for f in fechas]
    series = {}
    for nombre, ev in resultados.items():
        ops = ev["res"].operaciones
        d = ops.groupby("fecha_sesion")["pnl_neto"].sum() if len(ops) else pd.Series(dtype=float)
        acc, vals = 0.0, []
        for f in fechas:
            acc += float(d.get(pd.Timestamp(f), 0.0))
            vals.append(acc)
        series[nombre] = vals
    return eje, series


def recorrido(fuente="auto", salida: Path | None = None, cfg=None, log=print, extras=True) -> dict:
    cfg = cfg or Configuracion()
    salida = Path(salida or DIR_SALIDAS)
    salida.mkdir(parents=True, exist_ok=True)
    dat = cargar(fuente, log)
    log(f"Datos: {dat.info['filas']} velas, {dat.info['sesiones']} sesiones, {dat.info['primera_vela_utc']} -> {dat.info['ultima_vela_utc']}")
    from . import experimentos as X
    part = X.Particion(dat.dias, X.universo_de(dat.info, dat.dias))
    dias_inv = part.investigacion  # el periodo final queda fuera de TODO el recorrido
    log(f"Periodos: {part.rangos()}")
    resultados = {}
    for nombre in E.CATALOGO:
        resultados[nombre] = evaluar(E.crear(nombre), dias_inv, cfg)
        m = resultados[nombre]["metricas"]
        ok = (resultados[nombre]["espejo"]["estado"] == "OK").sum()
        log(f"  {nombre:16s} ops={m['operaciones']:3d} pnl={m['pnl_neto']:9.2f} espejo OK {ok}/{len(resultados[nombre]['espejo'])}")
    # ---------- exportación
    todas = pd.concat([ev["res"].operaciones for ev in resultados.values() if len(ev["res"].operaciones)], ignore_index=True) \
        if any(len(ev["res"].operaciones) for ev in resultados.values()) else pd.DataFrame()
    ruta_ops = salida / "operaciones.csv"
    _a_csv(ops_para_csv(todas) if len(todas) else todas, ruta_ops)
    esp = pd.concat([ev["espejo"].assign(estrategia=n) for n, ev in resultados.items()], ignore_index=True)
    _a_csv(esp, salida / "verificacion_espejo.csv")
    inv = pd.concat([ev["tabla_inv"].assign(estrategia=n) for n, ev in resultados.items() if len(ev["tabla_inv"])], ignore_index=True) \
        if any(len(ev["tabla_inv"]) for ev in resultados.values()) else pd.DataFrame()
    _a_csv(inv, salida / "inversa_vs_espejo.csv")
    _a_csv(dat.decisiones, salida / "decisiones_contrato.csv")
    (salida / "inspeccion_datos.json").write_text(json.dumps(dat.info, ensure_ascii=False, indent=2), encoding="utf-8")
    fallos_espejo = int((esp["estado"] != "OK").sum()) if len(esp) else 0
    # ---------- informe
    filas = []
    for n, ev in resultados.items():
        m, mi = ev["metricas"], ev["metricas_inv"]
        filas.append({"estrategia": n, "operaciones": m["operaciones"], "pnl_neto": m["pnl_neto"], "acierto_%": m["acierto_pct"],
                      "factor_beneficio": m["factor_beneficio"], "max_drawdown": m["max_drawdown"], "ops/día": m["ops_por_dia"],
                      "ambiguas_%": m["ambiguas_pct"], "espejo": f"{(ev['espejo']['estado'] == 'OK').sum()}/{len(ev['espejo'])}",
                      "pnl_inversa": mi["operaciones"] and mi["pnl_neto"], "fiabilidad": m["fiabilidad"]})
    tabla_res = pd.DataFrame(filas)
    eje, series = curvas_diarias(resultados, [d.fecha for d in dias_inv])
    original = resultados["pivotes"]
    secciones = [
        ("Datos utilizados", seccion_datos(dat) + "<h3>Periodos</h3>" + INF.tabla(pd.DataFrame([part.rangos()])) +
         "<p>Todo este informe usa sólo desarrollo + validación. El periodo final está bloqueado: sólo se evalúa con "
         "<code>python -m tradinglab evaluar-final --confirmo</code> y cada acceso queda registrado.</p>"),
        ("Resumen de estrategias (mismo motor, mismos costes)",
         INF.tiles([("sesiones analizadas", len(dias_inv)), ("operaciones totales", len(todas)),
                    ("fallos del espejo contable", fallos_espejo),
                    ("comisión por lado", f"{cfg.costes.comision_lado} USD"), ("deslizamiento stop/mercado", f"{cfg.costes.slippage_ticks_stop} tick")]) +
         INF.grafico_lineas(eje, series) + INF.tabla(tabla_res) +
         "<p class='sec'>Ambiguas: operaciones en las que stop y objetivo cabían en la misma vela de 1 minuto; se resolvieron con la regla "
         f"'{cfg.reglas.ambiguedad}'. Límite: {cfg.reglas.max_operaciones_dia} operaciones/día, "
         f"{'una sola dirección por día' if cfg.reglas.una_direccion else 'ambas direcciones'}, cierre forzoso {cfg.reglas.hora_salida} NY.</p>"),
        ("Estrategia original (pivotes): operaciones y espejo contable",
         f"<p>{INF.esc(E.Pivotes.__doc__)}</p>" + INF.tabla(ops_para_csv(original['res'].operaciones) if len(original['res'].operaciones) else pd.DataFrame()) +
         "<h3>Espejo contable (recalculado sólo desde el libro de ejecuciones)</h3>" + INF.tabla(original["espejo"])),
        ("Inversa ejecutable frente al espejo", _seccion_inversa(resultados)),
    ]
    out = {"datos": dat, "particion": part, "resultados": resultados, "secciones": secciones, "salida": salida, "ruta_ops": ruta_ops,
           "fallos_espejo": fallos_espejo, "cfg": cfg}
    if extras:
        try:
            from . import avanzado
        except ImportError:
            avanzado = None
        if avanzado is not None:
            secciones.extend(avanzado.secciones_extra(dat, resultados, cfg, salida, log, part, dias_inv))
    ruta_html = salida / "informe.html"
    INF.guardar(ruta_html, INF.documento("TradingLab MNQ — informe de investigación", dat.es_demo, secciones,
                                         f"Fuente: {dat.fuente}. Generado con reglas de ejecución idénticas para todas las estrategias."))
    out["ruta_html"] = ruta_html
    log(f"Informe HTML: {ruta_html}")
    log(f"Operaciones CSV: {ruta_ops}")
    return out


def _seccion_inversa(resultados) -> str:
    partes = ["<p>El <b>espejo</b> es el resultado teórico de hacer exactamente lo contrario pagando costes "
              "(−bruto original − comisiones). La <b>inversa ejecutable</b> coloca órdenes reales en el mismo nivel y lado contrario: "
              "una compra stop se convierte en venta limitada, el objetivo original pasa a ser su stop y el stop original su objetivo. "
              "Con velas de 1 minuto se puede saber si un nivel se tocó, pero no el orden de dos niveles tocados en la misma vela.</p>"]
    filas = []
    for n, ev in resultados.items():
        r = ev["res_inv"]
        filas.append({"estrategia": n, "ops_original": r.get("operaciones_original", 0), "ops_inversa": r.get("operaciones_inversa", 0),
                      "pnl_original": r.get("pnl_original", 0.0), "pnl_espejo": r.get("pnl_espejo", 0.0),
                      "pnl_inversa_ejecutable": r.get("pnl_inversa", 0.0), "divergentes": r.get("divergentes", 0),
                      "coste_de_la_inversa_vs_espejo": r.get("coste_espejo_vs_ejecutable", 0.0)})
    partes.append(INF.tabla(pd.DataFrame(filas)))
    for n, ev in resultados.items():
        partes.append(f"<h3>{INF.esc(n)}</h3><div class='aviso'>{INF.esc(ev['res_inv'].get('texto', ''))}</div>")
        t = ev["tabla_inv"]
        if len(t):
            cols = ["n", "sid", "orden_original", "precio_orden", "entrada_original", "salida_original", "motivo_original",
                    "orden_inversa", "entrada_inversa", "salida_inversa", "motivo_inversa", "pnl_espejo", "pnl_inversa", "diferencia", "causa"]
            partes.append(f"<details><summary>Detalle operación por operación ({len(t)})</summary>{INF.tabla(t[cols])}</details>")
    return "".join(partes)

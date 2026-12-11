"""Importador masivo de MNQ (CSV o Parquet, por año o por vencimiento).

* Reanudable: el estado se guarda tras CADA archivo en almacen/estado_importacion.json;
  si se interrumpe, al relanzarlo salta los archivos ya importados (misma firma).
* Detecta solapamientos entre archivos del mismo contrato y si sus precios coinciden.
* Genera cobertura.csv: cobertura real de cada archivo y periodos pendientes desde
  INICIO_OBJETIVO hasta la última vela que aparece en el CONTENIDO de los archivos.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pandas as pd

from . import datos as D
from .config import DIR_ALMACEN, DIR_SALIDAS

INICIO_OBJETIVO = pd.Timestamp("2019-05-01")
EXTENSIONES = (".csv", ".txt", ".parquet", ".pq", ".gz")


def _hay_pyarrow() -> bool:
    try:
        import pyarrow  # noqa: F401
        return True
    except ImportError:
        return False


def firma(ruta: Path) -> str:
    st = ruta.stat()
    h = hashlib.sha1(f"{st.st_size}".encode())
    with open(ruta, "rb") as f:
        h.update(f.read(1 << 20))
        if st.st_size > (1 << 20):
            f.seek(-(1 << 20), os.SEEK_END)
            h.update(f.read())
    return h.hexdigest()[:12]


def _ruta_estado(almacen: Path) -> Path:
    return almacen / "estado_importacion.json"


def leer_estado(almacen: Path = DIR_ALMACEN) -> dict:
    p = _ruta_estado(almacen)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"archivos": {}}


def _guardar_estado(est: dict, almacen: Path):
    p = _ruta_estado(almacen)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(est, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    os.replace(tmp, p)  # escritura atómica: un corte no deja el estado a medias


def _leer_cualquiera(ruta: Path, zona: str) -> pd.DataFrame:
    if ruta.name.endswith(".csv.gz"):
        return D.normalizar(pd.read_csv(ruta, sep=None, engine="python"), zona_si_ingenua=zona)
    return D.leer_archivo(ruta, zona_si_ingenua=zona)


def _escribir(df: pd.DataFrame, destino_base: Path) -> Path:
    if _hay_pyarrow():
        p = destino_base.with_suffix(".parquet")
        df.to_parquet(p, index=False)
    else:
        p = destino_base.with_suffix(".csv.gz")
        d = df.copy(); d["ts"] = d["ts"].astype("int64")
        d.to_csv(p, index=False, compression="gzip")
    return p


def _leer_almacenado(p: Path) -> pd.DataFrame:
    if p.suffix == ".parquet":
        return pd.read_parquet(p)
    d = pd.read_csv(p, compression="gzip")
    d["ts"] = pd.to_datetime(d["ts"], utc=True)
    return d


def importar(carpeta, almacen: Path = DIR_ALMACEN, zona_si_ingenua: str = "UTC", log=print,
             max_archivos: int | None = None, salida: Path = DIR_SALIDAS) -> dict:
    carpeta = Path(carpeta)
    almacen.mkdir(parents=True, exist_ok=True)
    est = leer_estado(almacen)
    archivos = sorted(p for p in carpeta.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONES
                      and not p.name.startswith("~"))
    if not archivos:
        log(f"No hay archivos CSV/Parquet en {carpeta}")
    hechos = saltados = errores = 0
    for p in archivos:
        if max_archivos is not None and hechos >= max_archivos:
            log("Parada solicitada (max_archivos): se reanudará en la próxima ejecución.")
            break
        clave = str(p.relative_to(carpeta))
        fz = firma(p)
        prev = est["archivos"].get(clave)
        if prev and prev.get("firma") == fz and prev.get("estado") == "ok" and Path(prev["salida"]).exists():
            saltados += 1
            continue
        try:
            df = _leer_cualquiera(p, zona_si_ingenua)
            info = D.inspeccionar(df, p.name)
            nombre_simbolo = df["symbol"].iloc[0] if df["symbol"].nunique() == 1 else "varios"
            if nombre_simbolo == D.SIN_CONTRATO:
                log(f"  aviso: {p.name} no trae columna de contrato; se marca como serie CONTINUO")
            dup = int(df.duplicated(["ts", "symbol"]).sum())
            df = df.drop_duplicates(["ts", "symbol"], keep="first")
            destino = _escribir(df, almacen / f"{p.stem.replace('.', '_')}__{fz}")
            est["archivos"][clave] = {"firma": fz, "estado": "ok", "salida": str(destino), "filas": int(len(df)),
                                      "duplicados_descartados": dup, "simbolos": info["contratos"],
                                      "primera_utc": info["primera_vela_utc"], "ultima_utc": info["ultima_vela_utc"],
                                      "sesiones": int(D.preparar_sesiones(df)["fecha_sesion"].nunique())}
            hechos += 1
            log(f"  importado {clave}: {len(df)} velas {info['primera_vela_utc'][:16]} -> {info['ultima_vela_utc'][:16]}")
        except Exception as e:  # se registra y se sigue con el resto
            est["archivos"][clave] = {"firma": fz, "estado": "error", "error": str(e), "salida": ""}
            errores += 1
            log(f"  ERROR en {clave}: {e}")
        _guardar_estado(est, almacen)
    solapes = detectar_solapes(est)
    est["solapes"] = solapes
    _guardar_estado(est, almacen)
    cob = cobertura(est, salida)
    log(f"Importación: {hechos} nuevos, {saltados} ya importados, {errores} con error, {len(solapes)} solapes. "
        f"Cobertura en {salida / 'cobertura.csv'}")
    return {"nuevos": hechos, "saltados": saltados, "errores": errores, "solapes": solapes, "cobertura": cob}


def detectar_solapes(est: dict) -> list[dict]:
    ok = {k: v for k, v in est["archivos"].items() if v.get("estado") == "ok"}
    claves = sorted(ok)
    res = []
    for i, a in enumerate(claves):
        for b in claves[i + 1:]:
            A, B = ok[a], ok[b]
            comunes = set(A["simbolos"]) & set(B["simbolos"])
            if not comunes:
                continue
            ini = max(pd.Timestamp(A["primera_utc"]), pd.Timestamp(B["primera_utc"]))
            fin = min(pd.Timestamp(A["ultima_utc"]), pd.Timestamp(B["ultima_utc"]))
            if ini > fin:
                continue
            da, db = _leer_almacenado(Path(A["salida"])), _leer_almacenado(Path(B["salida"]))
            m = da.merge(db, on=["ts", "symbol"], suffixes=("_a", "_b"))
            if len(m) == 0:
                continue
            distintos = int(((m["close_a"] - m["close_b"]).abs() > 1e-9).sum())
            res.append({"archivo_a": a, "archivo_b": b, "contratos": sorted(comunes), "desde_utc": str(m["ts"].min()),
                        "hasta_utc": str(m["ts"].max()), "velas_solapadas": int(len(m)), "cierres_distintos": distintos,
                        "accion": "se conserva la vela del archivo que va primero en orden alfabético"})
    return res


def cobertura(est: dict, salida: Path = DIR_SALIDAS) -> pd.DataFrame:
    filas = []
    fechas = set()
    ultima = None
    for k, v in sorted(est["archivos"].items()):
        if v.get("estado") != "ok":
            filas.append({"tipo": "archivo_con_error", "archivo": k, "detalle": v.get("error", "")})
            continue
        d = _leer_almacenado(Path(v["salida"]))
        f = D.preparar_sesiones(d)["fecha_sesion"]
        fechas |= set(pd.to_datetime(f.unique()))
        u = pd.Timestamp(v["ultima_utc"])
        ultima = u if ultima is None or u > ultima else ultima
        sol = [s for s in est.get("solapes", []) if k in (s["archivo_a"], s["archivo_b"])]
        filas.append({"tipo": "archivo", "archivo": k, "contratos": " ".join(v["simbolos"]), "desde_utc": v["primera_utc"],
                      "hasta_utc": v["ultima_utc"], "velas": v["filas"], "sesiones": v["sesiones"],
                      "duplicados_descartados": v.get("duplicados_descartados", 0),
                      "solapa_con": " | ".join((s["archivo_b"] if s["archivo_a"] == k else s["archivo_a"]) + f" ({s['velas_solapadas']} velas)" for s in sol)})
    if ultima is not None:
        esperadas = pd.bdate_range(INICIO_OBJETIVO, ultima.tz_convert(None).normalize())
        faltan = [d for d in esperadas if d not in fechas]
        # agrupa días hábiles consecutivos que faltan
        grupos, act = [], []
        for d in faltan:
            if act and (d - act[-1]).days > 3:
                grupos.append(act); act = []
            act.append(d)
        if act:
            grupos.append(act)
        for g in grupos:
            filas.append({"tipo": "pendiente", "archivo": "", "desde_utc": g[0].strftime("%Y-%m-%d"),
                          "hasta_utc": g[-1].strftime("%Y-%m-%d"), "sesiones": len(g),
                          "detalle": "posible festivo o día sin datos" if len(g) <= 1 else "periodo sin datos: falta importar"})
        filas.append({"tipo": "resumen", "archivo": "", "desde_utc": INICIO_OBJETIVO.strftime("%Y-%m-%d"),
                      "hasta_utc": str(ultima), "sesiones": len(fechas),
                      "detalle": f"fecha final tomada del contenido de los archivos; {len(faltan)} días hábiles sin datos"})
    tabla = pd.DataFrame(filas)
    salida.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(salida / "cobertura.csv", sep=";", index=False, encoding="utf-8-sig")
    return tabla


def cargar_almacen(almacen: Path = DIR_ALMACEN) -> pd.DataFrame:
    est = leer_estado(almacen)
    partes = [_leer_almacenado(Path(v["salida"])) for k, v in sorted(est["archivos"].items()) if v.get("estado") == "ok"]
    if not partes:
        raise D.ErrorDatos("El almacén está vacío: importa primero una carpeta con 'importar'.")
    df = pd.concat(partes, ignore_index=True)
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    return df.drop_duplicates(["ts", "symbol"], keep="first").sort_values(["ts", "symbol"]).reset_index(drop=True)

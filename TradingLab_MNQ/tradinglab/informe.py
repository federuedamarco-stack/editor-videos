"""Informe HTML autocontenido (sin internet, sin librerías de gráficos)."""
from __future__ import annotations

import html
import json
import math
from pathlib import Path

import pandas as pd

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
SERIES_OSC = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]

CSS = """
.viz-root{color-scheme:light;--surface-1:#ffffff;--surface-2:#f6f6f4;--text-primary:#191919;--text-secondary:#666666;
--grid:#e6e6e6;--borde:#dddddd;%s--ok:#008a17;--mal:#c62828;--aviso:#b26a00}
@media (prefers-color-scheme: dark){.viz-root{color-scheme:dark;--surface-1:#191919;--surface-2:#222222;--text-primary:#efefef;
--text-secondary:#9c9c9c;--grid:#333333;--borde:#3a3a3a;%s--ok:#0aac23;--mal:#eb6263;--aviso:#d28e05}}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--surface-1);color:var(--text-primary)}
.viz-root{max-width:1180px;margin:0 auto;padding:24px 20px 60px;background:var(--surface-1)}
h1{font-size:26px;margin:0 0 4px}h2{font-size:20px;margin:36px 0 10px;border-bottom:1px solid var(--borde);padding-bottom:6px}
h3{font-size:16px;margin:22px 0 8px}p,li{line-height:1.5;color:var(--text-primary)}.sec{color:var(--text-secondary);font-size:13px}
.demo{background:#f2a600;color:#191919;font-weight:700;padding:10px 14px;border-radius:6px;margin:12px 0;font-size:17px}
.aviso{border-left:4px solid var(--aviso);padding:8px 12px;background:var(--surface-2);margin:10px 0}
.okb{color:var(--ok);font-weight:600}.malb{color:var(--mal);font-weight:600}
table{border-collapse:collapse;width:100%%;font-size:12.5px;margin:6px 0 12px;font-variant-numeric:tabular-nums}
th,td{border-bottom:1px solid var(--borde);padding:4px 6px;text-align:right;white-space:nowrap}
th{background:var(--surface-2);position:sticky;top:0;text-align:right;font-weight:600}
td:first-child,th:first-child{text-align:left}.tw{max-height:420px;overflow:auto;border:1px solid var(--borde);border-radius:6px}
td.txt{text-align:left;white-space:normal;min-width:260px}
.tiles{display:flex;flex-wrap:wrap;gap:10px;margin:10px 0}.tile{background:var(--surface-2);border-radius:8px;padding:10px 14px;min-width:150px}
.tile b{display:block;font-size:20px}.tile span{font-size:12px;color:var(--text-secondary)}
.chart{position:relative}.chart svg{width:100%%;height:auto;display:block}
.tt{position:absolute;pointer-events:none;background:var(--surface-1);border:1px solid var(--borde);border-radius:6px;padding:6px 8px;
font-size:12px;display:none;box-shadow:0 2px 8px rgba(0,0,0,.15);white-space:nowrap}
.leyenda{display:flex;flex-wrap:wrap;gap:14px;font-size:12.5px;margin:4px 0 0}.leyenda i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:5px;vertical-align:middle}
details{margin:8px 0}summary{cursor:pointer;font-weight:600}
"""


def _vars():
    a = "".join(f"--series-{i + 1}:{c};" for i, c in enumerate(SERIES))
    b = "".join(f"--series-{i + 1}:{c};" for i, c in enumerate(SERIES_OSC))
    return CSS % (a, b)


def esc(x) -> str:
    return html.escape(str(x))


def fmt(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    if isinstance(v, bool):
        return "sí" if v else "no"
    if isinstance(v, float):
        if math.isinf(v):
            return "∞"
        return f"{v:,.2f}".replace(",", " ").replace(".", ",")
    if isinstance(v, pd.Timestamp):
        return v.strftime("%Y-%m-%d %H:%M") if (v.hour or v.minute) else v.strftime("%Y-%m-%d")
    return str(v)


def tabla(df: pd.DataFrame, max_filas: int = 400, txt_cols=("causa", "problemas", "detalle", "hipotesis", "decision", "texto", "nota")) -> str:
    if df is None or len(df) == 0:
        return "<p class='sec'>(sin filas)</p>"
    d = df.head(max_filas)
    cab = "".join(f"<th>{esc(c)}</th>" for c in d.columns)
    filas = []
    for r in d.itertuples(index=False):
        celdas = []
        for c, v in zip(d.columns, r):
            cls = " class='txt'" if c in txt_cols else ""
            if c == "estado" and v in ("OK", "FALLO"):
                v = f"<span class='{'okb' if v == 'OK' else 'malb'}'>{v}</span>"
                celdas.append(f"<td>{v}</td>")
                continue
            celdas.append(f"<td{cls}>{esc(fmt(v))}</td>")
        filas.append("<tr>" + "".join(celdas) + "</tr>")
    extra = f"<p class='sec'>Mostrando {max_filas} de {len(df)} filas; el resto está en los CSV.</p>" if len(df) > max_filas else ""
    return f"<div class='tw'><table><thead><tr>{cab}</tr></thead><tbody>{''.join(filas)}</tbody></table></div>{extra}"


def tiles(pares) -> str:
    return "<div class='tiles'>" + "".join(f"<div class='tile'><b>{esc(v)}</b><span>{esc(k)}</span></div>" for k, v in pares) + "</div>"


_CONT = [0]


def grafico_lineas(etiquetas_x: list[str], series: dict[str, list[float]], titulo_y: str = "USD") -> str:
    """Líneas con eje único, rejilla tenue, leyenda + etiqueta final directa y tooltip con cruz."""
    _CONT[0] += 1
    gid = f"g{_CONT[0]}"
    W, H, ml, mr, mt, mb = 1000, 340, 64, 150, 16, 34
    n = len(etiquetas_x)
    if n == 0 or not series:
        return "<p class='sec'>(sin datos para el gráfico)</p>"
    todos = [v for s in series.values() for v in s] + [0]
    lo, hi = min(todos), max(todos)
    if hi == lo:
        hi = lo + 1
    pad = (hi - lo) * 0.08
    lo, hi = lo - pad, hi + pad
    X = lambda i: ml + (W - ml - mr) * (i / max(n - 1, 1))
    Y = lambda v: mt + (H - mt - mb) * (1 - (v - lo) / (hi - lo))
    paso = 10 ** math.floor(math.log10((hi - lo) / 4))
    for m in (1, 2, 5, 10):
        if (hi - lo) / (paso * m) <= 6:
            paso *= m
            break
    out = [f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='Curva de resultados acumulados'>"]
    v = math.ceil(lo / paso) * paso
    while v <= hi:
        y = Y(v)
        out.append(f"<line x1='{ml}' x2='{W - mr}' y1='{y:.1f}' y2='{y:.1f}' stroke='var(--grid)' stroke-width='1'/>")
        out.append(f"<text x='{ml - 6}' y='{y + 4:.1f}' text-anchor='end' font-size='11' fill='var(--text-secondary)'>{v:,.0f}</text>")
        v += paso
    out.append(f"<line x1='{ml}' x2='{W - mr}' y1='{Y(0):.1f}' y2='{Y(0):.1f}' stroke='var(--text-secondary)' stroke-width='1'/>")
    for j in sorted({0, n // 4, n // 2, 3 * n // 4, n - 1}):
        out.append(f"<text x='{X(j):.1f}' y='{H - 10}' text-anchor='middle' font-size='11' fill='var(--text-secondary)'>{esc(etiquetas_x[j])}</text>")
    finales = []
    for k, (nombre, vals) in enumerate(series.items()):
        col = f"var(--series-{k % 8 + 1})"
        pts = " ".join(f"{X(i):.1f},{Y(val):.1f}" for i, val in enumerate(vals))
        out.append(f"<polyline points='{pts}' fill='none' stroke='{col}' stroke-width='2' stroke-linejoin='round'/>")
        finales.append([Y(vals[-1]), nombre, vals[-1], col])
    finales.sort()
    ult = -99
    for f in finales:  # evita solapes de etiquetas finales
        f[0] = max(f[0], ult + 14)
        ult = f[0]
        out.append(f"<text x='{W - mr + 6}' y='{f[0] + 4:.1f}' font-size='11' fill='var(--text-primary)'>{esc(f[1][:16])} {f[2]:,.0f}</text>")
    out.append(f"<line class='cruz' x1='0' x2='0' y1='{mt}' y2='{H - mb}' stroke='var(--text-secondary)' stroke-dasharray='3 3' visibility='hidden'/>")
    out.append(f"<rect x='{ml}' y='{mt}' width='{W - ml - mr}' height='{H - mt - mb}' fill='transparent'/>")
    out.append("</svg>")
    ley = "".join(f"<span><i style='background:var(--series-{k % 8 + 1})'></i>{esc(nm)}</span>" for k, nm in enumerate(series))
    datos = json.dumps({"x": etiquetas_x, "s": {k: [round(v, 2) for v in vs] for k, vs in series.items()},
                        "ml": ml, "mr": mr, "W": W})
    js = f"""<script>(function(){{var r=document.getElementById('{gid}'),d={datos},sv=r.querySelector('svg'),
cz=sv.querySelector('.cruz'),tt=r.querySelector('.tt'),n=d.x.length;
sv.addEventListener('mousemove',function(e){{var b=sv.getBoundingClientRect(),px=(e.clientX-b.left)*d.W/b.width;
var i=Math.round((px-d.ml)/(d.W-d.ml-d.mr)*(n-1));if(i<0||i>=n){{tt.style.display='none';cz.setAttribute('visibility','hidden');return;}}
var x=d.ml+(d.W-d.ml-d.mr)*(i/Math.max(n-1,1));cz.setAttribute('x1',x);cz.setAttribute('x2',x);cz.setAttribute('visibility','visible');
var h='<b>'+d.x[i]+'</b>',k=0;for(var s in d.s){{k++;h+='<br><i style="display:inline-block;width:10px;height:3px;background:var(--series-'+(((k-1)%8)+1)+')"></i> '+s+': '+d.s[s][i].toLocaleString('es-ES')+' {esc(titulo_y)}';}}
tt.innerHTML=h;tt.style.display='block';var lx=(e.clientX-b.left)+14;if(lx>b.width-220)lx-=240;tt.style.left=lx+'px';tt.style.top=(e.clientY-b.top+10)+'px';}});
sv.addEventListener('mouseleave',function(){{tt.style.display='none';cz.setAttribute('visibility','hidden');}});}})();</script>"""
    return f"<div class='chart' id='{gid}'>{''.join(out)}<div class='tt'></div></div><div class='leyenda'>{ley}</div>{js}"


def documento(titulo: str, es_demo: bool, secciones: list[tuple[str, str]], subtitulo: str = "") -> str:
    banner = ("<div class='demo'>DEMOSTRACIÓN — datos SINTÉTICOS generados para probar el software. "
              "Ningún resultado de esta página describe el mercado real.</div>") if es_demo else ""
    indice = "".join(f"<li><a href='#s{i}'>{esc(t)}</a></li>" for i, (t, _) in enumerate(secciones))
    cuerpo = "".join(f"<h2 id='s{i}'>{esc(t)}</h2>{h}" for i, (t, h) in enumerate(secciones))
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(titulo)}</title><style>{_vars()}</style></head><body><div class="viz-root">
<h1>{esc(titulo)}</h1><p class="sec">{esc(subtitulo)}</p>{banner}
<details open><summary>Contenido</summary><ol>{indice}</ol></details>{cuerpo}
<p class="sec" style="margin-top:40px">Generado por TradingLab MNQ. Esto es investigación, no asesoramiento financiero: un backtest no garantiza resultados futuros.</p>
</div></body></html>"""


def guardar(ruta: Path, contenido: str):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(contenido, encoding="utf-8")

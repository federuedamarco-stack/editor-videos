"""DNSYS X1 · V5 «A la carrera» · proyecto HyperFrames (1080x1920): subtítulos, bloques de cada plano detalle y cierre + sfx.json.
  python dn_graficos_v5.py             → pantalla final con el logo de siempre
  NAVIDAD=1 python dn_graficos_v5.py   → la misma pantalla final, con el gorro de Navidad en el logo
Mismo sistema que la V4: cuando habla a cámara, subtítulo cerca de su cara (nunca encima); cuando nombra una pieza, corte a su plano detalle y un bloque debajo:
contexto en tinta y la palabra clave en lima, que entra justo cuando la dice. Las carreras y el título del arranque van en el vídeo base (dn_carreras_v5.py)."""
import html, json, os, re, shutil, wave
import numpy as np
from PIL import ImageFont
from dn_edl import *

CFG = VERS["V5"]; D = f"{PROJ}/{CFG['dir']}"; G, WK = f"{D}/graficos", f"{D}/trabajo"
PL = json.load(open(f"{WK}/plan.json", encoding="utf-8")); SEGS, PIECES = PL["segs"], PL["pieces"]
SCN = {s["n"]: s for s in PL["scenes"]}; E = lambda n: round(SCN[n]["end"] * FPS) / FPS
os.makedirs(f"{G}/compositions", exist_ok=True); os.makedirs(f"{G}/assets/fonts", exist_ok=True)
ESTILO = f"{PROJ}/../../Mi estilo"
for a, b in ((f"{ESTILO}/tipografias/bebas-neue-400.woff2", "fonts"), (f"{ESTILO}/tipografias/figtree-700.woff2", "fonts"), (f"{ESTILO}/tipografias/figtree-800.woff2", "fonts"), (f"{PROJ}/{VERS['V3']['dir']}/graficos/assets/gsap.min.js", "")):
    if not os.path.isfile(f"{G}/assets/{b}/{os.path.basename(a)}"): shutil.copy(a, f"{G}/assets/{b}")
if not os.path.isdir(f"{G}/assets/logos"): shutil.copytree(f"{PROJ}/{VERS['V3']['dir']}/graficos/assets/logos", f"{G}/assets/logos")

# el logo con gorro es 50 px más alto solo por arriba: subiéndolo esos 50 px, la palabra EXOMOV, el lema y la web quedan justo donde estaban
LOGO, LOGO_Y = ("exomov-logo-blanco-gorro-navidad.png", -106) if os.environ.get("NAVIDAD") else ("exomov-logo-blanco.png", -56)
shutil.copy(f"{ESTILO}/logos/{LOGO}", f"{G}/assets/logos/{LOGO}")

INK, LIME, PAPER, BORDER = "#121311", "#BEBD39", "#F6F6F1", "#3A3B35"
FONTS = """
@font-face { font-family: "Bebas Neue"; src: url("assets/fonts/bebas-neue-400.woff2") format("woff2"); font-weight: 400; }
@font-face { font-family: "Figtree"; src: url("assets/fonts/figtree-700.woff2") format("woff2"); font-weight: 700; }
@font-face { font-family: "Figtree"; src: url("assets/fonts/figtree-800.woff2") format("woff2"); font-weight: 800; }
"""
IN = 'ease: "power3.out"'                                                         # sin rebote
f3 = lambda x: f"{x:.3f}"
norm = lambda w: re.sub(r"[^\wáéíóúñü]", "", w.lower())

# ---------------------------------------------------------------- tiempos por palabra (whisper corregido con las pausas reales del audio)
_w = {}
def words(src):
    if src in _w: return _w[src]
    w = wave.open(f"{SCR}/a/IMG_{src}.wav"); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    h = int(sr * .01); k = int(sr * .03); db = 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(k) / k, "same"))[::h] + 1e-6)
    lo, hi = np.percentile(db, 10), np.percentile(db, 90); th = lo + 0.38 * (hi - lo); sil, i = [], 0
    while i < len(db):
        if db[i] < th:
            j = i
            while j < len(db) and db[j] < th: j += 1
            if j - i >= 12: sil.append((i / 100, j / 100))
            i = j
        else: i += 1
    out = []
    for q in (q for s in json.load(open(f"{PROJ}/scripts/transcripciones/IMG_{src}.json", encoding="utf-8"))["segments"] for q in s["words"]):
        s, e = q["start"], q["end"]
        for p, r in sil:
            if p - 0.15 <= s < r and e > r: s = r
            if p < e <= r and s < p: e = p
        out.append((q["word"].strip(), s, max(e, s + 0.05)))
    _w[src] = out
    return out

def phrase_words(ph):
    out = []
    for sg in (s for s in SEGS if s["ph"] == ph):
        for w, s, e in words(sg["src"]):
            if sg["a"] - 0.02 <= (s + e) / 2 <= sg["b"] + 0.02: out.append((w, sg["t0"] + max(s - sg["a"], 0), sg["t0"] + min(e, sg["b"]) - sg["a"]))
    return out

def at(ph, st):                                                                   # segundo del vídeo en que se oye el segundo st de la toma
    for s in (s for s in SEGS if s["ph"] == ph):
        if st <= s["b"] + 1e-6: return s["t0"] + max(st - s["a"], 0)
    raise ValueError((ph, st))

def cut(ph, st):                                                                  # fotograma exacto del corte (igual que dn_montaje.py)
    t = round((at(ph, st) - JCUT) * FPS) / FPS
    assert any(p["f"] == round(t * FPS) for p in PIECES), ("no hay corte en", ph, st, t)
    return t

ANTES = 0.012                                                                     # todo lo que cambia en un corte se programa 12 ms antes de su fotograma: así no asoma un fotograma tarde sobre el plano siguiente
piece_at = lambda t: [p for p in PIECES if p["f"] <= t * FPS + 1e-6][-1]

# ---------------------------------------------------------------- subtítulos (lo que dice hablando a cámara). «#» = lo dice el bloque del plano detalle
CAP = {
    "volumen": "Su superficie|y su volumen|#es mucho más pequeñito",
    "rapido_c": "es un equipo|que se coloca|también muy *rápido*|#en la cadera",
    "anclajes": "tiene un *anclaje*|#en la cadera|#y estos anclajes|#para las rodillas", "ruedas": "Que permiten hacer un|#ajuste rápido|#con estas ruedas laterales",
    "espalda": "se enciende y se *apaga*|#con un botón que está en la espalda", "mas": "Con el lado derecho|#hay un más en el que se va subiendo de potencia",
    "menos_c": "Y en el lado izquierdo|#un menos", "resist_c": "O incluso entra|en el modo *resistencia*|#para hacer entrenamientos|#y que cueste más mover las piernas",
    "z1_c": "Y el X1|también es *compatible*|#con el Z1 el modelo de DNSYS que tiene para las rodillas",
    "sanas": "Este equipo está|pensado para|personas que|están *sanas*|es decir|#aquellos que son deportistas|#o lo han sido|#y que quieren seguir aguantando su ritmo",
}
ZONA = {"9988": (246, 196), "9995": (1236, 230), "9998": (1216, 230), "0007": (462, 220), "0001": (1250, 230), "0034": (246, 196)}      # (arriba, alto) de la franja libre de cada toma
ZONA_PH = {("ruedas", "9988"): (1462, 76)}                                        # aquí se incorpora: la cabeza recorre toda la parte de arriba; el hueco está debajo del anclaje
caps = []
for ph, spec in CAP.items():
    pw = phrase_words(ph); i = 0; grp = []
    if ph == "menos_c": assert norm(pw[-1][0]) == "en"; pw.pop()                  # la frase se corta en «menos»; whisper ya da por empezado el «en» siguiente
    for g in spec.split("|"):
        ver = not g.startswith("#"); items = []
        for tk in g.lstrip("#").split():
            w = FIX.get(pw[i][0].lower(), pw[i][0]); tx = tk.strip("*")
            assert norm(w) == norm(tx), (ph, tx, pw[i])
            items.append({"w": tx, "key": tk.startswith("*"), "t": pw[i][1], "e": pw[i][2]}); i += 1
        grp.append((ver, items))
    assert i == len(pw), (ph, "sobran", pw[i:])
    caps += [{"ph": ph, "items": g, "s": g[0]["t"], "e": g[-1]["e"], "ver": v} for v, g in grp]
caps.sort(key=lambda c: c["s"])
for k, c in enumerate(caps):
    nx = caps[k + 1]["s"] if k + 1 < len(caps) else END_AT
    p = piece_at(c["s"] + 0.06); fin = (p["f"] + p["n"]) / FPS - ANTES                    # el subtítulo se va, como tarde, con el corte de su plano
    c["s"] = max(c["s"] - 0.03, p["f"] / FPS); c["end"] = min(c["e"] + 0.45, nx - 0.03, fin) if fin > c["e"] - 0.25 else min(c["e"] + 0.45, nx - 0.03)
    c["src"] = p["src"]
caps = [c for c in caps if c["ver"]]
breves = [(c["ph"], " ".join(i["w"] for i in c["items"]), round(c["end"] - c["s"], 2)) for c in caps if c["end"] - c["s"] < 0.37]

cap_html, cap_js = [], []
for i, c in enumerate(caps):
    top, h = ZONA_PH.get((c["ph"], c["src"])) or ZONA[c["src"]]
    linea = lambda key: "".join(f'<span id="w{i}-{k}" class="{"k" if key else "w"}">{html.escape(x["w"])}</span>' for k, x in enumerate(c["items"]) if x["key"] == key)
    inner = "".join(f'<div class="line">{q}</div>' for q in (linea(False), linea(True)) if q)
    cap_html.append(f'<div id="cap-{i}" class="cap clip" data-layout-allow-overlap data-start="{f3(c["s"])}" data-duration="{f3(c["end"] - c["s"])}" data-track-index="1" style="top:{top}px;height:{h}px">{inner}</div>')
    for k, x in enumerate(c["items"]):
        t = max(c["s"], x["t"] - 0.03); room = c["end"] - t - 0.03; y, d = (22, 0.26) if x["key"] else (12, 0.18)
        cap_js.append(f'ctl.fromTo("#w{i}-{k}", {{ opacity: 0, y: {y} }}, {{ opacity: 1, y: 0, duration: {f3(min(d, max(room, 0.08)))}, {IN} }}, {f3(t)});')

def comp(id_, css, body, js, var):
    return f"""<!doctype html>
<html lang="es"><head><meta charset="UTF-8" /></head>
  <body>
    <template>
      <style>{FONTS}{css}
      </style>
      <div id="{id_}-root" data-composition-id="{id_}" data-width="1080" data-height="1920" data-duration="{DUR}">
        {chr(10).join(body)}
      </div>
      <script>
        const {var} = gsap.timeline({{ paused: true }});
        {chr(10).join(js)}
        window.__timelines["{id_}"] = {var};
      </script>
    </template>
  </body>
</html>
"""

captions = comp("captions", f"""
        #captions-root {{ position: absolute; inset: 0; }}
        #captions-root .cap {{ position: absolute; left: 75px; width: 860px; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }}
        #captions-root .line {{ display: flex; flex-wrap: wrap; justify-content: center; align-items: baseline; gap: 0 16px; max-width: 100%; }}
        #captions-root .line + .line {{ margin-top: 10px; }}
        #captions-root .w {{ display: inline-block; font-family: "Figtree", sans-serif; font-weight: 800; font-size: 64px; line-height: 1.08; color: {PAPER};
              text-shadow: 0 0 40px rgba(18,19,17,.8), 0 0 20px rgba(18,19,17,.8), 0 0 8px rgba(18,19,17,.75), 0 2px 5px rgba(18,19,17,.9); }}
        #captions-root .k {{ display: inline-block; font-family: "Bebas Neue", sans-serif; font-weight: 400; font-size: 116px; line-height: .86; text-transform: uppercase; color: {INK}; background: {LIME}; border-radius: 18px; padding: 16px 26px 4px; }}""",
    cap_html, cap_js, "ctl")

# ---------------------------------------------------------------- bloques de los planos detalle
H, J, SFX = [], [], []
def sfx(name, t, db, mx=None): SFX.append({"file": f"{SCR}/sfx/{name}.wav", "t": round(max(t, 0), 3), "db": db, **({"max": mx} if mx else {})})
B1000 = ImageFont.truetype(f"{ESTILO}/tipografias/bebas-neue-400.woff2", 1000)
cabe = lambda t, w=792, tope=210: min(tope, int(1000 * w / B1000.getlength(t.upper())))                                      # la palabra clave llena el ancho sin pasar de 860 px
ICO = {"larga": '<i class="bar"></i>', "doble": '<i class="dot"></i><i class="dot"></i>', "corto": '<i class="dot"></i>'}
def bloque(id_, t0, t1, cab, claves=(), top=1212, tope=210, cab_px=84, clic=-23, lado=""):
    """cab = contexto en tinta (entra con el corte) · claves = [(texto, segundo en que la dice, fin)]: bloque lima · lado="izq": bloque compacto a la izquierda, para no tapar el exoesqueleto"""
    t0, t1 = max(t0 - ANTES, 0), t1 - ANTES; cl = "bk izq" if lado == "izq" else "bk"
    H.append(f'<div id="b-{id_}" class="{cl} clip" data-start="{f3(t0)}" data-duration="{f3(t1 - t0)}" data-track-index="1" style="top:{top}px"><span class="h" id="h-{id_}" style="font-size:{cab_px}px">{ICO.get(id_, "")}{cab}</span></div>')
    if t0 > 0: J.append(f'gtl.fromTo("#h-{id_}", {{ opacity: 0, y: 22 }}, {{ opacity: 1, y: 0, duration: 0.18, {IN} }}, {f3(t0)});')
    if not claves: return
    alto = round(cab_px * .9 + 18 + 4 + 10); px = min(cabe(c[0], tope=tope) for c in claves)
    for k, (tx, t, fin) in enumerate(claves):
        if k == 0: t = max(min(t - 0.04, (fin or t1) - 0.85), t0 + 0.1)           # con la palabra, pero con 0,85 s en pantalla siempre que el plano lo permita
        else: t -= ANTES
        fin = fin and fin - ANTES
        H.append(f'<div id="l-{id_}{k}" class="{cl} clip" data-start="{f3(t)}" data-duration="{f3((fin or t1) - t)}" data-track-index="2" style="top:{top + alto}px"><span class="l" id="k-{id_}{k}" style="font-size:{px}px">{tx}</span></div>')
        J.append(f'gtl.fromTo("#k-{id_}{k}", {{ opacity: 0, y: 34 }}, {{ opacity: 1, y: 0, duration: 0.24, {IN} }}, {f3(t)});')
        if clic: sfx("uiclick", t, clic, 0.3)

bloque("ligero", at("ligero_c", 6.70), cut("volumen", 10.52), "Un exoesqueleto", [("Ligero", at("ligero_c", 7.48), None)])
bloque("pequenito", cut("volumen", 11.82), E("ligero"), "Mucho más", [("Pequeñito", at("volumen", 12.46), None)], top=250)
c1, c2 = cut("usar_p", 10.54), cut("usar_p", 11.22)
bloque("usar", cut("usar_p", 9.37), E("usar"), "Se puede usar", [("Andando", at("usar_p", 9.82), c1), ("Corriendo", c1, c2), ("En bicicleta", c2, None)])
bloque("cadera", cut("rapido_c", 17.30), cut("velcro", 19.91), "En la", [("Cadera", at("rapido_c", 17.50), None)])
bloque("velcro", cut("velcro", 19.91), cut("velcro", 22.58), "Va con", [("Velcro", at("velcro", 20.24), None)])
bloque("tallas", cut("velcro", 22.58), E("cadera"), "Diferentes", [("Tallas", at("velcro", 23.50), None)])
bloque("anclaje", cut("anclajes", 33.85), cut("anclajes", 34.50), "Anclaje de", [("Cadera", at("anclajes", 34.00), None)])
bloque("anclajes", cut("anclajes", 34.50), cut("anclajes", 36.62), "Y estos", [("Anclajes", at("anclajes", 34.84), None)])
bloque("rodillas", cut("anclajes", 36.62), cut("ruedas", 38.22), "Para las", [("Rodillas", at("anclajes", 36.92), None)])
bloque("ajuste", cut("ruedas", 39.18), cut("ruedas", 40.33), "Ajuste", [("Rápido", at("ruedas", 39.70), None)])
bloque("ruedas", cut("ruedas", 40.33), E("anclajes"), "Con estas", [("Ruedas laterales", at("ruedas", 40.62), None)])
bloque("boton", cut("espalda", 3.30), cut("encender", 1.83), "Con un botón", [("En la espalda", at("espalda", 3.82), None)])
bloque("larga", cut("encender", 1.83), cut("play", 4.83), "Pulsación larga", [("Encender", at("encender", 2.98), None)])
bloque("doble", cut("play", 4.83), cut("play", 5.64), "Doble clic")
bloque("play", cut("play", 5.64), cut("pausa", 7.24), "Poner en", [("Play", at("play", 6.38), None)], tope=190, cab_px=64, lado="izq")
bloque("corto", cut("pausa", 7.24), cut("pausa", 8.36), "Clic corto")
bloque("pausa", cut("pausa", 8.36), E("boton"), "Poner en", [("Pausa", at("pausa", 8.86), None)], tope=190, cab_px=64, lado="izq")
bloque("mas", cut("mas", 7.22), cut("menos_c", 10.06), "Lado derecho", [("Más potencia", at("mas", 7.56), None)])
bloque("menos", cut("menos_c", 10.78), E("potencia"), "Lado izquierdo", [("Menos potencia", at("menos_c", 10.92), None)])
bloque("entrena", cut("resist_c", 14.97), cut("resist_c", 16.64), "Para hacer", [("Entrenamientos", at("resist_c", 15.46), None)])
bloque("piernas", cut("resist_c", 16.64), E("resistencia"), "Cuesta más mover", [("Las piernas", at("resist_c", 17.42), None)])
bloque("z1", cut("z1_c", 4.16), cut("z1_c", 6.40), "Compatible con el", [("DNSYS Z1", at("z1_c", 4.30), None)])
bloque("z1rod", cut("z1_c", 6.40), E("z1"), "Para las", [("Rodillas", at("z1_c", 6.78), None)], top=240, tope=140, cab_px=64)
bloque("deport", cut("sanas", 4.94), at("sanas", 6.45), "Aquellos que son", [("Deportistas", at("sanas", 5.62), None)])
bloque("hansido", at("sanas", 6.45) + ANTES, at("sanas", 7.67), "Deportistas", [("O lo han sido", at("sanas", 6.52), None)])
bloque("ritmo", at("sanas", 7.67) + ANTES, E("para quien"), "Seguir aguantando", [("Su ritmo", at("sanas", 8.26), None)])

# «o lo han sido» cruza el corte (las dos son la misma carrera) para que dé tiempo a leerlo
# pulsaciones del botón: se oyen tantos clics como da
for t in (at("encender", 2.22), at("play", 4.87), at("play", 5.05), at("pausa", 7.46)): sfx("uiclick", t, -19, 0.12)
# arranque y caja: golpe suave con el título y un toque por plano de la caja, a compás
sfx("impact", 0.0, -15); sfx("impact", 1.13, -20)
b = PL["beat"]
sfx("impact", b * 6, -21); sfx("uiclick", b * 9, -21, 0.3); sfx("impact", SCN["ligero"]["start"], -22)
sfx("riser", END_AT - 2.0, -28, 1.95); sfx("impact", END_AT, -17)

# cierre
H.append(f'<div id="endcard" class="end clip" data-start="{f3(END_AT - 0.04)}" data-duration="{f3(DUR - END_AT + 0.04)}" data-track-index="3"><img id="end-logo" src="assets/logos/{LOGO}" alt="ExoMov" /><div id="end-claim">Libertad de movimiento</div><div id="end-web">exomov.com</div></div>')
J += [f'gtl.fromTo("#endcard", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.16, ease: "power2.out" }}, {f3(END_AT - 0.04)});', f'gtl.fromTo("#end-logo", {{ opacity: 0, y: 26 }}, {{ opacity: 1, y: 0, duration: 0.4, {IN} }}, {f3(END_AT + 0.05)});',
      f'gtl.fromTo("#end-claim", {{ opacity: 0, y: 22 }}, {{ opacity: 1, y: 0, duration: 0.36, {IN} }}, {f3(END_AT + 0.22)});', f'gtl.fromTo("#end-web", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.34, {IN} }}, {f3(END_AT + 0.36)});']

graphics = comp("graphics", f"""
        #graphics-root {{ position: absolute; inset: 0; font-family: "Bebas Neue", sans-serif; text-transform: uppercase; }}
        #graphics-root .bk {{ position: absolute; left: 75px; width: 860px; display: flex; justify-content: center; }}
        #graphics-root .bk.izq {{ justify-content: flex-start; }}
        #graphics-root .h {{ display: inline-flex; align-items: center; gap: 14px; background: rgba(18,19,17,.92); border: 2px solid {BORDER}; border-radius: 18px; color: {PAPER}; line-height: .9; padding: 14px 28px 4px; white-space: nowrap; }}
        #graphics-root .h i {{ display: block; height: 26px; border-radius: 999px; background: {PAPER}; margin-top: -10px; }}
        #graphics-root .h .bar {{ width: 74px; margin-right: 6px; }}
        #graphics-root .h .dot {{ width: 26px; }}
        #graphics-root .h .dot + .dot {{ margin-left: -4px; }}
        #graphics-root .l {{ display: inline-block; background: {LIME}; border-radius: 24px; color: {INK}; line-height: .86; padding: 24px 34px 8px; white-space: nowrap; }}
        #graphics-root .end {{ position: absolute; inset: 0; background: {INK}; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 44px; padding-bottom: 120px; text-transform: none; }}
        #end-logo {{ width: 640px; height: auto; margin-top: {LOGO_Y}px; }}
        #end-claim {{ max-width: 700px; font-size: 112px; line-height: .95; letter-spacing: .01em; text-transform: uppercase; color: {PAPER}; text-align: center; }}
        #end-web {{ font-family: "Figtree", sans-serif; font-weight: 700; font-size: 44px; color: {LIME}; letter-spacing: .01em; }}""", H, J, "gtl")

# ---------------------------------------------------------------- raíz: acercamiento suave (máx. 5 %) dentro de cada plano, nunca a saltos
zs, fin = [], 1.0
for k, p in enumerate(PIECES):
    t0, d = max(p["f"] / FPS - ANTES, 0), p["n"] / FPS; q = PIECES[k - 1] if k else None
    sigue = q and q["src"] == p["src"] and q.get("crop") == p.get("crop") and abs(q["in"] + q["n"] / FPS * q["sp"] - p["in"]) < .03                 # mismo plano partido en dos escenas: el movimiento no se reinicia
    a = fin if sigue else 1.0
    fin = a if p["src"].startswith("c_") else a + (min(0.035, 0.011 * d) if p["kind"] == "P" and not p.get("crop") else min(0.05, 0.02 * d))
    if k: zs.append(f'tl.set("#zoom", {{ scale: {a:.4f}, transformOrigin: "50% {38 if p["kind"] == "P" else 45}%" }}, {f3(t0)});')
    if fin != a: zs.append(f'tl.fromTo("#zoom", {{ scale: {a:.4f} }}, {{ scale: {fin:.4f}, duration: {f3(max(d - 0.002, .05))}, ease: "none", immediateRender: {"true" if k == 0 else "false"} }}, {f3(t0)});')
index = f"""<!doctype html>
<html lang="es" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="assets/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: {INK}; }}
      #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}
      #zoom {{ position: absolute; inset: 0; transform-origin: 50% 45%; }}
      #base {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
      .layer {{ position: absolute; inset: 0; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
      <div id="zoom"><video id="base" class="clip" src="assets/base.mp4" muted playsinline data-start="0" data-duration="{DUR}" data-track-index="0"></video></div>
      <div id="captions-host" class="layer" data-composition-id="captions" data-composition-src="compositions/captions.html" data-track-kind="captions" data-start="0" data-duration="{DUR}" data-track-index="2" data-width="1080" data-height="1920"></div>
      <div id="graphics-host" class="layer" data-composition-id="graphics" data-composition-src="compositions/graphics.html" data-start="0" data-duration="{DUR}" data-track-index="3" data-width="1080" data-height="1920"></div>
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      {(chr(10) + "      ").join(zs)}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
open(f"{G}/index.html", "w", encoding="utf-8").write(index)
open(f"{G}/compositions/captions.html", "w", encoding="utf-8").write(captions)
open(f"{G}/compositions/graphics.html", "w", encoding="utf-8").write(graphics)
json.dump(sorted(SFX, key=lambda e: e["t"]), open(f"{WK}/sfx.json", "w"), indent=1)
print("V5 · subtítulos", len(cap_html), "· bloques", len(H), "· sonidos", len(SFX), "· breves:", breves)
if __name__ == "__main__" and os.environ.get("VER"):
    for c in caps: print(f"  {c['s']:6.2f}–{c['end']:6.2f}  {c['src']}  " + " ".join(i["w"] for i in c["items"]))
    for h in H: print("  ", re.sub(r"<[^>]+>", " ", h).strip(), re.findall(r'data-(?:start|duration)="([\d.]+)"', h), re.findall(r"font-size:(\d+)px", h))

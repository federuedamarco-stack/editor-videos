"""DNSYS X1 en 60 segundos · proyecto HyperFrames (1080x1920) de cada versión: gancho, subtítulos, etiquetas, tarjetas y cierre + sfx.json.
  python dn_graficos.py V1|V2|V3
Sistema: arriba (240-600 px) la información, abajo la voz; las tarjetas nunca tapan la cara ni el equipo. Un solo elemento lima a la vez."""
import html, json, os, re, sys, wave
import numpy as np
from dn_edl import *

V = sys.argv[1]; CFG = VERS[V]; D = f"{PROJ}/{CFG['dir']}"; G, WK = f"{D}/graficos", f"{D}/trabajo"
PL = json.load(open(f"{WK}/plan.json", encoding="utf-8")); SEGS, PIECES = PL["segs"], PL["pieces"]
SCN = {s["n"]: s for s in PL["scenes"]}
os.makedirs(f"{G}/compositions", exist_ok=True)

INK, LIME, PAPER, MUTED, S2, BORDER = "#121311", "#BEBD39", "#F6F6F1", "#A9A99E", "#262723", "#3A3B35"
FONTS = """
@font-face { font-family: "Bebas Neue"; src: url("assets/fonts/bebas-neue-400.woff2") format("woff2"); font-weight: 400; }
@font-face { font-family: "Figtree"; src: url("assets/fonts/figtree-700.woff2") format("woff2"); font-weight: 700; }
@font-face { font-family: "Figtree"; src: url("assets/fonts/figtree-800.woff2") format("woff2"); font-weight: 800; }
"""
IN, OUT = 'ease: "power3.out"', 'ease: "power2.in"'                              # «asistir, no empujar»: sin rebote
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
            m = (s + e) / 2
            if sg["a"] - 0.02 <= m <= sg["b"] + 0.02: out.append((w, sg["t0"] + max(s - sg["a"], 0), sg["t0"] + min(e, sg["b"]) - sg["a"]))
    return out

def at(ph, st):
    for s in (s for s in SEGS if s["ph"] == ph):
        if st <= s["b"] + 1e-6: return s["t0"] + max(st - s["a"], 0)
    raise ValueError((ph, st))

def piece_at(t):
    return [p for p in PIECES if p["f"] <= t * FPS + 1e-6][-1]

CAP_TOP = {"P": (1260, 260), "9990": (1300, 230), "9991": (1330, 210), "9989": (1300, 230), "9993": (1350, 190), "9994": (1350, 190), "9996": (1385, 165),
           "0002": (1330, 210), "0003": (1330, 210), "0004": (1330, 210), "0034": (376, 230, 330, 140)}                    # (arriba, alto, izquierda, derecha)
# en estas frases el equipo está justo donde irían los subtítulos: suben a la banda libre de encima
CAP_ALT = {("ligero", "9988"): (300, 250), ("anclajes", "9993"): (376, 230), ("ruedas", "9988"): (1420, 150), ("z1", "0007"): (505, 190)}
CAP_FIRME = {("ligero", "9988"), ("z1", "0007")}   # fondo con fachada y ramas: sombra más densa
caps = []
for ph in dict.fromkeys(s["ph"] for s in SEGS):
    spec = PH[ph][1]
    if not spec: continue
    pw = phrase_words(ph); i = 0; grp = []
    for g in spec.split("|"):
        toks = g.split(); items = []
        for tk in toks:
            key = tk.startswith("*"); tx = tk.strip("*")
            assert i < len(pw), (ph, tk, pw)
            w = FIX.get(pw[i][0].lower(), pw[i][0])
            assert norm(w) == norm(tx), (ph, tx, pw[i])
            items.append({"w": tx, "key": key, "t": pw[i][1], "e": pw[i][2]}); i += 1
        grp.append(items)
    assert i == len(pw), (ph, "sobran", pw[i:])
    caps += [{"ph": ph, "items": g, "s": g[0]["t"], "e": g[-1]["e"]} for g in grp]
caps.sort(key=lambda c: c["s"])
for k, c in enumerate(caps):
    nx = caps[k + 1]["s"] if k + 1 < len(caps) else END_AT
    c["end"] = min(c["e"] + 0.45, nx - 0.01, END_AT - 0.05)
short = [(c["ph"], " ".join(i["w"] for i in c["items"]), round(c["end"] - c["s"], 2)) for c in caps if c["end"] - c["s"] < 0.39]

cap_html, cap_js = [], []
for i, c in enumerate(caps):
    p = piece_at((c["s"] + c["end"]) / 2); top, h, lf, rt = (*(CAP_ALT.get((c["ph"], p["src"])) or CAP_TOP["P" if p["kind"] == "P" else p["src"]]), 80, 150)[:4]
    small = "".join(f'<span id="w{i}-{k}" class="w">{html.escape(x["w"])}</span>' for k, x in enumerate(c["items"]) if not x["key"])
    big = "".join(f'<span id="w{i}-{k}" class="k">{html.escape(x["w"])}</span>' for k, x in enumerate(c["items"]) if x["key"])
    inner = (f'<div class="line">{small}</div>' if small else "") + (f'<div class="line">{big}</div>' if big else "")
    firme = " firme" if (c["ph"], p["src"]) in CAP_FIRME else ""
    cap_html.append(f'<div id="cap-{i}" class="cap{firme} clip" data-layout-allow-overlap data-start="{f3(c["s"])}" data-duration="{f3(c["end"] - c["s"])}" data-track-index="1" style="top:{top}px;height:{h}px;left:{lf}px;right:{rt}px">{inner}</div>')
    for k, x in enumerate(c["items"]):
        t = max(c["s"], x["t"] - 0.03); room = c["end"] - t - 0.03
        if x["key"]: cap_js.append(f'ctl.fromTo("#w{i}-{k}", {{ opacity: 0, y: 24, scale: .94 }}, {{ opacity: 1, y: 0, scale: 1, duration: {f3(min(0.32, max(room, 0.08)))}, {IN} }}, {f3(t)});')
        else: cap_js.append(f'ctl.fromTo("#w{i}-{k}", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: {f3(min(0.22, max(room, 0.08)))}, {IN} }}, {f3(t)});')

captions = f"""<!doctype html>
<html lang="es"><head><meta charset="UTF-8" /></head>
  <body>
    <template>
      <style>{FONTS}
        #captions-root {{ position: absolute; inset: 0; }}
        #captions-root .cap {{ position: absolute; left: 80px; right: 150px; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }}
        #captions-root .line {{ display: flex; flex-wrap: wrap; justify-content: center; align-items: baseline; gap: 0 16px; max-width: 100%; }}
        #captions-root .line + .line {{ margin-top: 10px; }}
        #captions-root .w {{ display: inline-block; font-family: "Figtree", sans-serif; font-weight: 800; font-size: 64px; line-height: 1.08; color: {PAPER};
              text-shadow: 0 0 22px rgba(18,19,17,.75), 0 4px 14px rgba(18,19,17,.75), 0 1px 3px rgba(18,19,17,.9); }}
        #captions-root .k {{ display: inline-block; font-family: "Bebas Neue", sans-serif; font-weight: 400; font-size: 164px; line-height: .9; letter-spacing: .01em; text-transform: uppercase; color: {LIME};
              text-shadow: 0 0 30px rgba(18,19,17,.7), 0 6px 20px rgba(18,19,17,.7), 0 2px 4px rgba(18,19,17,.75); }}
        #captions-root .firme .w, #captions-root .firme .k {{ text-shadow: 0 0 44px rgba(18,19,17,.85), 0 0 22px rgba(18,19,17,.85), 0 0 9px rgba(18,19,17,.8), 0 2px 5px rgba(18,19,17,.9); }}
      </style>
      <div id="captions-root" data-composition-id="captions" data-width="1080" data-height="1920" data-duration="{DUR}">
        {chr(10).join(cap_html)}
      </div>
      <script>
        const ctl = gsap.timeline({{ paused: true }});
        {chr(10).join(cap_js)}
        window.__timelines["captions"] = ctl;
      </script>
    </template>
  </body>
</html>
"""

# ---------------------------------------------------------------- gráficos y sonidos
H, J, SFX = [], [], []
def sfx(name, t, db, mx=None): SFX.append({"file": f"{SCR}/sfx/{name}.wav", "t": round(max(t, 0), 3), "db": db, **({"max": mx} if mx else {})})
def clip(id_, cls, t0, t1, inner, style="", track=1):
    H.append(f'<div id="{id_}" class="{cls} clip" data-start="{f3(t0)}" data-duration="{f3(t1 - t0)}" data-track-index="{track}" style="{style}">{inner}</div>')
def rise(sel, t0, t1, y=36):
    J.append(f'gtl.fromTo("{sel}", {{ opacity: 0, y: {y} }}, {{ opacity: 1, y: 0, duration: 0.4, {IN} }}, {f3(t0)});')
    J.append(f'gtl.to("{sel}", {{ opacity: 0, duration: 0.18, {OUT} }}, {f3(t1 - 0.18)});')
def pill(id_, t0, t1, txt, num=None, top=268, x=(80, 150)):
    n = f'<i class="num">{num}</i>' if num else ""
    clip(id_, "row0", t0, t1, f'<span class="pill">{n}{txt}</span>', f"top:{top}px;left:{x[0]}px;right:{x[1]}px"); rise(f"#{id_} .pill", t0, t1, 22)

# gancho: bloque lima con texto tinta (se lee igual sobre arena, césped o cielo) + «DNSYS X1 en 60 segundos»
h_end = SCN["gancho"]["end"] - 0.02; beat = PL["beat"]
if V == "V1":
    clip("hook", "hook right", 0.0, h_end, '<div id="hk0" class="hk v1">Todo cabe</div><div id="hk1" class="hk v1">aquí</div><div id="hks" class="hks">DNSYS X1 en 60 segundos</div>', "top:250px")
    J += [f'gtl.fromTo("#hk0", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.26, {IN} }}, 0.000);', f'gtl.fromTo("#hk1", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.3, {IN} }}, 0.140);',
          f'gtl.fromTo("#hks", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.34, {IN} }}, 0.420);']
    sfx("impact", 0.0, -15); sfx("uiclick", 0.70, -17, 0.3); sfx("whoosh", 0.95, -23)
elif V == "V2":
    for k, w in enumerate(CFG["hook"]):
        a, b = beat * 2 * k, (beat * 2 * (k + 1) if k < 2 else h_end)
        clip(f"hkw{k}", "hook left", a, b, f'<div id="hk{k}" class="hk mid">{w}</div>', "top:250px", 1)
        J.append(f'gtl.fromTo("#hk{k}", {{ opacity: 0, y: 26 }}, {{ opacity: 1, y: 0, duration: 0.2, {IN} }}, {f3(a)});')
        sfx("impact", a, -15 if k == 0 else -18)
    clip("hkb", "hook left", 0.0, h_end, '<div id="hks" class="hks three">DNSYS X1<br>en 60<br>segundos</div>', "top:450px", 2)
    J.append(f'gtl.fromTo("#hks", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.34, {IN} }}, 0.300);')
else:
    clip("hook", "hook duo", 0.0, h_end, '<div id="hk0" class="hk one">Así se pone</div><div id="hks" class="hks pair">DNSYS X1<br>en 60 s</div>', "top:250px")
    J += [f'gtl.fromTo("#hk0", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.28, {IN} }}, 0.000);', f'gtl.fromTo("#hks", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.34, {IN} }}, 0.420);']
    sfx("impact", 0.0, -15); sfx("whoosh", 1.45, -23)

E = lambda n: SCN[n]["end"]; B = lambda n: SCN[n]["start"]
if V == "V1":
    pill("t-anc", B("anclajes") + 0.15, E("anclajes") - 0.05, "Anclajes de cadera y rodillas")
if V == "V2":
    pill("t-mal", B("volumen") + 0.12, E("volumen") - 0.05, "Cabe en su maletín", x=(330, 140))
if V == "V3":
    pill("s1", B("caja") + 0.1, E("caja") - 0.03, "La caja", 1, x=(330, 140)); pill("s2", B("cadera") + 0.1, at("anclajes", 34.50) - 0.08, "Cadera", 2)
    pill("s3", at("anclajes", 34.50), E("rodillas") - 0.05, "Rodillas", 3)
    for t in (B("caja") + 0.08, B("cadera") + 0.08, at("anclajes", 34.50)): sfx("uiclick", t, -21, 0.3)

# un solo botón: la fila se enciende cuando la nombra
b0, b1 = at("espalda", 3.30), E("boton") - 0.05
num = '<i class="num">4</i>Encender · un solo botón' if V == "V3" else "Un solo botón · en la espalda"
rows = [("bar", "Pulsación larga", "enciende y apaga"), ("dot dot", "Doble clic", "play"), ("dot", "Clic corto", "pausa")]
ico = lambda k: "".join(f'<i class="{x}"></i>' for x in k.split())
clip("c-bot", "card", b0, b1, f'<div class="step">{num}</div>' + "".join(
    f'<div class="row" id="r{k}"><div class="hl" id="h{k}"></div><span class="ico">{ico(i)}</span><b>{a}</b><em>{b}</em></div>' for k, (i, a, b) in enumerate(rows)), "top:250px")
rise("#c-bot", b0, b1)
marks = [at("encender", 2.05), at("play", 4.87), at("pausa", 7.28)]
for k, t in enumerate(marks):
    J.append(f'gtl.fromTo("#r{k}", {{ opacity: 0.55 }}, {{ opacity: 1, duration: 0.16, ease: "none" }}, {f3(t)});')
    J.append(f'gtl.fromTo("#h{k}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.16, {IN} }}, {f3(t)});')
    J.append(f'gtl.fromTo("#r{k} b, #r{k} em", {{ color: "{PAPER}" }}, {{ color: "{INK}", duration: 0.16, ease: "none" }}, {f3(t)});')
    J.append(f'gtl.fromTo("#r{k} .ico i", {{ backgroundColor: "{PAPER}" }}, {{ backgroundColor: "{INK}", duration: 0.16, ease: "none" }}, {f3(t)});')
    if k < 2:
        n = marks[k + 1]
        J.append(f'gtl.to("#h{k}", {{ opacity: 0, duration: 0.16, ease: "none" }}, {f3(n)});')
        J.append(f'gtl.to("#r{k} b, #r{k} em", {{ color: "{PAPER}", duration: 0.16, ease: "none" }}, {f3(n)});')
        J.append(f'gtl.to("#r{k} .ico i", {{ backgroundColor: "{PAPER}", duration: 0.16, ease: "none" }}, {f3(n)});')
sfx("uiclick", marks[0], -19, 0.3); sfx("uiclick", marks[1], -19, 0.12); sfx("uiclick", marks[1] + 0.16, -19, 0.12); sfx("uiclick", marks[2], -19, 0.12)

# potencia: + a su derecha (izquierda de la pantalla) y − a su izquierda
p0, p1 = at("modos", 4.86), E("potencia") - 0.05
if V == "V3": pill("s5", B("potencia") + 0.1, p0 - 0.02, "Potencia", 5)
else: pill("t-mod", at("modos", 2.48), p0 - 0.02, "Más o menos potencia" if V == "V2" else "Sin modos · solo potencia")
lab = '<div class="step"><i class="num">5</i>Potencia</div>' if V == "V3" else '<div class="step">Potencia</div>'
clip("c-pot", "card", p0, p1, lab + '<div class="cells"><div class="cell"><div class="hl" id="hp"></div><div class="sym" id="sp">+</div><div class="ct" id="cp"><b>Lado derecho</b><em>sube la potencia</em></div></div>'
     '<div class="cell"><div class="hl" id="hm"></div><div class="sym" id="sm">−</div><div class="ct" id="cm"><b>Lado izquierdo</b><em>baja la potencia</em></div></div></div>', "top:250px")
rise("#c-pot", p0, p1)
tp, tm = at("mas", 7.36), at("menos", 10.72)
for s, t in (("p", tp), ("m", tm)):
    J.append(f'gtl.fromTo("#h{s}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.18, {IN} }}, {f3(t)});')
    J.append(f'gtl.fromTo("#s{s}, #c{s} b, #c{s} em", {{ color: "{PAPER}" }}, {{ color: "{INK}", duration: 0.18, ease: "none" }}, {f3(t)});')
    sfx("uiclick", t, -19, 0.3)
J.append(f'gtl.to("#hp", {{ opacity: 0, duration: 0.18, ease: "none" }}, {f3(tm)});'); J.append(f'gtl.to("#sp, #cp b, #cp em", {{ color: "{PAPER}", duration: 0.18, ease: "none" }}, {f3(tm)});')

if "resistencia" in SCN:
    r0, r1 = at("resist", 13.66), E("resistencia") - 0.05
    clip("c-res", "card lime", r0, r1, '<div class="step">Para entrenar</div><div class="title">Modo resistencia</div><div class="sub">Cuesta más mover las piernas</div>', "top:250px"); rise("#c-res", r0, r1); sfx("whoosh", r0 - 0.05, -23)
z0, z1 = at("z1", 3.30), E("z1") - 0.05
clip("c-z1", "card", z0, z1, '<div class="step">DNSYS Z1 · exoesqueleto de rodilla</div><div class="title">Compatible con <span class="chip">Z1</span></div>', "top:250px"); rise("#c-z1", z0, z1); sfx("whoosh", z0 - 0.05, -22)

for n, db in (("ligero", -24), ("potencia", -24), ("para quien", -24)):
    if n in SCN: sfx("whoosh", B(n) - 0.12, db)
sfx("riser", END_AT - 2.3, -27, 2.25); sfx("impact", END_AT, -17)

# cierre
clip("endcard", "end", END_AT - 0.04, DUR, '<img id="end-logo" src="assets/logos/exomov-logo-blanco.png" alt="ExoMov" /><div id="end-claim">Libertad de movimiento</div><div id="end-web">exomov.com</div>', "", 2)
J += [f'gtl.fromTo("#endcard", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.16, ease: "power2.out" }}, {f3(END_AT - 0.04)});', f'gtl.fromTo("#end-logo", {{ opacity: 0, y: 26 }}, {{ opacity: 1, y: 0, duration: 0.4, {IN} }}, {f3(END_AT + 0.05)});',
      f'gtl.fromTo("#end-claim", {{ opacity: 0, y: 22 }}, {{ opacity: 1, y: 0, duration: 0.36, {IN} }}, {f3(END_AT + 0.22)});', f'gtl.fromTo("#end-web", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.34, {IN} }}, {f3(END_AT + 0.36)});']

graphics = f"""<!doctype html>
<html lang="es"><head><meta charset="UTF-8" /></head>
  <body>
    <template>
      <style>{FONTS}
        #gfx-root {{ position: absolute; inset: 0; font-family: "Figtree", sans-serif; }}
        #gfx-root i, #gfx-root em {{ font-style: normal; }}
        #gfx-root .hook {{ position: absolute; left: 80px; right: 80px; display: flex; flex-direction: column; align-items: center; gap: 10px; font-family: "Bebas Neue", sans-serif; text-transform: uppercase; }}
        #gfx-root .hook.left {{ align-items: flex-start; }}
        #gfx-root .hook.right {{ align-items: flex-end; right: 136px; }}
        #gfx-root .hook.duo {{ flex-direction: row; align-items: stretch; right: 100px; }}
        #gfx-root .hk {{ background: {LIME}; color: {INK}; font-size: 214px; line-height: .86; letter-spacing: .005em; padding: 20px 34px 4px; border-radius: 22px; white-space: nowrap; }}
        #gfx-root .hk.v1 {{ font-size: 168px; padding: 18px 30px 2px; }}
        #gfx-root .hk.one {{ font-size: 156px; padding: 18px 26px 0; }}
        #gfx-root .hks {{ background: rgba(18,19,17,.9); border: 2px solid {BORDER}; color: {PAPER}; font-size: 76px; line-height: .92; letter-spacing: .01em; padding: 16px 26px 6px; border-radius: 20px; white-space: nowrap; }}
        #gfx-root .hk.mid {{ font-size: 190px; }}
        #gfx-root .hks.three {{ font-size: 72px; padding: 16px 28px 6px; }}
        #gfx-root .hks.pair {{ font-size: 72px; padding: 14px 22px 0; }}
        #gfx-root .row0 {{ position: absolute; left: 80px; right: 150px; display: flex; justify-content: center; }}
        #gfx-root .pill {{ display: inline-flex; align-items: center; gap: 18px; height: 78px; padding: 0 34px; border-radius: 999px; background: rgba(18,19,17,.9); border: 2px solid {BORDER}; color: {PAPER}; font-weight: 800; font-size: 38px; letter-spacing: .04em; text-transform: uppercase; white-space: nowrap; }}
        #gfx-root .num {{ display: inline-flex; align-items: center; justify-content: center; width: 52px; height: 52px; border-radius: 999px; background: {PAPER}; color: {INK}; font-weight: 800; font-size: 34px; letter-spacing: 0; }}
        #gfx-root .pill .num {{ margin-left: -18px; }}
        #gfx-root .card {{ position: absolute; left: 84px; right: 150px; padding: 32px 36px; border-radius: 28px; background: rgba(18,19,17,.9); border: 2px solid {BORDER}; color: {PAPER}; }}
        #gfx-root .card.lime {{ background: {LIME}; border-color: #828120; color: {INK}; }}
        #gfx-root .step {{ display: flex; align-items: center; gap: 16px; font-weight: 800; font-size: 32px; line-height: 1.05; letter-spacing: .05em; text-transform: uppercase; color: {MUTED}; }}
        #gfx-root .step .num {{ width: 46px; height: 46px; font-size: 30px; }}
        #gfx-root .lime .step {{ color: #2C2B0E; }}
        #gfx-root .title {{ font-family: "Bebas Neue", sans-serif; font-size: 116px; line-height: .92; letter-spacing: .01em; text-transform: uppercase; margin-top: 14px; white-space: nowrap; }}
        #gfx-root .chip {{ display: inline-block; background: {LIME}; color: {INK}; border-radius: 16px; padding: 10px 20px 0; margin-left: 6px; }}
        #gfx-root .sub {{ font-weight: 800; font-size: 40px; line-height: 1.15; margin-top: 6px; }}
        #gfx-root .row {{ position: relative; display: flex; align-items: center; height: 66px; margin-top: 8px; padding: 0 22px; font-size: 42px; border-radius: 16px; }}
        #gfx-root .row b {{ position: relative; font-weight: 800; }}
        #gfx-root .row em {{ position: relative; margin-left: auto; font-weight: 700; font-size: 38px; }}
        #gfx-root .hl {{ position: absolute; inset: 0; background: {LIME}; border-radius: 16px; }}
        #gfx-root .ico {{ position: relative; display: inline-flex; align-items: center; gap: 10px; width: 92px; }}
        #gfx-root .ico .bar {{ display: block; width: 64px; height: 22px; border-radius: 999px; background: {PAPER}; }}
        #gfx-root .ico .dot {{ display: block; width: 22px; height: 22px; border-radius: 999px; background: {PAPER}; }}
        #gfx-root .cells {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 18px; }}
        #gfx-root .cell {{ position: relative; height: 210px; border-radius: 20px; background: {S2}; overflow: hidden; }}
        #gfx-root .cell .hl {{ border-radius: 20px; }}
        #gfx-root .sym {{ position: absolute; left: 0; right: 0; top: 6px; text-align: center; font-weight: 800; font-size: 124px; line-height: .92; }}
        #gfx-root .ct {{ position: absolute; left: 0; right: 0; bottom: 16px; text-align: center; font-size: 34px; line-height: 1.12; }}
        #gfx-root .ct b {{ display: block; font-weight: 800; }}
        #gfx-root .ct em {{ display: block; font-weight: 700; font-size: 30px; }}
        #gfx-root .end {{ position: absolute; inset: 0; background: {INK}; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 44px; padding-bottom: 120px; }}
        #end-logo {{ width: 640px; height: auto; margin-top: -56px; }}
        #end-claim {{ max-width: 700px; font-family: "Bebas Neue", sans-serif; font-size: 112px; line-height: .95; letter-spacing: .01em; text-transform: uppercase; color: {PAPER}; text-align: center; }}
        #end-web {{ font-weight: 700; font-size: 44px; color: {LIME}; letter-spacing: .01em; }}
      </style>
      <div id="gfx-root" data-composition-id="graphics" data-width="1080" data-height="1920" data-duration="{DUR}">
        {chr(10).join(H)}
      </div>
      <script>
        const gtl = gsap.timeline({{ paused: true }});
        {chr(10).join(J)}
        window.__timelines["graphics"] = gtl;
      </script>
    </template>
  </body>
</html>
"""

# ---------------------------------------------------------------- raíz: acercamiento suave (máx. 5 %) dentro de cada plano, nunca a saltos
zs = []
for k, p in enumerate(PIECES):
    t0, d = p["f"] / FPS, p["n"] / FPS
    if p["sp"] > 3: a, b = 1.0, 1.0
    elif p["kind"] == "P": a, b = 1.0, 1.0 + min(0.035, 0.011 * d)
    else: a, b = 1.0, 1.0 + min(0.05, 0.02 * d)
    if k: zs.append(f'tl.set("#zoom", {{ scale: {a}, transformOrigin: "50% {38 if p["kind"] == "P" else 58}%" }}, {f3(t0)});')
    zs.append(f'tl.fromTo("#zoom", {{ scale: {a} }}, {{ scale: {b:.4f}, duration: {f3(max(d - 0.002, .05))}, ease: "none", immediateRender: {"true" if k == 0 else "false"} }}, {f3(t0)});')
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
      #zoom {{ position: absolute; inset: 0; transform-origin: 50% 58%; }}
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
print(V, "· subtítulos", len(cap_html), "· gráficos", len(H), "· sonidos", len(SFX), "· breves:", short)

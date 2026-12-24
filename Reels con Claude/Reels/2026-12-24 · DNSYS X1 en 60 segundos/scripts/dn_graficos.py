"""Genera el proyecto HyperFrames (1080x1920) del reel «DNSYS X1 en 60 segundos»: subtítulos, etiquetas, gancho (A/B/C) y cierre.
  python dn_graficos.py A|B|C   (cada gancho cambia solo el título y el vídeo de los primeros 3 s)"""
import json, re, html, sys

P = "/home/user/editor-videos/Reels con Claude/Reels/2026-12-24 · DNSYS X1 en 60 segundos"
G, T = f"{P}/graficos", f"{P}/trabajo"
TR = "/tmp/claude-0/s/570087887910/scratchpad/dn/t"
DUR = 60.0
PL = json.load(open(f"{T}/plan.json", encoding="utf-8"))
END_AT = round(PL["end_at"] + 0.1, 3)
HOOK_T = {"A": ("PEQUEÑO", "y ligero"), "B": ("ANDA · CORRE", "o pedalea"), "C": ("ASÍ SE PONE", "paso a paso")}
V = sys.argv[1] if len(sys.argv) > 1 else "A"
KEYS = {"ligero", "pequeños", "pequeñito", "rápido", "cadera", "velcro", "tallas", "rodillas", "encender", "play", "pausa", "potencia", "resistencia", "sanas", "bicicleta", "ruedas"}
INK, LIME, PAPER, S2, BORDER = "#121311", "#BEBD39", "#F6F6F1", "#262723", "#3A3B35"
FONTS = """
@font-face { font-family: "Bebas Neue"; src: url("assets/fonts/bebas-neue-400.woff2") format("woff2"); font-weight: 400; }
@font-face { font-family: "Figtree"; src: url("assets/fonts/figtree-700.woff2") format("woff2"); font-weight: 700; }
@font-face { font-family: "Figtree"; src: url("assets/fonts/figtree-800.woff2") format("woff2"); font-weight: 800; }
"""
ENTER, EXIT = 'ease: "power3.out"', 'ease: "power2.in"'
clean = lambda s: re.sub(r"[¿?¡!,.;:]", "", s)
f3 = lambda x: f"{x:.3f}"
norm = lambda w: re.sub(r"[^\wáéíóúñ]", "", w.lower())

# ---------------------------------------------------------------- subtítulos (palabras de whisper colocadas con el audio)
words = {}
def W(src):
    if src not in words:
        d = json.load(open(f"{TR}/IMG_{src}.json", encoding="utf-8"))
        words[src] = [(w["word"].strip(), w["start"], w["end"]) for s in d["segments"] for w in s["words"]]
    return words[src]
caps = []
for sg in PL["segs"]:
    items = [(w, sg["t0"] + max(ws, sg["a"]) - sg["a"], sg["t0"] + min(we, sg["b"]) - sg["a"]) for w, ws, we in W(sg["src"]) if we > sg["a"] + 0.05 and ws < sg["b"] - 0.05]
    grp = []
    def flush(g, key=False):
        if g: caps.append({"start": g[0][1], "end": g[-1][2] + (0.45 if key else 0.12), "key": key, "words": [{"w": x[0], "t": x[1]} for x in g]})
    for it in items:
        if norm(it[0]) in KEYS:
            flush(grp); grp = []; flush([it], True)
        else:
            grp.append(it)
            if len(grp) >= 4: flush(grp); grp = []
    flush(grp)
caps.sort(key=lambda c: c["start"])
for i in range(len(caps) - 1):
    caps[i]["end"] = min(caps[i]["end"], caps[i + 1]["start"] - 0.02)

cap_html, cap_js = [], []
for i, c in enumerate(caps):
    start, end = c["start"], min(c["end"], END_AT - 0.02)
    if start < PL["hook"] - 0.05 or start >= END_AT or end - start < 0.25:
        continue
    ws = [clean(w["w"]) for w in c["words"]]
    cls = "cap clip key" if c["key"] else "cap clip"
    spans = "".join(f'<span id="w{i}-{k}" class="w">{html.escape(w)}</span>' for k, w in enumerate(ws))
    cap_html.append(f'<div id="cap-{i}" class="{cls}" data-start="{f3(start)}" data-duration="{f3(end - start)}" data-track-index="1"><div class="line">{spans}</div></div>')
    if c["key"]:
        cap_js.append(f'ctl.fromTo("#cap-{i} .line", {{ opacity: 0, y: 26, scale: .94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.38, {ENTER} }}, {f3(start)});')
    else:
        for k, w in enumerate(c["words"]):
            cap_js.append(f'ctl.fromTo("#w{i}-{k}", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.3, {ENTER} }}, {f3(max(start, w["t"]))});')

captions = f"""<!doctype html>
<html lang="es"><head><meta charset="UTF-8" /></head>
  <body>
    <template>
      <style>{FONTS}
        #captions-root {{ position: absolute; inset: 0; }}
        #captions-root .cap {{ position: absolute; left: 80px; right: 150px; top: 1260px; height: 260px; display: flex; align-items: center; justify-content: center; text-align: center; }}
        #captions-root .line {{ display: flex; flex-wrap: wrap; justify-content: center; align-items: baseline; gap: 0 16px; max-width: 100%; }}
        #captions-root .w {{ display: inline-block; font-family: "Figtree", sans-serif; font-weight: 700; font-size: 62px; line-height: 1.1; color: {PAPER};
              text-shadow: 0 4px 18px rgba(18,19,17,.6), 0 1px 3px rgba(18,19,17,.7); }}
        #captions-root .key .w {{ font-family: "Bebas Neue", sans-serif; font-weight: 400; font-size: 168px; line-height: .92; letter-spacing: .01em; text-transform: uppercase; color: {LIME};
              text-shadow: 0 6px 24px rgba(18,19,17,.65), 0 2px 4px rgba(18,19,17,.6); }}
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

# ---------------------------------------------------------------- gráficos
g_html, g_js = [], []
def add(h, js): g_html.append(h); g_js.extend(js)
ha, hb = HOOK_T[V]
ht = PL["hook"]
add(f'<div id="hook" class="clip" data-start="0.150" data-duration="{f3(ht - 0.15)}" data-track-index="1"><div id="hook-a">{ha}</div><div id="hook-b">{hb}</div></div>',
    ['gtl.fromTo("#hook-a", { opacity: 0, y: 40, scale: .94 }, { opacity: 1, y: 0, scale: 1, duration: 0.42, ease: "power3.out" }, 0.150);',
     'gtl.fromTo("#hook-b", { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.36, ease: "power3.out" }, 0.700);',
     f'gtl.to("#hook", {{ opacity: 0, y: -24, duration: 0.2, ease: "power2.in" }}, {f3(ht - 0.25)});'])

SC = {s["name"]: s for s in PL["scenes"]}
def tag(id_, t0, t1, txt, top=1110):
    add(f'<div id="{id_}" class="tagrow clip" data-start="{f3(t0)}" data-duration="{f3(t1 - t0)}" data-track-index="1" style="top:{top}px"><span class="tag"><i class="dot"></i>{txt}</span></div>',
        [f'gtl.fromTo("#{id_} .tag", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.32, ease: "power3.out" }}, {f3(t0)});',
         f'gtl.to("#{id_} .tag", {{ opacity: 0, duration: 0.18, ease: "power2.in" }}, {f3(t1 - 0.18)});'])
def card(id_, t0, t1, inner, cls="card", top=1010):
    add(f'<div id="{id_}" class="{cls} clip" data-start="{f3(t0)}" data-duration="{f3(t1 - t0)}" data-track-index="1" style="top:{top}px">{inner}</div>',
        [f'gtl.fromTo("#{id_}", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.42, {ENTER} }}, {f3(t0)});',
         f'gtl.to("#{id_}", {{ opacity: 0, y: -24, duration: 0.2, {EXIT} }}, {f3(t1 - 0.2)});'])
def sg(i): return next(s for s in PL["segs"] if s["id"] == i)

tag("t-para", SC["para quien"]["start"] + 0.3, SC["para quien"]["start"] + 3.6, "Para personas sanas y deportistas", 1110)
tag("t-cad", SC["colocacion"]["start"] + 0.2, SC["colocacion"]["end"] - 0.1, "Se coloca en la cadera", 1110)
tag("t-anc", sg(7)["t0"] + 0.1, sg(9)["t0"] + sg(9)["dur"], "Anclajes de cadera y rodillas", 1110)
tag("t-rue", sg(10)["t0"] + 0.1, sg(10)["t0"] + sg(10)["dur"], "Ajuste rápido con ruedas", 1110)
b0 = sg(11)["t0"]
card("c-bot", b0 + 0.2, b0 + sg(11)["dur"] - 0.1,
     '<div class="step">Un solo botón · espalda</div><div class="rows"><div class="row"><b>Pulsada larga</b><span>encender · apagar</span></div>'
     '<div class="row"><b>Doble clic</b><span>play</span></div><div class="row"><b>Clic corto</b><span>pausa</span></div></div>', "card", 960)
p0 = sg(12)["t0"]
tag("t-mas", p0 + 3.9, p0 + 7.1, "Derecha: + potencia", 1110)
tag("t-menos", p0 + 7.2, p0 + 9.9, "Izquierda: − potencia", 1110)
r0 = sg(13)["t0"]
card("c-res", r0 + 0.1, r0 + sg(13)["dur"] - 0.05, '<div class="step">Para entrenar</div><div class="title">Modo resistencia</div>', "card lime", 1010)

add(f'<div id="endcard" class="clip" data-start="{f3(END_AT - 0.08)}" data-duration="{f3(DUR - END_AT + 0.08)}" data-track-index="2">'
    '<img id="end-logo" src="assets/logos/exomov-logo-blanco.png" alt="ExoMov" />'
    '<div id="end-claim">Libertad de movimiento</div><div id="end-web">exomov.com</div></div>',
    [f'gtl.fromTo("#endcard", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25, ease: "power2.out" }}, {f3(END_AT - 0.08)});',
     f'gtl.fromTo("#end-logo", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.4, {ENTER} }}, {f3(END_AT)});',
     f'gtl.fromTo("#end-claim", {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.36, {ENTER} }}, {f3(END_AT + 0.15)});',
     f'gtl.fromTo("#end-web", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.34, {ENTER} }}, {f3(END_AT + 0.25)});'])

graphics = f"""<!doctype html>
<html lang="es"><head><meta charset="UTF-8" /></head>
  <body>
    <template>
      <style>{FONTS}
        #gfx-root {{ position: absolute; inset: 0; font-family: "Figtree", sans-serif; }}
        #gfx-root .card {{ position: absolute; left: 80px; right: 150px; padding: 36px 40px; border-radius: 28px; background: rgba(18,19,17,.88); border: 2px solid {BORDER}; color: {PAPER}; }}
        #gfx-root .card.lime {{ background: {LIME}; border-color: #828120; color: {INK}; }}
        #gfx-root .step {{ font-weight: 700; font-size: 28px; line-height: 1; letter-spacing: .06em; text-transform: uppercase; color: {LIME}; }}
        #gfx-root .lime .step {{ color: #2C2B0E; }}
        #gfx-root .title {{ font-family: "Bebas Neue", sans-serif; font-size: 110px; line-height: .92; letter-spacing: .01em; text-transform: uppercase; margin-top: 10px; }}
        #gfx-root .rows {{ margin-top: 14px; display: grid; gap: 10px; }}
        #gfx-root .row {{ display: flex; justify-content: space-between; align-items: baseline; font-size: 40px; font-weight: 700; }}
        #gfx-root .row b {{ font-weight: 800; }}
        #gfx-root .row span {{ color: #A9A99E; font-size: 34px; }}
        #gfx-root .tagrow {{ position: absolute; left: 80px; right: 150px; display: flex; justify-content: center; }}
        #gfx-root .tag {{ display: inline-flex; align-items: center; gap: 14px; height: 56px; padding: 0 26px; border-radius: 999px; background: rgba(18,19,17,.88); border: 2px solid {BORDER};
              color: {PAPER}; font-weight: 700; font-size: 28px; letter-spacing: .06em; text-transform: uppercase; }}
        #gfx-root .tag .dot {{ width: 14px; height: 14px; border-radius: 999px; background: {LIME}; }}
        #hook {{ position: absolute; left: 40px; right: 40px; top: 330px; display: flex; flex-direction: column; align-items: center; font-family: "Bebas Neue", sans-serif; text-transform: uppercase; letter-spacing: .01em;
              text-shadow: 0 0 46px rgba(18,19,17,.7), 0 6px 22px rgba(18,19,17,.65), 0 2px 4px rgba(18,19,17,.55); }}
        #hook-a {{ font-size: 190px; line-height: .9; color: {LIME}; white-space: nowrap; }}
        #hook-b {{ font-size: 112px; line-height: .95; color: {PAPER}; white-space: nowrap; }}
        #endcard {{ position: absolute; inset: 0; background: {INK}; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 44px; padding-bottom: 120px; }}
        #end-logo {{ width: 640px; height: auto; margin-top: -56px; }}
        #end-claim {{ max-width: 700px; font-family: "Bebas Neue", sans-serif; font-size: 112px; line-height: .95; letter-spacing: .01em; text-transform: uppercase; color: {PAPER}; text-align: center; }}
        #end-web {{ font-weight: 700; font-size: 44px; color: {LIME}; letter-spacing: .01em; }}
      </style>
      <div id="gfx-root" data-composition-id="graphics" data-width="1080" data-height="1920" data-duration="{DUR}">
        {chr(10).join(g_html)}
      </div>
      <script>
        const gtl = gsap.timeline({{ paused: true }});
        {chr(10).join(g_js)}
        window.__timelines["graphics"] = gtl;
      </script>
    </template>
  </body>
</html>
"""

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
      #zoom {{ position: absolute; inset: 0; transform-origin: 50% 35%; }}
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
      tl.fromTo("#zoom", {{ scale: 1.05 }}, {{ scale: 1.0, duration: 0.7, ease: "power3.out", immediateRender: true }}, 0.0);
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
open(f"{G}/index.html", "w", encoding="utf-8").write(index)
open(f"{G}/compositions/captions.html", "w", encoding="utf-8").write(captions)
open(f"{G}/compositions/graphics.html", "w", encoding="utf-8").write(graphics)
print("ok", V, "· subtítulos", len(cap_html), "· gráficos", len(g_html), "· cierre", END_AT)

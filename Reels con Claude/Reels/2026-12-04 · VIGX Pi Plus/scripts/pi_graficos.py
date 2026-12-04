"""Pasada 3-4 · Genera el proyecto HyperFrames (1080x1920) del reel «VIGX H1 PRO en 60 segundos» (versión retención).
Estilo: Mi estilo/Reglas-de-estilo.md (ExoMov). Selectores literales, todo dentro de <template> en las subcomposiciones."""
import json, re, html

P = "/home/user/editor-videos/Reels con Claude/Reels/2026-12-04 · VIGX Pi Plus"
G, T = f"{P}/graficos", f"{P}/trabajo"
DUR = 60.0
END_AT = 57.50            # empieza el cierre
W9 = json.load(open("/tmp/claude-0/-home-user-editor-videos/d01835c0-842d-5f46-b60e-65aa20332005/scratchpad/pi/w9621.json", encoding="utf-8"))
VOZ = [tuple(v) for v in json.load(open(f"{T}/montaje.json", encoding="utf-8"))["voz"]]
KEYS = {"cadera", "motores", "espalda", "rodillas", "encendido", "play", "potencia"}
caps = []
for t0, a, b in VOZ:
    grp, items = [], []
    for w, ws, we in W9:
        if we > a and ws < b:
            items.append((w, t0 + max(ws, a) - a, t0 + min(we, b) - a))
    def flush(g, key=False):
        if g:
            caps.append({"start": g[0][1], "end": g[-1][2] + (0.45 if key else 0.12), "key": key, "words": [{"w": x[0], "t": x[1]} for x in g]})
    for it in items:
        if re.sub(r"[^\wáéíóúñ]", "", it[0].lower()) in KEYS:
            flush(grp); grp = []; flush([it], True)
        else:
            grp.append(it)
            if len(grp) >= 5: flush(grp); grp = []
    flush(grp)
caps.sort(key=lambda c: c["start"])
for i in range(len(caps) - 1):
    caps[i]["end"] = min(caps[i]["end"], caps[i + 1]["start"] - 0.02)

INK, LIME, PAPER, MUTED, S2, BORDER = "#121311", "#BEBD39", "#F6F6F1", "#A9A99E", "#262723", "#3A3B35"
FONTS = """
@font-face { font-family: "Bebas Neue"; src: url("assets/fonts/bebas-neue-400.woff2") format("woff2"); font-weight: 400; }
@font-face { font-family: "Figtree"; src: url("assets/fonts/figtree-700.woff2") format("woff2"); font-weight: 700; }
@font-face { font-family: "Figtree"; src: url("assets/fonts/figtree-800.woff2") format("woff2"); font-weight: 800; }
@font-face { font-family: "Figtree"; src: url("assets/fonts/figtree-500.woff2") format("woff2"); font-weight: 500; }
"""
ENTER = 'ease: "power3.out"'          # «asistir, no empujar»: sin rebote
EXIT = 'ease: "power2.in"'
clean = lambda s: re.sub(r"[¿?¡!,.;:]", "", s)
f3 = lambda x: f"{x:.3f}"

# ---------------------------------------------------------------- subtítulos
cap_html, cap_js = [], []
for i, c in enumerate(caps):
    start, end = c["start"], min(c["end"], END_AT - 0.02)
    if start >= END_AT or start < 3.6:      # en el gancho el título ya lo dice
        continue
    words = [clean(w["w"]) for w in c["words"]]
    cls = "cap clip key" if c["key"] else "cap clip"
    spans = "".join(f'<span id="w{i}-{k}" class="w">{html.escape(w)}</span>' for k, w in enumerate(words))
    cap_html.append(f'<div id="cap-{i}" class="{cls}" data-start="{f3(start)}" data-duration="{f3(end - start)}" data-track-index="1"><div class="line">{spans}</div></div>')
    if c["key"]:
        cap_js.append(f'ctl.fromTo("#cap-{i} .line", {{ opacity: 0, y: 26, scale: .94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.38, {ENTER} }}, {f3(start)});')
    else:
        for k, w in enumerate(c["words"]):
            t = max(start, w["t"])
            style = ("{ opacity: 0, y: 18 }", "{ opacity: 1, y: 0, duration: 0.3, ") if i % 3 else ("{ opacity: 0, y: 14, filter: \"blur(6px)\" }", "{ opacity: 1, y: 0, filter: \"blur(0px)\", duration: 0.34, ")
            cap_js.append(f'ctl.fromTo("#w{i}-{k}", {style[0]}, {style[1]}{ENTER} }}, {f3(t)});')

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
def card(id_, t0, t1, top, inner, cls="card"):
    return (f'<div id="{id_}" class="{cls} clip" data-start="{f3(t0)}" data-duration="{f3(t1 - t0)}" data-track-index="1" style="top:{top}px">{inner}</div>',
            [f'gtl.fromTo("#{id_}", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.42, {ENTER} }}, {f3(t0)});',
             f'gtl.to("#{id_}", {{ opacity: 0, y: -24, duration: 0.2, {EXIT} }}, {f3(t1 - 0.2)});'])

g_html, g_js = [], []
def add(h, js):
    g_html.append(h); g_js.extend(js)

# gancho · título como la portada
add('<div id="hook" class="clip" data-start="0.150" data-duration="3.600" data-track-index="1"><div id="hook-a">VIGX PI PLUS</div><div id="hook-b">en 60 segundos</div></div>',
    ['gtl.fromTo("#hook-a", { opacity: 0, y: 40, scale: .94 }, { opacity: 1, y: 0, scale: 1, duration: 0.42, ease: "power3.out" }, 0.150);',
     'gtl.fromTo("#hook-b", { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.36, ease: "power3.out" }, 1.640);',
     'gtl.to("#hook", { opacity: 0, y: -24, duration: 0.2, ease: "power2.in" }, 3.550);'])

CARDS = []
def C(id_, t0, t1, inner, cls="card", top=230):
    h, js = card(id_, t0, t1, top, inner, cls); add(h, js); CARDS.append(t0)
C("c-bat", 35.20, 39.00, '<div class="step">Batería</div><div class="title">51,8 Wh</div><div class="sub">Intercambiable en caliente<br>Carga completa en 1,5 h</div>')
C("c-aut", 39.30, 43.30, '<div class="step">Autonomía</div><div class="title">≈2 h</div><div class="sub">caminando · ≈12.000 pasos<br>≈4 h con 2 baterías</div>', "card lime")
C("c-peso", 43.70, 46.70, '<div class="step">Peso</div><div class="title">1,8 kg</div><div class="sub">con 1 batería · 2,1 kg con 2</div>')
C("c-modos", 52.20, 55.60, '<div class="step">4 modos</div><div class="title">Elige tu ritmo</div><div class="pills"><span class="pill">Estándar</span><span class="pill">Deporte</span><span class="pill">Escalada</span><span class="pill">Fitness</span></div>')
C("c-vel", 47.60, 51.80, '<div class="step">Velocidad</div><div class="title">15 km/h</div><div class="sub">máx. en modo Deporte</div>')

def tag(id_, t0, t1, top, txt):
    add(f'<div id="{id_}" class="tagrow clip" data-start="{f3(t0)}" data-duration="{f3(t1 - t0)}" data-track-index="1" style="top:{top}px"><span class="tag"><i class="dot"></i>{txt}</span></div>',
        [f'gtl.fromTo("#{id_} .tag", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.32, ease: "power3.out" }}, {f3(t0)});',
         f'gtl.to("#{id_} .tag", {{ opacity: 0, duration: 0.18, ease: "power2.in" }}, {f3(t1 - 0.18)});'])
tag("t-cad", 8.30, 10.40, 260, "Exoesqueleto de cadera")
tag("t-mot", 10.70, 13.00, 260, "Motores hacia delante")
tag("t-esp", 13.30, 15.80, 260, "Cierre en la espalda")
tag("t-rod", 15.95, 17.10, 260, "Cierre en las rodillas")
tag("t-enc", 25.10, 26.95, 260, "Botón de encendido")
tag("t-play", 28.30, 29.85, 260, "Botón de play")
tag("t-pot", 30.80, 32.95, 260, "Ajuste de potencia")
json.dump({"cards": CARDS}, open(f"{T}/cards.json", "w"))

# cierre (2 s)
add(f'<div id="endcard" class="clip" data-start="{f3(END_AT - 0.08)}" data-duration="{f3(DUR - END_AT + 0.08)}" data-track-index="2">'
    '<img id="end-logo" src="assets/logos/exomov-logo-blanco-gorro-navidad.png" alt="ExoMov" />'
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
        #gfx-root .title {{ font-family: "Bebas Neue", sans-serif; font-size: 96px; line-height: .92; letter-spacing: .01em; text-transform: uppercase; margin-top: 10px; }}
        #gfx-root .sub {{ font-weight: 700; font-size: 34px; line-height: 1.2; margin-top: 10px; color: {PAPER}; }}
        #gfx-root .pills {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 20px; }}
        #gfx-root .pill {{ display: inline-block; height: 52px; line-height: 52px; padding: 0 22px; border-radius: 999px; background: {S2}; color: {PAPER}; font-weight: 700; font-size: 28px; letter-spacing: .06em; text-transform: uppercase; }}
        #gfx-root .checks {{ display: grid; gap: 8px; margin-top: 16px; }}
        #gfx-root .chk {{ position: relative; display: flex; align-items: center; height: 46px; padding-left: 62px; font-weight: 700; font-size: 38px; }}
        #gfx-root .chk .box {{ position: absolute; left: 0; top: 4px; width: 40px; height: 40px; border-radius: 999px; border: 3px solid {BORDER}; }}
        #gfx-root .chk .fill {{ position: absolute; left: 0; top: 4px; width: 40px; height: 40px; border-radius: 999px; background: {LIME}; }}
        #gfx-root .chk .fill::after {{ content: ""; position: absolute; left: 13px; top: 7px; width: 10px; height: 19px; border: solid {INK}; border-width: 0 5px 5px 0; transform: rotate(45deg); }}
        #gfx-root .bar {{ height: 22px; border-radius: 999px; background: {S2}; margin-top: 22px; overflow: hidden; }}
        #gfx-root .bar i {{ display: block; width: 100%; height: 100%; background: {LIME}; transform-origin: 0 50%; }}
        #gfx-root .tagrow {{ position: absolute; left: 80px; right: 150px; display: flex; justify-content: center; }}
        #gfx-root .tag {{ display: inline-flex; align-items: center; gap: 14px; height: 56px; padding: 0 26px; border-radius: 999px; background: rgba(18,19,17,.88); border: 2px solid {BORDER};
              color: {PAPER}; font-weight: 700; font-size: 28px; letter-spacing: .06em; text-transform: uppercase; }}
        #gfx-root .tag .dot {{ width: 14px; height: 14px; border-radius: 999px; background: {LIME}; }}
        #gfx-root .ctat {{ font-family: "Figtree", sans-serif; font-weight: 800; font-size: 76px; line-height: 1.04; text-transform: uppercase; letter-spacing: .005em; margin-top: 14px; color: {INK}; }}
        #gfx-root .ctas {{ display: flex; align-items: center; gap: 14px; margin-top: 18px; font-weight: 700; font-size: 40px; color: {INK}; }}
        #hook {{ position: absolute; left: 40px; right: 40px; top: 330px; display: flex; flex-direction: column; align-items: center; font-family: "Bebas Neue", sans-serif; text-transform: uppercase; letter-spacing: .01em;
              text-shadow: 0 0 46px rgba(18,19,17,.7), 0 6px 22px rgba(18,19,17,.65), 0 2px 4px rgba(18,19,17,.55); }}
        #hook-a {{ font-size: 196px; line-height: .9; color: {LIME}; white-space: nowrap; }}
        #hook-b {{ font-size: 112px; line-height: .95; color: {PAPER}; white-space: nowrap; }}
        #ring {{ position: absolute; left: 250px; top: 540px; width: 340px; height: 340px; border-radius: 999px; border: 10px solid {LIME}; box-shadow: 0 0 0 4px rgba(18,19,17,.35); }}
        #six {{ position: absolute; left: 70px; top: 560px; width: 300px; display: flex; flex-direction: column; align-items: center; font-family: "Bebas Neue", sans-serif; text-transform: uppercase;
              text-shadow: 0 6px 22px rgba(18,19,17,.55); }}
        #six-n {{ font-size: 420px; line-height: .8; color: {LIME}; }}
        #six-t {{ font-size: 110px; line-height: .9; color: {PAPER}; }}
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

# ---------------------------------------------------------------- raíz + zooms (origen en la cara)
Z = [(0.00, 1.05, 1.00, 0.70, "power3.out"), (8.00, 1.00, 1.04, 2.50, "sine.inOut"), (10.50, 1.00, 1.00, 0.01, "none"), (15.30, 1.00, 1.12, 0.55, "power2.in"), (15.86, 1.00, 1.00, 0.01, "none")]
zjs = "\n      ".join(f'tl.fromTo("#zoom", {{ scale: {a} }}, {{ scale: {b}, duration: {d}, ease: "{e}", immediateRender: {"true" if i == 0 else "false"} }}, {t});' for i, (t, a, b, d, e) in enumerate(Z))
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
      {zjs}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
open(f"{G}/index.html", "w", encoding="utf-8").write(index)
open(f"{G}/compositions/captions.html", "w", encoding="utf-8").write(captions)
open(f"{G}/compositions/graphics.html", "w", encoding="utf-8").write(graphics)
print("ok · index + captions (%d) + graphics (%d)" % (len(cap_html), len(g_html)))

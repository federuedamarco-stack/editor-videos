import json, os, shutil, sys
PR="/home/user/editor-videos/Reels con Claude/Reels/2026-12-11 · KYLIN 3.0 niños"
SRC="/home/user/editor-videos/Reels con Claude/Reels/2026-12-04 · VIGX Pi Plus/graficos"
S="/tmp/claude-0/-home-user-editor-videos/d01835c0-842d-5f46-b60e-65aa20332005/scratchpad/kylin"
TOP,LOW=170,1230
# nombre: (duración del contenido, cartas [(t0,t1,paso,título,sub,pos,lima)])
V={
 "1 Colocación":("v1",12.6,[(2.2,6.6,"Colocación","Sencilla","Correas ajustables y cierres de liberación rápida",TOP,0),
                            (8.6,12.4,"Ajuste","Crece con el niño","Cintura de 50–70 cm · pierna de 29–59 cm",LOW,0)]),
 "2 Motor y mandos":("v2",23.3,[(0.6,4.6,"Peso","1,8 kg","KYLIN 3.0 · exoesqueleto para niños",TOP,0),
                            (15.0,21.8,"Asistencia","Adaptativa","Reconoce el movimiento y distintas situaciones de uso",TOP,1)]),
 "3 Caminando":("v3",33.7,[(0.4,4.2,"KYLIN 3.0","Exoesqueleto infantil","Estructura de aleación de aluminio",TOP,0),
                            (14.5,19.8,"Autonomía","Hasta 24.000 pasos","con una carga",LOW,1),
                            (25.2,30.2,"Materiales","Fibra de carbono","en los brazos · sujeciones flexibles",LOW,0)]),
 "4 Ajuste completo":("v4",53.6,[(1.8,6.2,"Colocación","Sencilla","Correas ajustables",TOP,0),
                            (10.5,15.5,"Cierres","Liberación rápida","para ponerlo y quitarlo con facilidad",TOP,0),
                            (18.0,24.5,"Ajuste","Pierna de 29–59 cm","longitud ajustable según el niño",TOP,0),
                            (44.0,50.0,"KYLIN 3.0","Solo 1,8 kg","Exoesqueleto infantil ligero",LOW,1)]),
 "0 Unboxing":("vbox",27.0,[(0.3,2.9,"ExoMov","KYLIN 3.0","Exoesqueleto para niños",TOP,0),
                            (14.0,19.5,"Peso","Solo 1,8 kg","Estructura ligera de aluminio",TOP,0),
                            (20.5,26.5,"Materiales","Aluminio y fibra de carbono","aleación de aluminio · brazos de fibra de carbono",TOP,0)]),
}
def build(label,key,dur,cards):
    d=f"{PR}/{label}/graficos"; os.makedirs(d+"/compositions",exist_ok=True)
    for sub in ("assets/fonts","assets/logos"): os.makedirs(f"{d}/{sub}",exist_ok=True)
    for f in os.listdir(SRC+"/assets/fonts"): shutil.copy(f"{SRC}/assets/fonts/{f}",f"{d}/assets/fonts/{f}")
    shutil.copy(SRC+"/assets/gsap.min.js",d+"/assets/gsap.min.js"); shutil.copy(SRC+"/assets/logos/exomov-logo-blanco.png",d+"/assets/logos/")
    base=f"{S}/base_{key}.mp4"; dst=d+"/assets/base.mp4"
    if os.path.lexists(dst): os.remove(dst)
    os.symlink(base,dst)
    total=dur+2.5; E0=dur-0.08
    html=[];js=[]
    for i,(a,b,step,title,sub,top,lime) in enumerate(cards):
        id=f"c{i}"
        html.append(f'<div id="{id}" class="card{" lime" if lime else ""} clip" data-start="{a:.3f}" data-duration="{b-a:.3f}" data-track-index="1" style="top:{top}px"><div class="step">{step}</div><div class="title">{title}</div><div class="sub">{sub}</div></div>')
        js.append(f'gtl.fromTo("#{id}", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "power3.out" }}, {a:.3f});')
        js.append(f'gtl.to("#{id}", {{ opacity: 0, y: -18, duration: 0.2, ease: "power2.in" }}, {b-0.2:.3f});')
    html.append(f'<div id="endcard" class="clip" data-start="{E0:.3f}" data-duration="{total-E0:.3f}" data-track-index="2"><img id="end-logo" src="assets/logos/exomov-logo-blanco.png" alt="ExoMov" /><div id="end-claim">Libertad de movimiento</div><div id="end-web">exomov.com</div></div>')
    js+= [f'gtl.fromTo("#endcard", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25, ease: "power2.out" }}, {E0:.3f});',
          f'gtl.fromTo("#end-logo", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "power3.out" }}, {dur:.3f});',
          f'gtl.fromTo("#end-claim", {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.36, ease: "power3.out" }}, {dur+0.15:.3f});',
          f'gtl.fromTo("#end-web", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.34, ease: "power3.out" }}, {dur+0.25:.3f});']
    gfx=f'''<!doctype html>
<html lang="es"><head><meta charset="UTF-8" /></head>
  <body>
    <template>
      <style>
@font-face {{ font-family: "Bebas Neue"; src: url("assets/fonts/bebas-neue-400.woff2") format("woff2"); font-weight: 400; }}
@font-face {{ font-family: "Figtree"; src: url("assets/fonts/figtree-700.woff2") format("woff2"); font-weight: 700; }}
@font-face {{ font-family: "Figtree"; src: url("assets/fonts/figtree-800.woff2") format("woff2"); font-weight: 800; }}
        #gfx-root {{ position: absolute; inset: 0; font-family: "Figtree", sans-serif; }}
        #gfx-root .card {{ position: absolute; left: 40px; width: 560px; padding: 22px 28px 24px; border-radius: 24px; background: rgba(18,19,17,.88); border: 2px solid #3A3B35; color: #F6F6F1; }}
        #gfx-root .card.lime {{ background: #BEBD39; border-color: #828120; color: #121311; }}
        #gfx-root .step {{ font-weight: 700; font-size: 22px; line-height: 1; letter-spacing: .06em; text-transform: uppercase; color: #BEBD39; }}
        #gfx-root .lime .step {{ color: #2C2B0E; }}
        #gfx-root .title {{ font-family: "Bebas Neue", sans-serif; font-size: 68px; line-height: .95; letter-spacing: .01em; text-transform: uppercase; margin-top: 8px; }}
        #gfx-root .sub {{ font-weight: 700; font-size: 25px; line-height: 1.2; margin-top: 8px; }}
        #endcard {{ position: absolute; inset: 0; background: #121311; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 44px; padding-bottom: 120px; }}
        #end-logo {{ width: 640px; height: auto; }}
        #end-claim {{ max-width: 700px; font-family: "Bebas Neue", sans-serif; font-size: 112px; line-height: .95; letter-spacing: .01em; text-transform: uppercase; color: #F6F6F1; text-align: center; }}
        #end-web {{ font-weight: 700; font-size: 44px; color: #BEBD39; letter-spacing: .01em; }}
      </style>
      <div id="gfx-root" data-composition-id="graphics" data-width="1080" data-height="1920" data-duration="{total:.1f}">
{chr(10).join(html)}
      </div>
      <script>
        const gtl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
        window.__timelines["graphics"] = gtl;
      </script>
    </template>
  </body>
</html>'''
    open(d+"/compositions/graphics.html","w",encoding="utf-8").write(gfx)
    idx=f'''<!doctype html>
<html lang="es" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="assets/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #121311; }}
      #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}
      #base {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
      .layer {{ position: absolute; inset: 0; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total:.1f}" data-width="1080" data-height="1920">
      <video id="base" class="clip" src="assets/base.mp4" muted playsinline data-start="0" data-duration="{total:.1f}" data-track-index="0"></video>
      <div id="graphics-host" class="layer" data-composition-id="graphics" data-composition-src="compositions/graphics.html" data-start="0" data-duration="{total:.1f}" data-track-index="3" data-width="1080" data-height="1920"></div>
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>'''
    open(d+"/index.html","w",encoding="utf-8").write(idx)
if __name__=="__main__":
    for label,(key,dur,cards) in V.items(): build(label,key,dur,cards)
    print("ok")

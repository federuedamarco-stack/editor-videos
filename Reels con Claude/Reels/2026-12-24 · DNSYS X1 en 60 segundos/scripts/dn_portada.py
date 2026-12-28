"""DNSYS X1 · V4 · portada (1080x1920), con la misma letra que la del VIGX H1 Pro: nombre en lima a lo ancho y dos líneas en blanco.
  python dn_portada.py      → «../Portada - DNSYS X1 en 60 segundos.png»   (foto.jpg y portada.html quedan en «V4 · Corriendo/portada»)
Foto: IMG_9988 en el segundo 2,134, cuando dice «DNSYS X1 en 60 segundos» con el equipo en las manos.
El título empieza por debajo del píxel 240: Instagram y TikTok recortan la portada a 3:4 en el perfil (se ve de 240 a 1680)."""
import subprocess
from PIL import Image, ImageFilter
from dn_edl import *

D, T, Z, CX = f"{PROJ}/V4 · Corriendo/portada", 2.134, 1.16, .468
raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(T), "-i", SRC["9988"], "-an", "-vf", "format=rgb24", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
w, h = 1080 / Z, 1920 / Z; x = min(max(CX * 1080 - w / 2, 0), 1080 - w)
Image.frombytes("RGB", (1080, 1920), raw).resize((1080, 1920), Image.LANCZOS, box=(x, 0, x + w, h)).filter(ImageFilter.UnsharpMask(1.2, 35, 2)).save(f"{D}/foto.jpg", quality=96, subsampling=0)
open(f"{D}/portada.html", "w", encoding="utf-8").write("""<!doctype html><html lang="es"><head><meta charset="utf-8">
<style>
@font-face{font-family:"Bebas Neue";src:url("bebas-neue-400.woff2") format("woff2")}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden;background:#121311}
.foto{position:absolute;inset:0;width:1080px;height:1920px;object-fit:cover;filter:saturate(1.06) contrast(1.03)}
.t{position:absolute;left:0;right:0;top:289px;display:flex;flex-direction:column;align-items:center;font-family:"Bebas Neue";text-transform:uppercase;white-space:nowrap;
   text-shadow:5px 7px 16px rgba(18,19,17,.75),0 0 46px rgba(18,19,17,.42)}
.t div{line-height:.7;padding-top:.02em}
.l1{color:#F6F6F1;font-size:138px}
.l2{color:#BEBD39;font-size:318px;margin:43px 0 22px}
</style></head><body>
<img class="foto" src="foto.jpg">
<div class="t"><div class="l1">El exoesqueleto</div><div class="l2">DNSYS X1</div><div class="l1">en 60 segundos</div></div>
</body></html>
""")
js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
await p.goto('file://'+encodeURI(process.argv[1]));await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:process.argv[2]});
console.log(JSON.stringify(await p.evaluate(()=>[...document.querySelectorAll('.t div')].map(e=>{const r=document.createRange();r.selectNodeContents(e);const q=r.getBoundingClientRect(),c=e.getBoundingClientRect();return [e.textContent,Math.round(q.left),Math.round(q.right),Math.round(c.top),Math.round(c.bottom)]}))));await b.close()})()"""
print(subprocess.run(["node", "-e", js, f"{D}/portada.html", f"{PROJ}/Portada - DNSYS X1 en 60 segundos.png"], capture_output=True, text=True, check=True).stdout)

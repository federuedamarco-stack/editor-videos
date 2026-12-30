"""DNSYS X1 · V5 · carreras: saca de IMG_0002 los planos corriendo con una cámara virtual que sigue al corredor y, en el primero,
pone «DNSYS X1 EN 60 SEGUNDOS» en letras grandes DETRÁS de él.
  python dn_carreras_v5.py modelo.onnx [nombre ...]      → «V5 · A la carrera/trabajo/carreras/*.mp4» (1080x1920, 30 fps)
Modelo de recorte y seguimiento: RobustVideoMatting (GPL-3.0, no va en el repositorio):
  https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx"""
import os, subprocess, sys
import numpy as np, onnxruntime as ort, torch
import torch.nn.functional as Fn
from PIL import Image, ImageDraw, ImageFont
from dn_edl import *

W, H = 1080, 1920
INK, LIME, PAPER = (18, 19, 17), (190, 189, 57), (246, 246, 241)
FONT = f"{PROJ}/../../Mi estilo/tipografias/bebas-neue-400.woff2"
OUT = os.path.dirname(SRC["c_gancho"]); os.makedirs(OUT, exist_ok=True)
CARRERAS = {                                                                      # entrada, velocidad (o rampa: fotogramas a 0,5x antes de pasar a 1x), fotogramas, ampliación (inicio, final), torso x en pantalla, cabeza y en pantalla (inicio, final)
    "gancho":  (4.25, 1.0, 82, (1.00, 1.95), .36, (.245, .305)),                  # se aleja por el camino: lleva el título
    "lado":    (15.95, 1.0, 28, (2.05, 2.10), .46, (.170, .170)),                 # de perfil entre los pinos
    "sube":    (8.00, 1.0, 46, (1.95, 2.05), .45, (.150, .150)),                  # de espaldas, entra en el césped
    "entrena": (11.92, 1.0, 52, (2.35, 2.45), .45, (.180, .180)),                 # de perfil por la pradera
    "arbol":   (19.10, 0.5, 75, (2.00, 1.95), .48, (.150, .150)),                 # sale de detrás del árbol, a cámara lenta (en 20,33–20,65 el móvil cambia de lente: se evita)
    "llega":   (20.66, "rampa 18", 68, (2.30, 1.55), .50, (.170, .140)),          # viene hacia la cámara: de cámara lenta a velocidad real
}
HILOS = int(os.environ.get("HILOS", 4)); torch.set_num_threads(HILOS)
so = ort.SessionOptions(); so.intra_op_num_threads = HILOS; so.log_severity_level = 3
net = ort.InferenceSession(sys.argv[1], so, providers=["CPUExecutionProvider"])
ys, xs = torch.meshgrid(torch.linspace(-1, 1, H), torch.linspace(-1, 1, W), indexing="ij")


def toma(t, sp, n):
    """n fotogramas a 30 fps desde el segundo t y el instante de la toma de cada uno. La toma va a 60 fps: a 0,5x se usan todos los fotogramas y a 1x uno de cada dos, así el movimiento nunca va a tirones"""
    if isinstance(sp, str): a = int(sp.split()[1]); paso = np.r_[np.ones(a, int), np.tile([2, 1], 4), np.full(n, 2)][:n - 1]                 # rampa: 0,5x → ocho fotogramas de transición → 1x
    else: paso = np.full(n - 1, round(2 * sp)); assert sp in (.5, 1.)
    q = np.r_[0, np.cumsum(paso)]
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-threads", "4", "-ss", str(t), "-i", SRC["0002"], "-an", "-frames:v", str(q[-1] + 1), "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3); assert len(v) == q[-1] + 1, len(v)
    return v[q], q / 59.94


def mates(v, ratio):
    D = np.array([ratio], np.float32); rec = [np.zeros((1, 1, 1, 1), np.float32)] * 4; out = []
    def paso(im, r):
        _, p, *r = net.run(None, {"src": (im.transpose(2, 0, 1)[None] / 255).astype(np.float32), "r1i": r[0], "r2i": r[1], "r3i": r[2], "r4i": r[3], "downsample_ratio": D}); return p[0, 0], r
    for _ in range(3): _, rec = paso(v[0], rec)                                   # así el primer fotograma ya sale limpio
    for im in v: p, rec = paso(im, rec); out.append(p)
    return np.stack(out)


def sigue(v, seg):
    """dónde está el corredor en cada fotograma: torso x, cabeza y, pies y (0–1 de la toma), sin el vaivén de la zancada"""
    peq = np.stack([Fn.interpolate(torch.from_numpy(f.copy()).permute(2, 0, 1)[None].float(), scale_factor=1 / 3, mode="area")[0].permute(1, 2, 0).numpy() for f in v]); B = np.full((len(v), 3), np.nan)
    for i, a in enumerate(mates(peq, .8)):
        y, x = np.where(a > .5)
        if len(y) > 40: B[i] = np.median(x[y < np.percentile(y, 45)]) / 360, np.percentile(y, .3) / 640, np.percentile(y, 99.7) / 640
    med = np.stack([np.nanmedian(np.pad(B, ((4, 4), (0, 0)), mode="edge")[i:i + 9], 0) for i in range(len(B))]); B[np.abs(B - med).max(1) > .05] = np.nan                                    # fuera lecturas sueltas (una rama por delante)
    ok = ~np.isnan(B[:, 0]); assert ok.sum() > len(B) * .6; P = np.empty_like(B)
    for i in range(len(B)):                                                       # recta local con peso de campana (0,2 s)
        w = np.exp(-((seg[ok] - seg[i]) / .2) ** 2 / 2)
        for c in range(3): P[i, c] = np.polyfit(seg[ok] - seg[i], B[ok, c], 1, w=np.sqrt(w))[1]
    return P


def camara(v, seg, z01, sx, sy01, nombre):
    n = len(v); u = np.arange(n) / (n - 1); z = z01[0] + (z01[1] - z01[0]) * u ** 1.15; half = .5 / z; P = sigue(v, seg)
    k = np.hanning(17); k /= k.sum(); s = lambda q: np.convolve(np.pad(q, 8, "edge"), k, "valid")
    cx, cy = (np.clip(s(np.clip(q, half, 1 - half)), half, 1 - half) for q in (P[:, 0] + (.5 - sx) / z, P[:, 1] + (.5 - (sy01[0] + (sy01[1] - sy01[0]) * u)) / z))
    out = np.empty_like(v)
    for i in range(n):
        g = torch.stack([xs / z[i] + (2 * cx[i] - 1), ys / z[i] + (2 * cy[i] - 1)], -1)[None]
        q = Fn.grid_sample(torch.from_numpy(v[i].copy()).permute(2, 0, 1)[None].float(), g, mode="bicubic", padding_mode="border", align_corners=True)
        if z[i] > 1.3: q = q + .45 * (q - Fn.avg_pool2d(Fn.pad(q, (2, 2, 2, 2), mode="replicate"), 5, 1))                                  # recupera definición al ampliar
        out[i] = q.clamp(0, 255)[0].permute(1, 2, 0).round().byte().numpy()
    for i in (0, n // 2, n - 1): print(f"  {nombre} {i:3d}  z {z[i]:.2f}  torso x {(P[i, 0] - cx[i]) * z[i] + .5:.2f}  cabeza y {(P[i, 1] - cy[i]) * z[i] + .5:.2f}  pies y {(P[i, 2] - cy[i]) * z[i] + .5:.2f}")
    return out


def titulo(cam):
    """DNSYS a lo ancho, X1 a la derecha y el bloque lima «EN 60 SEGUNDOS» debajo: el corredor va a la izquierda y por delante de las letras"""
    X, A = 70, 870; R = X + A; F = lambda s: ImageFont.truetype(FONT, int(s)); caja = lambda t, s: F(s).getbbox(t)
    an = lambda t, s: caja(t, s)[2] - caja(t, s)[0]; al = lambda t, s: caja(t, s)[3] - caja(t, s)[1]; cabe = lambda t, w: int(1000 * w / an(t, 1000))
    def capa(): im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
    def pinta(d, t, x, y, s, c): b = caja(t, s); d.text((x - b[0], y - b[1]), t, font=F(s), fill=c)
    s = cabe("DNSYS", A); h = al("DNSYS", s); y1 = 236 + h + 36; y2 = y1 + h + 36
    L1, d = capa(); pinta(d, "DNSYS", X, 236, s, PAPER); pinta(d, "X1", R - an("X1", s), y1, s, PAPER)
    w = 420; a = cabe("SEGUNDOS", w - 52); b = cabe("EN 60", w - 52); b = int(b * min(1, 150 / al("EN 60", b))); ha, hb = al("SEGUNDOS", a), al("EN 60", b)
    L2, d = capa(); d.rounded_rectangle((R - w, y2, R, y2 + 30 + hb + 20 + ha + 30), 26, fill=LIME); pinta(d, "EN 60", R - w / 2 - an("EN 60", b) / 2, y2 + 30, b, INK); pinta(d, "SEGUNDOS", R - w + 26, y2 + 50 + hb, a, INK)
    def premult(im): q = np.asarray(im).astype(np.float32) / 255; q[..., :3] *= q[..., 3:]; return torch.from_numpy(q).permute(2, 0, 1)[None]
    ELS = [(premult(L1), -1.0), (premult(L2), 1.13)]                              # (capa, entrada en segundos): el nombre está desde el primer fotograma y «en 60 segundos» entra cuando lo dice
    ease = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3; CX, CY = (X + A / 2) / W * 2 - 1, 640 / H * 2 - 1; M = mates(cam, .4); out = np.empty_like(cam)
    for i in range(len(cam)):
        q = i / 30; src = torch.from_numpy(cam[i].copy()).permute(2, 0, 1)[None].float() / 255; m = torch.from_numpy(M[i])[None, None]
        o = src * .74 + torch.tensor(INK).view(1, 3, 1, 1) / 255 * .26            # fondo un 26 % más oscuro, liso: el corredor y el título destacan
        for L, t0 in ELS:
            e = ease((q - t0) / .3) if t0 >= 0 else 1.
            if e <= 0: continue
            esc = (1 + .022 * q / 2.67) * ((1 + .05 * (1 - ease(q / .4))) if t0 < 0 else 1); dy = 46 * (1 - e) if t0 >= 0 else 0
            p = Fn.grid_sample(L, torch.stack([(xs - CX) / esc + CX, (ys - 2 * dy / H - CY) / esc + CY], -1)[None], mode="bicubic", padding_mode="zeros", align_corners=True).clamp(0, 1) * e
            o = o * (1 - p[:, 3:]) + p[:, :3]
        out[i] = ((o * (1 - m) + src * m)[0].permute(1, 2, 0) * 255).round().clamp(0, 255).byte().numpy()
    return out


for nombre in sys.argv[2:] or CARRERAS:
    t, sp, n, z01, sx, sy01 = CARRERAS[nombre]; v = camara(*toma(t, sp, n), z01, sx, sy01, nombre)
    if nombre == "gancho": v = titulo(v)
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                          "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264", "-preset", "medium", "-crf", "11", f"{OUT}/{nombre}.tmp.mp4"], stdin=subprocess.PIPE)
    p.stdin.write(v.tobytes()); p.stdin.close(); assert p.wait() == 0; os.replace(f"{OUT}/{nombre}.tmp.mp4", f"{OUT}/{nombre}.mp4"); print(nombre, "→", f"{OUT}/{nombre}.mp4", flush=True)

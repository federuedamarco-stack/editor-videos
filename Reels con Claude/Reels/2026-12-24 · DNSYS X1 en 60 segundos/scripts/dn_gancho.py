"""DNSYS X1 · V4 · arranque: IMG_0002 corriendo hacia la cámara con «DNSYS X1 EN 60 SEGUNDOS» en letras grandes DETRÁS del corredor.
  python dn_gancho.py modelo.onnx      → «V4 · Corriendo/trabajo/gancho.mp4» (1080x1920, 30 fps, 82 fotogramas)
Modelo de recorte: RobustVideoMatting (GPL-3.0, no va en el repositorio):
  https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_resnet50_fp32.onnx"""
import os, subprocess, sys
import numpy as np, onnxruntime as ort, torch
import torch.nn.functional as Fn
from PIL import Image, ImageDraw, ImageFont
from dn_edl import *

W, H, N, IN, SP = 1080, 1920, 82, 20.74, 0.79                                     # a 0,79x: la toma es de 60 fps, la cámara lenta sale limpia
INK, LIME, PAPER = (18, 19, 17), (190, 189, 57), (246, 246, 241)
FONT = f"{PROJ}/../../Mi estilo/tipografias/bebas-neue-400.woff2"
torch.set_num_threads(4)

raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-threads", "4", "-ss", str(IN), "-t", str(N / 30 * SP + .2), "-i", SRC["0002"], "-an", "-vf", f"setpts=(PTS-STARTPTS)/{SP},fps=30,format=rgb24",
                      "-frames:v", str(N), "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3); assert len(fr) == N, len(fr)

# ---------------------------------------------------------------- cámara virtual: sigue al corredor (posición horizontal leída cada 0,14 s) y abre un poco
K = np.array([[20.62, .525], [20.76, .53], [20.90, .54], [21.04, .545], [21.18, .56], [21.32, .57], [21.46, .58], [21.60, .61], [21.74, .625], [21.88, .65], [22.02, .67], [22.16, .71], [22.30, .76], [22.44, .81], [22.58, .865], [22.72, .905], [22.86, .97]])
u = np.arange(N) / (N - 1); z = 1.6 - .1 * u; half = .5 / z
cx = np.clip(np.polyval(np.polyfit(K[:, 0] - 21.7, K[:, 1], 4), IN + np.arange(N) / 30 * SP - 21.7), half, 1 - half)
k = np.hanning(15); k /= k.sum(); cx = np.convolve(np.pad(cx, 7, "edge"), k, "valid"); cy = np.clip(np.full(N, .503), half, 1 - half)
ys, xs = torch.meshgrid(torch.linspace(-1, 1, H), torch.linspace(-1, 1, W), indexing="ij")

def mueve(im, s=1., x0=0., y0=0., dy=0.):                                         # escala alrededor de (x0, y0) y desplaza dy píxeles, con precisión de subpíxel
    g = torch.stack([(xs - x0) / s + x0, (ys - 2 * dy / H - y0) / s + y0], -1)[None]
    return Fn.grid_sample(im, g, mode="bicubic", padding_mode="zeros", align_corners=True)

cam = np.empty((N, H, W, 3), np.uint8)
for i in range(N):
    g = torch.stack([xs / z[i] + (2 * cx[i] - 1), ys / z[i] + (2 * cy[i] - 1)], -1)[None]
    cam[i] = Fn.grid_sample(torch.from_numpy(fr[i].copy()).permute(2, 0, 1)[None].float(), g, mode="bicubic", padding_mode="border", align_corners=True).clamp(0, 255)[0].permute(1, 2, 0).round().byte().numpy()

# ---------------------------------------------------------------- recorte del corredor
so = ort.SessionOptions(); so.intra_op_num_threads = 4; so.log_severity_level = 3
net = ort.InferenceSession(sys.argv[1], so, providers=["CPUExecutionProvider"]); D = np.array([.4], np.float32); rec = [np.zeros((1, 1, 1, 1), np.float32)] * 4
def paso(i, r):
    _, p, *r = net.run(None, {"src": (cam[i].transpose(2, 0, 1)[None] / 255).astype(np.float32), "r1i": r[0], "r2i": r[1], "r3i": r[2], "r4i": r[3], "downsample_ratio": D}); return p[0, 0], r
for _ in range(3): _, rec = paso(0, rec)                                          # así el primer fotograma ya sale limpio
mate = np.empty((N, H, W), np.float32)
for i in range(N): mate[i], rec = paso(i, rec)

# ---------------------------------------------------------------- título: DNSYS / X1 + bloque lima «EN 60 SEGUNDOS», detrás del corredor
X, A = 70, 870
F = lambda s: ImageFont.truetype(FONT, int(s))
caja = lambda t, s: F(s).getbbox(t)
cabe = lambda t, w: int(1000 * w / (caja(t, 1000)[2] - caja(t, 1000)[0]))
def capa(): im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
def pinta(d, t, x, y, s, c): b = caja(t, s); d.text((x - b[0], y - b[1]), t, font=F(s), fill=c); return b[2] - b[0], b[3] - b[1]
s = cabe("DNSYS", A); L1, d = capa(); w, h = pinta(d, "DNSYS", X, 236, s, PAPER); y2 = 236 + h + 40
L2, d = capa(); w1, h1 = pinta(d, "X1", X, y2, s, PAPER); x0 = X + w1 + 44; wr = X + A - x0
L3, d = capa(); d.rounded_rectangle((x0, y2, X + A, y2 + h1), 26, fill=LIME); alto = lambda t, q: caja(t, q)[3] - caja(t, q)[1]
sb = cabe("SEGUNDOS", wr - 52); B = alto("SEGUNDOS", sb); sa = cabe("EN 60", wr - 52); sa = int(sa * min(1, (h1 - 74 - B) / alto("EN 60", sa))); Aa = alto("EN 60", sa); t = y2 + (h1 - Aa - B - 22) / 2
wa = caja("EN 60", sa); pinta(d, "EN 60", x0 + (wr - wa[2] + wa[0]) / 2, t, sa, INK); pinta(d, "SEGUNDOS", x0 + 26, t + Aa + 22, sb, INK)
def premult(im): a = np.asarray(im).astype(np.float32) / 255; a[..., :3] *= a[..., 3:]; return torch.from_numpy(a).permute(2, 0, 1)[None]
ELS = [(premult(L1), -1.0), (premult(L2), -1.0), (premult(L3), 1.13)]             # (capa, entrada en segundos): el nombre está desde el primer fotograma y «en 60 segundos» entra cuando lo dice (1,20)
ease = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3
out = f"{PROJ}/V4 · Corriendo/trabajo/gancho.mp4"; os.makedirs(os.path.dirname(out), exist_ok=True)
wr_ = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264", "-preset", "medium", "-crf", "11", out], stdin=subprocess.PIPE)
CX, CY = (X + A / 2) / W * 2 - 1, 570 / H * 2 - 1
for i in range(N):
    q = i / 30; src = torch.from_numpy(cam[i].copy()).permute(2, 0, 1)[None].float() / 255; m = torch.from_numpy(mate[i])[None, None]
    o = src * .74 + torch.tensor(INK).view(1, 3, 1, 1) / 255 * .26                # fondo un 26 % más oscuro, liso: el corredor y el título destacan
    for L, t0 in ELS:
        e = ease((q - t0) / .3) if t0 >= 0 else 1.
        if e <= 0: continue
        p = mueve(L, (1 + .022 * q / 2.67) * ((1 + .06 * (1 - ease(q / .4))) if t0 < 0 else 1), CX, CY, 46 * (1 - e) if t0 >= 0 else 0).clamp(0, 1) * e
        o = o * (1 - p[:, 3:]) + p[:, :3]
    o = o * (1 - m) + src * m
    wr_.stdin.write((o[0].permute(1, 2, 0) * 255).round().clamp(0, 255).byte().numpy().tobytes())
wr_.stdin.close(); assert wr_.wait() == 0; print("gancho →", out)

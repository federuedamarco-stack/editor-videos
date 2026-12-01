"""POV: te compraste el exoesqueleto · montaje lento de los 5 clips (sin sonido), 1080x1920, 30 fps, fundidos de 0,6 s.
Los clips horizontales se recortan a vertical fotograma a fotograma, siguiendo a la persona (recorte suavizado)."""
import json, os, subprocess
import numpy as np, cv2
ROOT = "/home/user/editor-videos/Reels con Claude"
SRC = ROOT + "/Tomas/2026-12-01 · POV exoesqueleto/originales"
P = ROOT + "/Reels/2026-12-01 · POV exoesqueleto"
W = P + "/trabajo"; os.makedirs(W + "/piezas", exist_ok=True)
F, XF, CW = 30, 0.6, 607


def pan_clip(src, a, b, keys, out):
    """Recorta 607x1080 de un vídeo de 1920x1080 siguiendo `keys` = [(t, centro_x)], y lo escala a 1080x1920."""
    n = int(round((b - a) * F)); t = np.arange(n) / F
    cx = np.interp(t, [k[0] for k in keys], [k[1] for k in keys])
    k = int(F * 0.6) | 1; pad = np.pad(cx, (k // 2, k // 2), mode="edge"); cx = np.convolve(pad, np.ones(k) / k, mode="valid")   # suavizado
    left = np.clip(cx - CW / 2, 0, 1920 - CW)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a + 0.2), "-i", src, "-vf", f"fps={F},scale=1920:1080", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", str(F), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    fs = 1920 * 1080 * 3
    for i in range(n):
        buf = dec.stdout.read(fs)
        if len(buf) < fs: break
        fr = np.frombuffer(buf, np.uint8).reshape(1080, 1920, 3)
        x = int(round(left[i])); crop = fr[:, x:x + CW]
        enc.stdin.write(cv2.resize(crop, (1080, 1920), interpolation=cv2.INTER_LANCZOS4).tobytes())
    dec.stdout.close(); dec.terminate(); enc.stdin.close(); enc.wait()


P5 = [(0, 1000), (1, 880), (2, 780), (3, 580), (4, 560), (5, 700), (6, 650)]
P2 = [(0, 1540), (0.8, 1440), (1.6, 1460), (2.2, 1380), (2.8, 1300), (3.4, 1200), (4.2, 1160), (5.0, 940), (5.8, 880)]
# (archivo, inicio, fin, claves de paneo si es horizontal)
CL = [("Untitled_5.mp4", 0.0, 6.0, P5), ("Untitled_pequeno.mp4", 0.0, 3.85, None), ("Untitled_2.mp4", 0.4, 6.4, P2),
      ("Untitled_3_pequeno.mp4", 0.0, 5.3, None), ("Untitled_1_pequeno.mp4", 0.0, 6.5, None), ("Untitled_1_pequeno.mp4", 11.0, 15.3, None)]
inp, fc, durs = [], [], []
for i, (f, a, b, pk) in enumerate(CL):
    d = b - a; durs.append(d)
    if pk:
        pc = f"{W}/piezas/pan{i}.mp4"; pan_clip(f"{SRC}/{f}", a, b, pk, pc)
        inp += ["-i", pc]; fc.append(f"[{len(inp)//2 - 1}:v]fps={F},setsar=1,format=yuv420p[v{i}]")
    else:
        inp += ["-i", f"{SRC}/{f}"]
        fc.append(f"[{len(inp)//2 - 1}:v]trim={a}:{b},setpts=PTS-STARTPTS,fps={F},scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p[v{i}]")
cur, tot = "v0", durs[0]
for i in range(1, len(CL)):
    fc.append(f"[{cur}][v{i}]xfade=transition=fade:duration={XF}:offset={tot - XF:.3f}[x{i}]")
    cur, tot = f"x{i}", tot + durs[i] - XF
out = f"{W}/base.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc), "-map", f"[{cur}]", "-an", "-r", str(F),
                "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p", out], check=True)
d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout)
json.dump({"duracion": round(d, 3), "fps": F, "fundido": XF, "clips": [dict(f=f, a=a, b=b) for f, a, b, _ in CL]}, open(f"{W}/montaje.json", "w"), indent=1)
print(f"base.mp4 · {d:.2f} s · {len(CL)} planos · sin sonido")

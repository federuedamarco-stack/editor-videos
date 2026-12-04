"""Reel «VIGX Pi Plus en 60 segundos» · montaje de vídeo (1080x1920, 30 fps, 60 s) + pista de voz colocada al sample.
  python pi_build.py media | audio"""
import json, os, subprocess, sys
import numpy as np

UP = "/mnt/user-data/uploads"; UR = "/root/.claude/uploads/d01835c0-842d-5f46-b60e-65aa20332005"
SRC = {"9619": f"{UR}/a738d323-IMG_9619.MOV", "9620": f"{UP}/60c11ee1-d956-493a-a9f0-b2d1d50cc482/IMG_9620.MOV",
       "9621": f"{UP}/649f6295-8560-48d0-8589-35aea14a20c7/IMG_9621.MOV", "9649": f"{UP}/a8d02ca7-82a9-4c14-8640-3fd391df1a6c/IMG_9649.MOV",
       "9650": f"{UR}/421ef8d2-IMG_9650.MOV", "9651": f"{UR}/1f8ec377-IMG_9651.MOV", "9652": f"{UR}/108cecd8-IMG_9652.MOV",
       "9653": f"{UR}/24798504-IMG_9653.MOV",
       "8633": "/tmp/claude-0/-home-user-editor-videos/d01835c0-842d-5f46-b60e-65aa20332005/scratchpad/nuevos/n8633.mp4", "8636": "/tmp/claude-0/-home-user-editor-videos/d01835c0-842d-5f46-b60e-65aa20332005/scratchpad/nuevos/n8636.mp4", "8637": "/mnt/user-data/uploads/a02946e8-583f-4e1e-bf7d-72338f47dd5d/IMG_8637.MOV", "9654": f"{UR}/63a21eac-IMG_9654.MOV"}
P = "/home/user/editor-videos/Reels con Claude/Reels/2026-12-04 · VIGX Pi Plus"
W = P + "/trabajo"
FPS, DUR, END_AT = 30, 60.0, 57.5
SP = 0.85

# escenas: (nombre, fin de la escena en s, [(fuente, entrada, duración de salida o None = lo que falte, velocidad)])
SCENES = [
    ("gancho", 4.0, [("8633", 1.0, 1.0, 1), ("9652", 9.6, 1.0, 1), ("8636", 3.0, 1.0, 1), ("9654", 0.2, None, 1)]),
    ("caja", 8.0, [("9619", 0.3, 0.5, 1), ("9619", 4.6, 0.5, 1), ("9619", 6.3, 0.5, 1), ("9620", 0.3, 0.5, 1), ("9620", 4.5, 0.5, 1), ("9620", 8.7, 0.5, 1), ("9620", 12.9, 0.5, 1), ("9620", 17.2, None, 1)]),
    ("que es", 10.5, [("9621", 3.34, None, 1)]),
    ("motores", 13.1, [("9621", 5.97, None, 1)]),
    ("abrocha", 17.15, [("9621", 8.98, 2.75, 1), ("9651", 3.0, None, 1)]),
    ("montaje", 24.1, [("9621", 18.2, None, 3.0)]),
    ("encender", 27.0, [("9621", 43.18, 0.9, 1), ("9649", 1.8, None, 1)]),
    ("play", 29.9, [("9621", 46.5, 1.2, 1), ("9649", 10.5, None, 1)]),
    ("potencia", 33.0, [("9621", 50.1, 0.8, 1), ("9649", 17.0, None, 1)]),
    ("pausa", 34.5, [("9621", 53.2, None, 1)]),
    ("bateria y autonomia", 43.5, [("9649", 20.0, 1.3, 1), ("9652", 8.0, 1.6, 1), ("9620", 14.0, 1.2, 1), ("9649", 6.0, 1.5, 1),
                                   ("9650", 0.0, 1.5, 1), ("9649", 3.0, None, 1)]),
    ("en accion", END_AT, [("8633", 1.0, 2.5, 1), ("9654", 0.2, 2.0, SP), ("8636", 0.5, 2.5, 1), ("9652", 9.2, 2.0, SP), ("8637", 23.0, 2.0, 1), ("9653", 0.0, 1.5, SP), ("9621", 60.5, None, 1)]),
]
# voz (9621): (inicio en el reel, entrada, salida) en el audio original
VOZ = [(0.35, 0.78, 3.12), (8.00, 3.34, 5.74), (10.55, 6.02, 8.52), (13.10, 8.98, 12.16),
       (24.20, 43.28, 45.86), (27.45, 46.95, 48.22), (30.10, 50.30, 53.14)]


def media():
    os.makedirs(W + "/piezas", exist_ok=True)
    pieces, f_cum = [], 0
    for name, end, items in SCENES:
        end_f = round(end * FPS)
        for k, (s, a, d, sp) in enumerate(items):
            n = (end_f - f_cum) if d is None else round(d * FPS)
            out_d = n / FPS; src_d = out_d * sp
            vf = (f"setpts=PTS/{sp}," if sp != 1 else "") + ("minterpolate=fps=30:mi_mode=blend," if sp < 1 else "") + \
                 f"fps={FPS},scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,format=yuv420p"
            i = len(pieces); out = f"{W}/piezas/p{i:02d}.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{src_d + 0.3:.3f}", "-i", SRC[s], "-an", "-vf", vf,
                            "-frames:v", str(n), "-c:v", "libx264", "-preset", "fast", "-crf", "15", out], check=True)
            pieces.append({"i": i, "scene": name, "src": s, "in": a, "dur": out_d, "speed": sp, "start": round(f_cum / FPS, 3)})
            f_cum += n
        assert f_cum == end_f, (name, f_cum, end_f)
    lst = f"{W}/piezas/lista.txt"
    open(lst, "w").write("".join(f"file 'p{p['i']:02d}.mp4'\n" for p in pieces))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vf",
                    f"tpad=stop_mode=add:stop_duration={DUR - f_cum / FPS:.3f}:color=0x121311", "-r", str(FPS), "-c:v", "libx264", "-preset", "fast",
                    "-crf", "16", "-pix_fmt", "yuv420p", f"{W}/base.mp4"], check=True)
    json.dump({"duration": DUR, "voz": VOZ, "piezas": pieces}, open(f"{W}/montaje.json", "w"), indent=1)
    print(f"base.mp4 · {f_cum / FPS:.2f} s de planos + cierre")


def audio():
    SR = 48000
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", SRC["9621"], "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    out = np.zeros(int(DUR * SR), np.float32); f = int(0.015 * SR)
    for t0, a, b in VOZ:
        seg = x[int(round(a * SR)):int(round(b * SR))].copy()
        seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        i = int(round(t0 * SR)); out[i:i + len(seg)] += seg
    out.tofile(f"{W}/_v.f32")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", f"{W}/_v.f32", "-c:a", "pcm_s24le", f"{W}/audio48k.wav"], check=True)
    os.remove(f"{W}/_v.f32")
    json.dump({"segments": [[0, DUR]], "duration": DUR}, open(f"{W}/words.json", "w"))
    print("voz 60 s ok")


{"media": media, "audio": audio}[sys.argv[1]]()

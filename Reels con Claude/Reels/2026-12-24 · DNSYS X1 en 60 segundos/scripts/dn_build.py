"""Reel «DNSYS X1 en 60 segundos» · montaje (1080x1920, 30 fps, 60 s) con 3 ganchos intercambiables.
  python dn_build.py plan | media | hooks | audio
La voz sale de las tomas del presentador (sin guion nuevo): se cortan frases y se colocan una tras otra con 0,1 s de aire."""
import json, os, subprocess, sys, glob
import numpy as np

UR = "/root/.claude/uploads/d01835c0-842d-5f46-b60e-65aa20332005"
def U(n): return glob.glob(f"{UR}/*IMG_{n}.MOV")[0]
SRC = {"9988": "/mnt/user-data/uploads/f70fb141-0c8e-4222-9843-6c01509a6947/IMG_9988.MOV",
       "0002": "/mnt/user-data/uploads/fc5db47f-a89e-4b5d-8ee2-c00061cb3449/IMG_0002.MOV",
       **{n: U(n) for n in ("0001", "9989", "9993", "9994", "9996", "9998")}}
SCR = "/tmp/claude-0/s/570087887910/scratchpad/dn"
P = "/home/user/editor-videos/Reels con Claude/Reels/2026-12-24 · DNSYS X1 en 60 segundos"
W = P + "/trabajo"
FPS, DUR, HOOK, GAP = 30, 60.0, 3.13, 0.14

# frases de voz: (id, fuente, entrada, salida) en el audio original
SEGS = [
    (1, "9988", 1.38, 3.88),   # DNSYS X1 en 60 segundos.
    (2, "0001", 1.52, 8.95),   # Este equipo está pensado para personas sanas ... aguantando su ritmo.
    (3, "0001", 9.00, 12.20),  # Se puede usar andando, corriendo o incluso en bicicleta.
    (4, "9988", 5.75, 9.78),   # Como veis es un exoesqueleto ligero de los más pequeños que hay en el mercado.
    (5, "9988", 10.45, 13.02), # Su superficie y su volumen es mucho más pequeñito.
    (6, "9988", 14.20, 17.95), # Es un equipo que se coloca también muy rápido en la cadera.
    (7, "9988", 31.90, 34.48), # tiene un anclaje en la cadera
    (8, "9988", 34.60, 35.55), # y estos anclajes
    (9, "9988", 36.45, 37.45), # para las rodillas.
    (10, "9988", 37.62, 41.60),# que permiten hacer un ajuste rápido con estas ruedas laterales.
    (11, "9994", 1.38, 9.25),  # pulsada larga enciende, doble clic play, clic corto pausa.
    (12, "9998", 1.70, 12.70), # no tiene modos, solo potencia: + a la derecha, - a la izquierda.
    (13, "9998", 12.62, 14.66),# o incluso entra en el modo resistencia.
]
# escenas: (nombre, ids de frases, [(fuente, entrada | "sync", duración | None)])
SCENES = [
    ("para quien", [2], [("0001", "sync", 5.4), ("0002", 0.6, None)]),
    ("donde se usa", [3], [("0002", 3.0, 1.1), ("0002", 18.4, 1.1), ("0002", 20.8, None)]),
    ("pequeno", [4, 5], [("9988", "sync", 2.3), ("9993", 0.3, None)]),
    ("colocacion", [6], [("9988", "sync", None)]),
    ("anclajes", [7, 8, 9], [("9989", 6.4, 2.0), ("9989", 11.8, 1.5), ("9989", 14.8, None)]),
    ("ruedas", [10], [("9988", "sync", None)]),
    ("botones", [11], [("9994", "sync", 3.0), ("9996", 2.5, 2.6), ("9994", "sync", None)]),
    ("potencia", [12], [("9998", "sync", 4.4), ("9996", 0.4, 3.6), ("9998", "sync", None)]),
    ("resistencia", [13], [("9998", "sync", None)]),
]
HOOKS = {
    "A": ("Tamaño", [("9988", 4.2, None, 1)]),
    "B": ("Correr", [("0002", 0.3, 1.2, 1), ("0002", 3.0, 1.1, 1), ("0002", 20.8, None, 1)]),
    "C": ("Se pone", [("9988", 17.0, None, 7.9)]),
}

def snap(src, t, lo, hi):
    """Lleva el corte al instante más silencioso entre t+lo y t+hi (a 16 kHz, ventanas de 10 ms)."""
    x = np.frombuffer(subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", SRC[src], "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                                     capture_output=True, check=True).stdout, np.int16).astype(np.float32)
    a, b = int((t + lo) * 16000), int((t + hi) * 16000)
    seg = x[a:b]; n = len(seg) // 160
    rms = np.sqrt((seg[:n * 160].reshape(n, 160) ** 2).mean(1))
    return (a + int(np.argmin(rms)) * 160 + 80) / 16000

def plan():
    cache = {}
    segs, t = [], 0.35
    for i, s, a, b in SEGS:
        if s not in cache:
            cache[s] = s
        a2, b2 = snap(s, a, -0.14, 0.02), snap(s, b, -0.02, 0.14)
        segs.append({"id": i, "src": s, "a": round(a2, 3), "b": round(b2, 3), "t0": round(t, 3), "dur": round(b2 - a2, 3)})
        t += (b2 - a2) + GAP
    end_at = round(t - GAP + 0.2, 3)
    scenes, i = [], 0
    for k, (name, ids, pcs) in enumerate(SCENES):
        first = next(s for s in segs if s["id"] == ids[0])
        nxt = next(s for s in segs if s["id"] == SCENES[k + 1][1][0]) if k + 1 < len(SCENES) else None
        start = first["t0"]
        end = nxt["t0"] if nxt else end_at
        scenes.append({"name": name, "ids": ids, "start": round(start, 3), "end": round(end, 3), "pieces": pcs})
    json.dump({"segs": segs, "scenes": scenes, "end_at": end_at, "hook": HOOK, "dur": DUR}, open(f"{W}/plan.json", "w"), indent=1)
    print(f"voz hasta {end_at:.2f} s · cierre {DUR - end_at:.2f} s")
    for s in segs: print(s)

def enc(src, a, n, sp, out):
    vf = (f"setpts=PTS/{sp}," if sp != 1 else "") + f"fps={FPS},scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,format=yuv420p"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "2", "-ss", f"{a:.3f}", "-t", f"{n / FPS * sp + 0.4:.3f}", "-i", SRC[src], "-an", "-vf", vf,
                    "-frames:v", str(n), "-c:v", "libx264", "-preset", "fast", "-crf", "15", out], check=True)

def concat(files, out, pad=None):
    lst = out + ".txt"; open(lst, "w").write("".join(f"file '{f}'\n" for f in files))
    vf = f"tpad=stop_mode=add:stop_duration={pad:.3f}:color=0x121311" if pad else "null"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vf", vf, "-r", str(FPS), "-c:v", "libx264", "-preset", "fast",
                    "-crf", "16", "-pix_fmt", "yuv420p", out], check=True)

def media():
    pl = json.load(open(f"{W}/plan.json")); os.makedirs(W + "/piezas", exist_ok=True)
    segs = {s["id"]: s for s in pl["segs"]}
    files, f_cum = [], round(HOOK * FPS)
    for k, sc in enumerate(pl["scenes"]):
        end_f = round(sc["end"] * FPS); first = segs[sc["ids"][0]]
        s0 = f_cum
        for j, (s, a, d) in enumerate(sc["pieces"]):
            n = (end_f - f_cum) if d is None else round(d * FPS)
            if a == "sync":
                a = first["a"] + (f_cum - round(first["t0"] * FPS)) / FPS if k else first["a"] + (f_cum - round(HOOK * FPS)) / FPS
                a = max(a, 0)
            out = f"{W}/piezas/s{k:02d}_{j}.mp4"; enc(s, a, n, 1, out); files.append(out); f_cum += n
        assert f_cum == end_f, (sc["name"], f_cum, end_f)
    body_dur = f_cum / FPS
    concat(files, f"{W}/cuerpo.mp4", pad=DUR - body_dur)   # el cierre se pinta en los gráficos; aquí solo tinta
    print(f"cuerpo ok · {body_dur - HOOK:.2f} s + cierre {DUR - body_dur:.2f} s")

def hooks():
    os.makedirs(W + "/hooks", exist_ok=True)
    for k, (label, pcs) in HOOKS.items():
        files, f_cum, tot = [], 0, round(HOOK * FPS)
        for j, (s, a, d, sp) in enumerate(pcs):
            n = (tot - f_cum) if d is None else round(d * FPS)
            out = f"{W}/hooks/{k}_{j}.mp4"; enc(s, a, n, sp, out); files.append(out); f_cum += n
        concat(files, f"{W}/hooks/hook_{k}.mp4")
        print("gancho", k, label)

def audio():
    pl = json.load(open(f"{W}/plan.json")); SR = 48000
    out = np.zeros(int(DUR * SR), np.float32); f = int(0.012 * SR)
    cache = {}
    for sg in pl["segs"]:
        if sg["src"] not in cache:
            raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", SRC[sg["src"]], "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
            cache[sg["src"]] = np.frombuffer(raw, np.float32)
        x = cache[sg["src"]]
        seg = x[int(round(sg["a"] * SR)):int(round(sg["b"] * SR))].copy()
        seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        i = int(round(sg["t0"] * SR)); out[i:i + len(seg)] += seg
    out.tofile(f"{W}/_v.f32")
    # golpe suave del gancho (grave + soplo corto), muy bajo bajo la voz
    t = np.arange(int(0.55 * SR)) / SR
    hit = (np.sin(2 * np.pi * 58 * t) * np.exp(-t * 9) * 0.55 + np.random.default_rng(1).standard_normal(len(t)) * np.exp(-t * 38) * 0.10).astype(np.float32)
    h = np.zeros_like(out); i0 = int(0.10 * SR); h[i0:i0 + len(hit)] = hit
    h.tofile(f"{W}/_h.f32")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", f"{W}/_v.f32", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", f"{W}/_h.f32",
                    "-filter_complex", "[0:a]highpass=f=80,afftdn=nr=10,loudnorm=I=-15:TP=-1.5:LRA=9[v];[1:a]volume=0.5[h];[v][h]amix=inputs=2:normalize=0,alimiter=limit=0.89",
                    "-c:a", "pcm_s24le", f"{W}/audio48k.wav"], check=True)
    for fn in ("_v.f32", "_h.f32"): os.remove(f"{W}/{fn}")
    print("audio ok")

{"plan": plan, "media": media, "hooks": hooks, "audio": audio}[sys.argv[1]]()

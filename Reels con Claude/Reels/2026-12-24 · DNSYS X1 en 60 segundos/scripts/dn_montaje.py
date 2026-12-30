"""DNSYS X1 en 60 segundos · montaje de cada versión (1080x1920, 30 fps, 60 s).
  python dn_montaje.py V1|V2|V3|V4|V5 plan|media|audio|musica
(plan: tiempos · media: base.mp4 · audio: voz colocada al sample · musica: sube la pista en los tramos sin voz → musica_mezcla.wav)"""
import json, os, subprocess, sys, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from dn_edl import *

V = sys.argv[1]; CFG = VERS[V]; W = f"{PROJ}/{CFG['dir']}/trabajo"; os.makedirs(W + "/piezas", exist_ok=True)
BEAT = END_AT / CFG["bars"] / 4                                                   # la pista de música cierra justo en la pantalla final


def plan():
    segs, scenes, t = [], [], LEAD
    for k, sc in enumerate(CFG["scenes"]):
        if sc["ph"]:
            if k: t += sc.get("gap", 0.15)
            t_voice = t
            for ph in sc["ph"]:
                t += sc.get("pausa", {}).get(ph, 0)                               # respiro extra antes de una frase
                for i, (s, a, b) in enumerate(PH[ph][0]):
                    t += sc.get("pausa", {}).get(f"{ph}#{i}", 0)                  # o antes de un trozo de la frase: deja respirar el plano detalle
                    segs.append({"ph": ph, "src": s, "a": a, "b": b, "t0": round(t, 4)}); t += b - a + INNER
                t += 0.04
            t -= INNER + 0.04
            start = 0.0 if k == 0 else t_voice - JCUT - sc.get("antes", 0)        # «antes»: la imagen de la escena entra un poco antes que su frase
        elif "beats" in sc:                                                       # tramo sin voz entre frases, medido en golpes de la música
            start, t = BEAT * sc["beats"][0], BEAT * sc["beats"][1]
        else:
            start = t + 0.12                                                      # montaje sin voz
        scenes.append({"n": sc["n"], "start": round(start, 4), "ph": sc["ph"]})
    for k, sc in enumerate(scenes):
        sc["end"] = scenes[k + 1]["start"] if k + 1 < len(scenes) else END_AT
    fr = lambda x: int(round(x * FPS))

    def T(anchor):
        ph, st = anchor.split("@"); st = float(st)
        for s in (s for s in segs if s["ph"] == ph):
            if st <= s["b"] + 1e-6: return s["t0"] + max(st - s["a"], 0)
        raise ValueError(anchor)

    pieces = []
    for sc, cfg in zip(scenes, CFG["scenes"]):
        f0, f1 = fr(sc["start"]), fr(sc["end"]); f = f0
        for src, a, until, sp, *crop in cfg["v"]:
            if until is None: g = f1
            elif isinstance(until, str) and until.startswith("beat:"): g = fr(BEAT * float(until[5:]))
            elif isinstance(until, str): g = fr(T(until) - JCUT)
            elif sc["ph"]: g = f + fr(until)
            else: g = f0 + int(round((f1 - f0) * until)) if not pieces or pieces[-1]["scene"] != sc["n"] else f + int(round((f1 - f0) * until))
            g = min(g, f1)
            if src != "sync":
                pieces.append({"scene": sc["n"], "src": src, "in": a, "sp": sp, "f": f, "n": g - f, "kind": "P" if src in P_SRC and sp < 3 else "C", **({"crop": crop[0]} if crop else {}), **({"luz": crop[1]} if len(crop) > 1 else {})})
            else:                                                                 # plano sincronizado con la voz; si la frase está cortada, salta con ella
                q = f
                while q < g:
                    act = [s for s in segs if fr(s["t0"] - JCUT) <= q][-1]
                    nxt = [fr(s["t0"] - JCUT) for s in segs if fr(s["t0"] - JCUT) > q and s["ph"] in sc["ph"]]
                    e = min([g] + nxt)
                    pieces.append({"scene": sc["n"], "src": act["src"], "in": round(act["a"] + q / FPS - act["t0"], 4), "sp": 1, "f": q, "n": e - q, "kind": "P" if act["src"] in P_SRC else "C", **({"crop": crop[0]} if crop else {})})
                    q = e
            f = g
        assert f == f1, (sc["n"], f, f1)
    assert pieces[0]["f"] == 0 and sum(p["n"] for p in pieces) == fr(END_AT), sum(p["n"] for p in pieces)
    json.dump({"v": V, "segs": segs, "scenes": scenes, "pieces": pieces, "beat": BEAT, "end_at": END_AT, "dur": DUR}, open(f"{W}/plan.json", "w"), indent=1, ensure_ascii=False)
    print(f"{V} · voz hasta {segs[-1]['t0'] + segs[-1]['b'] - segs[-1]['a']:.2f} s · {len(pieces)} planos · beat {BEAT:.3f}")
    for p in pieces: print(f"  {p['f'] / FPS:6.2f}  {p['n'] / FPS:5.2f}s  {p['kind']} {p['src']} @{p['in']:.2f} x{p['sp']}  {p['scene']}")


def enc(p, out):
    sp = p["sp"]; n = p["n"]; blur = f"tmix=frames={int(round(sp)) | 1}," if sp > 3 else ""             # cámara rápida con obturador de 180°
    z, fx, fy, *hasta = p.get("crop") or (1, .5, .5)
    if hasta: fx, fy = (f"({a}+({b - a:.4f})*(0.5-0.5*cos(PI*min(n/{max(n - 1, 1)}\\,1))))" for a, b in ((fx, hasta[0]), (fy, hasta[1])))      # encuadre que acompaña a la pieza
    nitidez = "unsharp=5:5:0.45:5:5:0," if z >= 1.3 else ""                         # recupera definición en los planos detalle ampliados
    luz = f"curves=master='{p['luz']}'," if p.get("luz") else ""                    # abre las sombras de un plano oscuro
    vf = f"{blur}setpts=(PTS-STARTPTS)/{sp},fps={FPS},scale={2 * round(540 * z)}:{2 * round(960 * z)}:flags=lanczos,crop=1080:1920:(iw-1080)*{fx}:(ih-1920)*{fy},{nitidez}{luz}setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.2"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "2", "-ss", f"{max(p['in'], 0):.3f}", "-t", f"{n / FPS * sp + 0.3:.3f}", "-i", SRC[p["src"]], "-an", "-vf", vf,
                    "-frames:v", str(n), "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-threads", "2", out], check=True)


def media():
    pl = json.load(open(f"{W}/plan.json"))
    outs = [f"{W}/piezas/{p['src']}_{round(p['in'] * 1000)}_{p['n']}_{p['sp']}{'_z' + '-'.join(map(str, p['crop'])) if p.get('crop') else ''}{'_luz' if p.get('luz') else ''}.mp4" for p in pl["pieces"]]     # el nombre lleva los parámetros: solo se recodifica lo que cambia
    keep = {os.path.basename(o) for o in outs}
    for f in os.listdir(W + "/piezas"):
        if f not in keep: os.remove(f"{W}/piezas/{f}")
    todo = [(p, o) for p, o in zip(pl["pieces"], outs) if not os.path.isfile(o)]
    with ThreadPoolExecutor(2) as ex: list(ex.map(lambda q: (enc(q[0], o := q[1] + ".tmp.mp4"), os.replace(o, q[1])), todo))
    for p, o in zip(pl["pieces"], outs):
        n = int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", o], capture_output=True, text=True).stdout.strip().strip(","))
        assert n == p["n"], (o, n, p)
    lst = f"{W}/piezas/lista.txt"; open(lst, "w").write("".join(f"file '{o}'\n" for o in outs))
    os.makedirs(f"{PROJ}/{CFG['dir']}/graficos/assets", exist_ok=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vf", f"tpad=stop_mode=add:stop_duration={DUR - END_AT:.3f}:color=0x121311", "-r", str(FPS),
                    "-frames:v", str(int(DUR * FPS)), "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-g", "15", "-pix_fmt", "yuv420p", f"{W}/base.tmp.mp4"], check=True)
    os.replace(f"{W}/base.tmp.mp4", f"{PROJ}/{CFG['dir']}/graficos/assets/base.mp4")
    print(V, "base ok")


GAIN = {"9988": 1.0, "0001": 1.0, "9994": -3.5, "9998": 1.0, "0007": -1.0, "9995": 2.0}   # dB para igualar tomas


def audio():
    pl = json.load(open(f"{W}/plan.json")); SR = 48000
    out = np.zeros(int(DUR * SR), np.float32); fi, fo = int(0.018 * SR), int(0.03 * SR); cache = {}
    for sg in pl["segs"]:
        s = sg["src"]
        if s not in cache:
            raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", SRC[s], "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
            cache[s] = np.frombuffer(raw, np.float32)
        seg = cache[s][int(round(sg["a"] * SR)):int(round(sg["b"] * SR))].copy() * 10 ** (GAIN[s] / 20)
        seg[:fi] *= np.linspace(0, 1, fi); seg[-fo:] *= np.linspace(1, 0, fo)
        i = int(round(sg["t0"] * SR)); out[i:i + len(seg)] += seg
    x = (np.clip(out, -1, 1) * 32767).astype(np.int16)
    w = wave.open(f"{W}/audio48k.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes()); w.close()
    json.dump({"segments": [[0, DUR]], "duration": DUR}, open(f"{W}/words.json", "w"))
    print(V, "voz ok")


def musica(db=7.0):
    """La mezcla deja la música 12 dB bajo la voz: en las escenas sin voz (caja abriéndose, final corriendo) se sube para que no se caiga la energía."""
    pl = json.load(open(f"{W}/plan.json")); w = wave.open(f"{W}/musica.wav"); sr, ch = w.getframerate(), w.getnchannels(); assert w.getsampwidth() == 2
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, ch); t = np.arange(len(x)) / sr; g = np.zeros(len(x))
    for sc in pl["scenes"]:
        if not sc["ph"]: g = np.maximum(g, np.interp(t, [sc["start"] - .06, sc["start"], sc["end"] - .05, sc["end"] + .15], [0, 1, 1, 0]))
    x *= (10 ** (g * db / 20))[:, None]; x *= min(1, 32000 / np.abs(x).max())
    o = wave.open(f"{W}/musica_mezcla.wav", "wb"); o.setnchannels(ch); o.setsampwidth(2); o.setframerate(sr); o.writeframes(x.round().astype(np.int16).tobytes()); o.close()
    print(V, "música ok")


for m in sys.argv[2:]: {"plan": plan, "media": media, "audio": audio, "musica": musica}[m]()

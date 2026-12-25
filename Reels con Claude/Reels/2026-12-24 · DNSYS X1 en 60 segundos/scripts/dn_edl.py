"""DNSYS X1 en 60 segundos · datos de montaje de las 3 versiones (frases de voz, subtítulos, planos y gráficos).
Todo lo que dice el presentador sale de sus tomas; aquí solo se decide el orden, los cortes y qué se ve encima."""
import glob

UR = "/root/.claude/uploads/d01835c0-842d-5f46-b60e-65aa20332005"
U = lambda n: glob.glob(f"{UR}/*IMG_{n}.MOV")[0]
SRC = {"9988": "/mnt/user-data/uploads/f70fb141-0c8e-4222-9843-6c01509a6947/IMG_9988.MOV",
       "0002": "/mnt/user-data/uploads/fc5db47f-a89e-4b5d-8ee2-c00061cb3449/IMG_0002.MOV",
       **{n: U(n) for n in ("0001", "0003", "0004", "0007", "0034", "9989", "9990", "9991", "9993", "9994", "9995", "9996", "9998")}}
SCR = "/tmp/claude-0/s/570087887910/scratchpad/dn"          # wav de 16 kHz y transcripciones con tiempos por palabra
PROJ = "/home/user/editor-videos/Reels con Claude/Reels/2026-12-24 · DNSYS X1 en 60 segundos"
FPS, DUR, END_AT = 30, 60.0, 57.0
LEAD, INNER, JCUT = 0.30, 0.08, 0.05                          # primera frase · aire dentro de una frase cortada · la imagen entra antes que la voz

# ---------------------------------------------------------------- frases: [(toma, entrada, salida)] + subtítulo («|» separa pantallas, *así* la palabra clave)
PH = {
    "intro":     ([("9988", 1.72, 4.00)], ""),                                   # DNSYS X1 en 60 segundos (lo dice el título del gancho)
    "ligero":    ([("9988", 6.30, 9.84)], "Como veis es|un exoesqueleto *ligero*|de los más *pequeños*|que hay en el|mercado"),
    "volumen":   ([("9988", 10.52, 13.05)], "Su superficie|y su volumen|es mucho más *pequeñito*"),
    "rapido":    ([("9988", 14.90, 18.00)], "es un equipo|que se coloca|también muy *rápido*|en la *cadera*"),
    "velcro":    ([("9988", 19.91, 20.78), ("9988", 22.58, 24.00)], "Va con *velcro*|y existe de|diferentes *tallas*"),
    "anclajes":  ([("9988", 31.97, 33.00), ("9988", 33.85, 34.48), ("9988", 34.50, 35.58), ("9988", 36.62, 37.36)], "tiene un anclaje|en la *cadera*|y estos anclajes|para las *rodillas*"),
    "ruedas":    ([("9988", 38.22, 41.57)], "Que permiten|hacer un ajuste rápido|con estas *ruedas*|laterales"),
    "espalda":   ([("9995", 2.52, 4.67)], "se enciende y se apaga|con un botón|que está en la *espalda*"),
    "encender":  ([("9994", 1.83, 3.60)], ""),                                   # estas tres las cuenta la tarjeta
    "play":      ([("9994", 4.83, 6.74)], ""),
    "pausa":     ([("9994", 7.24, 9.26)], ""),
    "modos":     ([("9998", 2.03, 6.16)], "Este equipo|no tiene modos|de funcionamiento|simplemente tiene|más o menos *potencia*"),
    "mas":       ([("9998", 6.49, 7.83), ("9998", 8.09, 9.73)], "Con el lado derecho|hay un más|en el que se va|subiendo de potencia"),
    "menos":     ([("9998", 10.06, 12.74)], "Y en el lado izquierdo|un menos|en el que se va|restando potencia"),
    "resist":    ([("9998", 12.96, 17.80)], "O incluso entra|en el modo resistencia|para hacer|entrenamientos|y que cueste más|mover las piernas"),
    "z1":        ([("0007", 2.43, 7.20)], "Y el X1|también es compatible|con el Z1|el modelo de DNSYS|que tiene para|las rodillas"),
    "sanas":     ([("0001", 1.86, 8.88)], "Este equipo está|pensado para|personas que están|*sanas*|es decir|aquellos que son|*deportistas*|o lo han sido|y que quieren seguir|aguantando|su *ritmo*"),
    "sanas_c":   ([("0001", 1.86, 6.33)], "Este equipo está|pensado para|personas que están|*sanas*|es decir|aquellos que son|*deportistas*"),
    "usar":      ([("0001", 9.37, 12.02)], "Se puede usar|*andando*|*corriendo*|o incluso en|*bicicleta*"),
}
FIX = {"densis": "DNSYS", "densis,": "DNSYS"}                                     # whisper no conoce la marca

# ---------------------------------------------------------------- planos: (toma | "sync", entrada, hasta, velocidad) · hasta = segundos | "frase@segundo de la toma" | None (hasta el final de la escena)
S = "sync"
Z34 = (1.12, 1.0, 0.7)                                                          # reencuadre del maletín (ampliación, x, y): la cara queda fuera de los textos
BOTON = [(S, 0, "encender@1.83", 1), ("9993", 3.55, "play@4.83", 1), (S, 0, None, 1)]
VERS = {
    "V1": {
        "dir": "V1 · Sorpresa de tamaño", "bars": 28, "style": "indie", "seed": 1, "key": -5,
        "hook": ("TODO CABE AQUÍ",),
        "scenes": [
            {"n": "gancho", "ph": ["intro"], "v": [("0034", 0.05, 0.75, 1, Z34), ("0034", 2.02, None, 0.62, Z34)]},
            {"n": "ligero", "ph": ["ligero"], "gap": 0.42, "v": [(S, 0, None, 1)]},
            {"n": "volumen", "ph": ["volumen"], "v": [("9993", 0.0, None, 1)]},
            {"n": "cadera", "ph": ["rapido"], "v": [(S, 0, "rapido@16.85", 1), ("9991", 1.62, None, 1)]},
            {"n": "anclajes", "ph": ["anclajes"], "v": [("9991", 2.95, "anclajes@34.50", 1), ("9989", 6.3, None, 1)]},
            {"n": "ruedas", "ph": ["ruedas"], "v": [(S, 0, "ruedas@39.98", 1), ("9990", 2.7, None, 1)]},
            {"n": "boton", "ph": ["espalda", "encender", "play", "pausa"], "gap": 0.2, "v": BOTON},
            {"n": "potencia", "ph": ["modos", "mas", "menos"], "gap": 0.2, "v": [(S, 0, "mas@6.49", 1), ("9996", 5.95, "menos@10.06", 1), (S, 0, None, 1)]},
            {"n": "z1", "ph": ["z1"], "gap": 0.2, "v": [(S, 0, None, 1)]},
            {"n": "para quien", "ph": ["sanas", "usar"], "gap": 0.2, "v": [(S, 0, "sanas@4.42", 1), ("0002", 0.15, "sanas@6.41", 1), (S, 0, "usar@9.37", 1), ("0002", 2.75, "usar@10.52", 1),
                                                                         ("0002", 21.85, "usar@11.26", 1), (S, 0, None, 1)]},
            {"n": "montaje", "ph": [], "v": [("0003", 1.75, 0.5, 1), ("0004", 0.2, None, 1)]},
        ]},
    "V2": {
        "dir": "V2 · Para deportistas", "bars": 32, "style": "garage", "seed": 2, "key": -5,
        "hook": ("ANDA", "CORRE", "PEDALEA"),
        "scenes": [
            {"n": "gancho", "ph": ["intro"], "v": [("0004", 0.70, "beat:2", 1), ("0002", 21.75, "beat:4", 1), ("9993", 5.35, None, 1)]},
            {"n": "para quien", "ph": ["sanas"], "gap": 0.42, "v": [(S, 0, "sanas@4.42", 1), ("0002", 0.15, "sanas@6.41", 1), (S, 0, None, 1)]},
            {"n": "donde", "ph": ["usar"], "v": [("0002", 2.75, "usar@10.52", 1), ("0002", 19.3, "usar@11.26", 1), (S, 0, None, 1)]},
            {"n": "ligero", "ph": ["ligero"], "v": [(S, 0, None, 1)]},
            {"n": "volumen", "ph": ["volumen"], "v": [("0034", 0.05, 0.55, 1, Z34), ("0034", 2.02, None, 0.72, Z34)]},
            {"n": "cadera", "ph": ["rapido", "velcro"], "v": [(S, 0, "rapido@17.10", 1), ("9991", 1.4, None, 1)]},
            {"n": "boton", "ph": ["espalda", "encender", "play", "pausa"], "gap": 0.2, "v": BOTON},
            {"n": "potencia", "ph": ["modos", "mas", "menos"], "gap": 0.2, "v": [(S, 0, "mas@6.49", 1), ("9996", 5.95, "menos@10.06", 1), (S, 0, "menos@11.16", 1), ("9993", 0.0, None, 1)]},
            {"n": "resistencia", "ph": ["resist"], "v": [(S, 0, "resist@14.90", 1), ("0002", 11.6, "resist@16.12", 1), (S, 0, None, 1)]},
            {"n": "z1", "ph": ["z1"], "gap": 0.2, "v": [(S, 0, None, 1)]},
            {"n": "montaje", "ph": [], "v": [("0002", 3.6, 0.38, 1), ("0002", 16.0, 0.33, 1), ("0003", 2.0, None, 1)]},
        ]},
    "V3": {
        "dir": "V3 · Paso a paso", "bars": 26, "style": "indie", "seed": 3, "key": -3,
        "hook": ("ASÍ SE PONE",),
        "scenes": [
            {"n": "gancho", "ph": ["intro"], "v": [("9988", 14.4, 1.6, 11.0), ("9989", 2.2, None, 5.0)]},
            {"n": "caja", "ph": ["ligero"], "gap": 0.42, "v": [("0034", 0.05, 0.85, 1, Z34), ("0034", 1.98, None, 0.56, Z34)]},
            {"n": "cadera", "ph": ["rapido"], "v": [(S, 0, None, 1)]},
            {"n": "velcro", "ph": ["velcro"], "v": [("9991", 1.45, None, 1)]},
            {"n": "rodillas", "ph": ["anclajes"], "v": [("9993", 4.8, "anclajes@34.50", 1), ("9989", 14.3, None, 1)]},
            {"n": "ruedas", "ph": ["ruedas"], "v": [(S, 0, "ruedas@39.98", 1), ("9990", 2.7, None, 1)]},
            {"n": "boton", "ph": ["espalda", "encender", "play", "pausa"], "gap": 0.2, "v": BOTON},
            {"n": "potencia", "ph": ["modos", "mas", "menos"], "gap": 0.2, "v": [(S, 0, "mas@6.49", 1), ("9996", 5.95, "menos@10.06", 1), (S, 0, "menos@11.16", 1), ("9993", 0.0, None, 1)]},
            {"n": "resistencia", "ph": ["resist"], "v": [(S, 0, "resist@14.90", 1), ("0002", 15.7, "resist@16.12", 1), (S, 0, None, 1)]},
            {"n": "z1", "ph": ["z1"], "gap": 0.2, "v": [(S, 0, None, 1)]},
            {"n": "para quien", "ph": ["sanas_c", "usar"], "gap": 0.2, "pausa": {"usar": 0.15}, "v": [(S, 0, "sanas_c@4.42", 1), ("0002", 0.15, "usar@9.37", 1), ("0003", 2.2, "usar@10.52", 1),
                                                                           ("0002", 21.85, "usar@11.26", 1), (S, 0, None, 1)]},
            {"n": "montaje", "ph": [], "v": [("0004", 0.35, None, 1)]},
        ]},
}
P_SRC = {"9988", "0001", "0007", "9995", "9998"}                                   # tomas con el presentador hablando a cámara

"""DNSYS X1 en 60 segundos · datos de montaje de cada versión (frases de voz, subtítulos, planos y gráficos).
Todo lo que dice el presentador sale de sus tomas; aquí solo se decide el orden, los cortes y qué se ve encima."""
import glob

UR = "/root/.claude/uploads/d01835c0-842d-5f46-b60e-65aa20332005"
U = lambda n: glob.glob(f"{UR}/*IMG_{n}.MOV")[0]
SRC = {"9988": "/mnt/user-data/uploads/f70fb141-0c8e-4222-9843-6c01509a6947/IMG_9988.MOV",
       "0002": "/mnt/user-data/uploads/fc5db47f-a89e-4b5d-8ee2-c00061cb3449/IMG_0002.MOV",
       **{n: U(n) for n in ("0001", "0003", "0004", "0007", "0034", "9989", "9990", "9991", "9993", "9994", "9995", "9996", "9998")}}
SCR = "/tmp/claude-0/s/570087887910/scratchpad/dn"          # wav de 16 kHz y transcripciones con tiempos por palabra
PROJ = "/home/user/editor-videos/Reels con Claude/Reels/2026-12-24 · DNSYS X1 en 60 segundos"
SRC["gancho"] = f"{PROJ}/V4 · Corriendo/trabajo/gancho.mp4"                       # arranque de la V4: corredor con el título detrás (lo genera dn_gancho.py)
SRC.update({f"c_{n}": f"{PROJ}/V5 · A la carrera/trabajo/carreras/{n}.mp4" for n in ("gancho", "lado", "sube", "entrena", "arbol", "llega")})      # carreras de la V5, con una cámara que sigue al corredor (dn_carreras_v5.py)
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
    "ligero_c":  ([("9988", 6.30, 7.92)], "Como veis es|un exoesqueleto|*ligero*"),
    "usar_p":    ([("0001", 9.37, 10.51), ("0001", 10.54, 12.02)], "Se puede usar|*andando*|*corriendo*|o incluso en|*bicicleta*"),        # partida tras «andando», para poder dejar aire
    "menos_c":   ([("9998", 10.06, 11.36)], "Y en el lado izquierdo|un *menos*"),
    # las mismas frases sin su silencio interno (0,3 s); el salto cae siempre en un cambio de plano
    "rapido_c":  ([("9988", 14.90, 17.04), ("9988", 17.30, 18.00)], "es un equipo|que se coloca|también muy *rápido*|en la *cadera*"),
    "resist_c":  ([("9998", 12.96, 14.70), ("9998", 14.97, 17.80)], "O incluso entra|en el modo resistencia|para hacer|entrenamientos|y que cueste más|mover las piernas"),
    "z1_c":      ([("0007", 2.43, 4.86), ("0007", 5.14, 7.20)], "Y el X1|también es compatible|con el Z1|el modelo de DNSYS|que tiene para|las rodillas"),
    "solo_pot":  ([("9998", 4.10, 6.16)], "simplemente tiene|más o menos *potencia*"),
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


def Z(z, cx, cy, sx=.5, sy=.42):                                                  # plano detalle: el punto (cx, cy) de la toma cae en el punto (sx, sy) de la pantalla, con ampliación z
    m = 1 - 1 / z; c = lambda v: round(max(0., min(1., v)), 4)
    return (z, c((cx - sx / z) / m), c((cy - sy / z) / m))


def Zm(z, a, b, sx=.5, sy=.42):                                                   # igual, pero el encuadre viaja del punto a al punto b durante el plano
    return Z(z, *a, sx, sy) + Z(z, *b, sx, sy)[1:]


# V4 (guion del usuario): corriendo con el título grande → la caja abriéndose a cortes → cómo se pone, y cada cosa que nombra corta a su plano detalle
VERS["V4"] = {
    "dir": "V4 · Corriendo", "bars": 32, "style": "garage", "seed": 4, "key": -2, "hook": ("DNSYS X1", "EN 60 SEGUNDOS"),
    "scenes": [
        {"n": "gancho", "ph": ["intro"], "v": [("gancho", 0, None, 1)]},
        {"n": "caja", "ph": [], "beats": (6, 11), "v": [("0034", 0.05, "beat:7", 1, (1.27, .5, 1.0)), ("0034", 0.40, "beat:8", 1, Zm(1.9, (.42, .72), (.53, .77))), ("0034", 2.02, "beat:9", 1, Z(1.35, .50, .62)), ("0034", 2.38, "beat:10", 1, (1.27, 1.0, 1.0)),
                                                      ("0034", 2.86, None, 0.62, Z(1.7, .55, .68))]},
        {"n": "ligero", "ph": ["ligero_c", "volumen"], "gap": 0.05, "v": [("0034", 3.13, "ligero_c@6.96", 0.62, Z(1.7, .55, .68)), (S, 0, "volumen@11.82", 1), (S, 0, None, 1, Z(2.05, .38, .765, .5, .5))]},
        {"n": "cadera", "ph": ["rapido", "velcro"], "gap": 0.25, "pausa": {"velcro": 0.12},
         "v": [(S, 0, "rapido@17.32", 1), ("9993", 0.12, "velcro@19.91", 1, Z(1.75, .58, .66)), ("9991", 1.95, "velcro@22.58", 1, Z(1.5, .60, .58)),
               (S, 0, "velcro@23.66", 1), ("9991", 4.35, None, 1, Z(1.5, .50, .60))]},
        {"n": "anclajes", "ph": ["anclajes", "ruedas"], "gap": 0.44, "pausa": {"anclajes#2": 0.12, "ruedas": 0.08},
         "v": [(S, 0, "anclajes@33.85", 1), ("9993", 5.25, "anclajes@34.50", 1, Z(1.7, .70, .68)), ("9989", 1.95, "anclajes@36.62", 1, Z(1.5, .40, .52)),
               ("9989", 14.2, "ruedas@38.22", 1, Z(1.7, .50, .54)), (S, 0, "ruedas@39.18", 1), ("9989", 7.5, "ruedas@40.33", 1, Z(1.7, .45, .57)), ("9990", 2.9, None, 1, Z(1.9, .48, .58))]},
        {"n": "boton", "ph": ["espalda", "encender", "play", "pausa"], "gap": 0.25, "v": [(S, 0, "espalda@3.30", 1), ("9993", 3.5, "encender@1.83", 1, Z(1.8, .38, .60)), (S, 0, "play@4.83", 1, Z(1.6, .62, .64)),
                                                                                        (S, 0, "play@5.64", 1, Z(1.9, .64, .66)), ("0003", 1.38, "pausa@7.24", 1, Zm(1.75, (.74, .57), (.62, .59))),        # play: arranca a andar
                                                                                        (S, 0, "pausa@8.36", 1, Z(1.6, .62, .66)), ("0003", 0.25, None, 1, Z(1.75, .76, .58))]},                             # pausa: parado
        {"n": "potencia", "ph": ["mas", "menos"], "gap": 0.25, "v": [(S, 0, "mas@7.22", 1), ("9996", 5.9, "mas@8.56", 1, Z(1.6, .42, .64)), ("9996", 7.6, "menos@10.06", 1, Z(2.1, .40, .66)),
                                                                   (S, 0, "menos@10.78", 1), ("9993", 0.70, None, 0.5, Zm(1.7, (.56, .65), (.29, .70)))]},
        {"n": "resistencia", "ph": ["resist"], "gap": 0.2, "v": [(S, 0, "resist@14.98", 1), ("0002", 15.25, "resist@16.10", 1, Z(2.0, .45, .50)), ("0002", 0.55, None, 1, Z(1.5, .55, .72))]},
        {"n": "z1", "ph": ["z1"], "gap": 0.25, "v": [(S, 0, "z1@4.16", 1), (S, 0, "z1@6.40", 1, Z(2.1, .44, .70)), (S, 0, None, 1, Z(1.25, .45, .70, .5, .6))]},
        {"n": "para quien", "ph": ["sanas_c", "usar"], "gap": 0.25, "pausa": {"usar": 0.1}, "v": [(S, 0, "sanas_c@4.42", 1), (S, 0, "sanas_c@5.62", 1, Z(1.3, .50, .52, .5, .42)), ("0002", 2.95, "usar@9.37", 1), ("0004", 0.22, "usar@10.56", 1, Z(1.1, .50, .45)),
                                                                        ("0002", 19.52, "usar@11.22", 1, Z(1.6, .52, .55)), (S, 0, None, 1)]},
        {"n": "final", "ph": [], "v": [("0002", 4.2, None, 1)]},
    ]}
# V5 (mismo formato, otro vídeo): manda la carrera. Arranca corriendo de espaldas, la caja solo en tres planos y cada pieza que nombra corta a su plano detalle, varios en plena carrera
VERS["V5"] = {
    "dir": "V5 · A la carrera", "bars": 32, "style": "indie", "seed": 5, "key": -2, "hook": ("DNSYS X1", "EN 60 SEGUNDOS"),
    "scenes": [
        {"n": "gancho", "ph": ["intro"], "v": [("c_gancho", 0, None, 1)]},
        {"n": "caja", "ph": [], "beats": (6, 11), "v": [("0034", 0.0, "beat:9", 0.49, Z(1.35, .53, .63, .5, .5)), ("0034", 2.31, None, 0.5, Z(1.27, .55, .62, .5, .5))]},                          # 1 la caja · 2 abierta
        {"n": "ligero", "ph": ["ligero_c", "volumen"], "gap": 0.30, "antes": 0.05, "v": [("0034", 2.86, "volumen@10.52", 0.40, Z(1.75, .46, .655, .5, .40), "0/0 0.12/0.21 0.35/0.45 0.7/0.76 1/1"),                                      # 3 con el exoesqueleto, y punto
                                                                                       (S, 0, "volumen@11.82", 1), (S, 0, None, 1, Z(2.05, .38, .765, .5, .5))]},
        {"n": "usar", "ph": ["usar_p"], "gap": 0.22, "v": [("0003", 1.95, "usar_p@10.54", 1, Zm(1.3, (.70, .58), (.45, .60))), ("c_lado", 0, "usar_p@11.22", 1), (S, 0, None, 1)]},
        {"n": "cadera", "ph": ["rapido_c", "velcro"], "gap": 0.22, "pausa": {"velcro": 0.15, "velcro#1": 0.15},
         "v": [(S, 0, "rapido_c@17.30", 1), ("0002", 0.32, "velcro@19.91", 0.5, Z(2.2, .68, .52)), ("9991", 2.30, "velcro@22.58", 1, Z(1.7, .42, .58)), ("9993", 1.55, None, 1, Z(1.8, .50, .60))]},
        {"n": "anclajes", "ph": ["anclajes", "ruedas"], "gap": 0.25, "pausa": {"anclajes#2": 0.25, "ruedas": 0.1},
         "v": [(S, 0, "anclajes@33.85", 1), ("9996", 4.55, "anclajes@34.50", 1, Z(1.7, .45, .62)), ("9989", 11.25, "anclajes@36.62", 1, Z(1.7, .62, .50)), ("0004", 1.0, "ruedas@38.22", 0.5, Zm(1.9, (.53, .52), (.58, .53))),
               (S, 0, "ruedas@39.18", 1), ("9989", 17.0, "ruedas@40.33", 1, Z(1.75, .55, .54)), ("9990", 1.5, None, 1, Z(1.6, .36, .58, .45, .42))]},
        {"n": "boton", "ph": ["espalda", "encender", "play", "pausa"], "gap": 0.22, "pausa": {"pausa": 0.25}, "v": [(S, 0, "espalda@3.30", 1), ("9993", 2.55, "encender@1.83", 1, Z(1.9, .52, .60)), (S, 0, "play@4.83", 1, Z(2.0, .62, .66)),
                                                                                        (S, 0, "play@5.64", 1, Z(1.6, .62, .64)), ("0002", 2.72, "pausa@7.24", 1, Z(1.12, .50, .5, .55, .46)),       # play: sale corriendo
                                                                                        (S, 0, "pausa@8.36", 1, Z(2.0, .62, .66)), ("0002", 1.62, None, 1, (1.1, 0, 0))]},            # pausa: se para y pulsa
        {"n": "potencia", "ph": ["mas", "menos_c"], "gap": 0.22, "v": [(S, 0, "mas@7.22", 1), ("9996", 7.3, "mas@8.56", 1, Z(1.9, .45, .64)), ("c_sube", 0, "menos_c@10.06", 1), (S, 0, "menos_c@10.78", 1), ("9993", 0.05, None, 0.6, Z(1.9, .60, .64))]},
        {"n": "resistencia", "ph": ["resist_c"], "gap": 0.3, "v": [(S, 0, "resist_c@14.97", 1), ("c_entrena", 0, "resist_c@16.64", 1), ("0002", 0.84, None, 0.5, Z(2.1, .62, .74))]},
        {"n": "z1", "ph": ["z1_c"], "gap": 0.22, "v": [(S, 0, "z1_c@4.16", 1), (S, 0, "z1_c@5.14", 1, Z(1.45, .45, .52, .5, .45)), (S, 0, "z1_c@6.40", 1, Z(2.0, .42, .60, .5, .45)), (S, 0, None, 1, Z(1.35, .45, .72, .5, .55))]},
        {"n": "para quien", "ph": ["sanas"], "gap": 0.22, "v": [(S, 0, "sanas@4.94", 1), ("c_arbol", 0, "sanas@7.40", 1), ("c_llega", 0, None, 1)]},
    ]}
P_SRC = {"9988", "0001", "0007", "9995", "9998"}                                   # tomas con el presentador hablando a cámara

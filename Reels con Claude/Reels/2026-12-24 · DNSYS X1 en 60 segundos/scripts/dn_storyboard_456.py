"""DNSYS X1 · storyboards de las ideas 4, 5 y 6 (sin montar). Cada escena se escribe una sola vez aquí y salen dos ficheros:
   «Storyboards (3 ideas nuevas).pdf» (con fotogramas reales y los rótulos en su sitio) y «.md» (toma y segundo de cada plano, para montarlas).
   Los tiempos se calculan con las frases de voz, igual que en dn_montaje.py.   Uso: python3 scripts/dn_storyboard_456.py"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from dn_edl import PH, SRC, LEAD, INNER, JCUT, END_AT
PROJ = os.path.dirname(AQUI); EST = os.path.join(PROJ, "..", "..", "Mi estilo"); EST = os.path.abspath(EST)
TMP = os.path.join(PROJ, "trabajo", "sb456"); os.makedirs(TMP, exist_ok=True)
NOMBRE = "Storyboards (3 ideas nuevas)"

# ---------------------------------------------------------------- voz: frases nuevas (cortadas en silencios) y tiempos
NUEVAS = {
    "ligero_c":   ([("9988", 6.30, 7.92)], "Como veis es un exoesqueleto ligero"),
    "resist_g":   ([("9998", 13.28, 17.80)], "Entra en el modo resistencia para hacer entrenamientos y que cueste más mover las piernas (entrada con fundido corto)"),
    "solo_pot":   ([("9998", 4.10, 6.16)], "Simplemente tiene más o menos potencia"),
    "dif_tallas": ([("9988", 22.58, 24.00)], "Existe de diferentes tallas"),
    "talla_cad":  ([("9988", 25.66, 26.04), ("9988", 26.76, 28.08)], "Solo deja elegir la talla de cadera"),
    "talla_pie":  ([("9988", 28.08, 29.14), ("9988", 29.80, 31.20)], "La de longitud de pierna es la misma para todas las tallas"),
    "apagar":     ([("9994", 9.64, 9.88), ("9994", 10.42, 12.58)], "Y otra vez pulsada larga para apagarlo del todo"),
}
FR = {k: v[0] for k, v in {**PH, **NUEVAS}.items()}
GUION = {   # escena: frases · aire antes · imagen sin voz al final
    4: [(["resist_g"], 0, 0), (["menos"], .2, 0), (["mas"], .15, 0), (["solo_pot"], .2, 0), (["usar"], .25, 0), (["espalda", "encender", "play", "pausa"], .3, 0),
        (["anclajes", "ruedas"], .25, 0), (["rapido"], .2, 0), (["ligero_c", "volumen"], .2, 0), (["z1"], .25, 0), (["sanas"], .25, 0), (["final"], .12, 0)],
    5: [(["espalda"], 0, 0), (["encender"], .12, .8), (["ligero_c", "volumen"], .15, 0), (["rapido", "velcro"], .15, 0), (["play"], .25, .35), (["usar"], .12, 0), (["mas", "menos"], .2, 0),
        (["resist"], .15, 0), (["pausa"], .2, .5), (["anclajes", "ruedas"], .12, 0), (["z1"], .6, 0), (["sanas_c"], .2, 0), (["apagar"], .35, 0)],
    6: [(["sanas_c"], 0, 0), (["usar"], .45, 0), (["ligero_c", "volumen"], .45, 0), (["rapido", "anclajes", "ruedas"], .45, 0), (["dif_tallas", "talla_cad", "talla_pie"], .45, 0),
        (["modos", "mas", "menos"], .45, 0), (["espalda", "encender", "play", "pausa"], .45, 0), (["z1"], .45, 0), (["final"], .12, 0)],
}
def tiempos(n):
    t, out = LEAD, {}
    for k, (ph, aire, extra) in enumerate(GUION[n]):
        t += aire if k else 0
        for j, p in enumerate(ph):
            out[p] = 0.0 if k == j == 0 else t - JCUT
            for _, a, b in FR.get(p, []): t += b - a + INNER
            t += .12 - INNER if j < len(ph) - 1 else -INNER
        t += extra
    assert t < END_AT, (n, t)
    out["voz"] = t
    return out
mmss = lambda s: f"{int(s + .5) // 60}:{int(s + .5) % 60:02d}"
rango = lambda a, b: f"{mmss(a)} – {mmss(b)}"

# ---------------------------------------------------------------- fotogramas: (toma, segundo, (ampliación, x, y))
N = (1.0, .5, .5); Z = (1.12, 1.0, .7)
FOT = {
    "piernas": ("0002", .80, (1.32, .42, 1.0)), "zancada": ("0002", 3.40, N), "lado": ("0002", 1.15, N),
    "corre1": ("0002", 22.00, (1.75, .62, .60)), "corre2": ("0002", 22.30, (1.75, .86, .60)), "corre3": ("0002", 21.70, (1.75, .72, .58)),
    "anda1": ("0003", 2.80, (1.25, .50, .72)), "anda2": ("0003", 2.30, (1.25, .72, .72)), "anda3": ("0003", 1.90, (1.25, .86, .72)),
    "viene1": ("0004", .40, (1.3, .10, .40)), "viene2": ("0004", .80, (1.3, .52, .50)), "viene3": ("0004", 1.15, (1.15, .60, .55)), "viene4": ("0004", 1.40, N),
    "lat": ("9993", .20, N), "dedo1": ("9993", 4.30, N), "dedo2": ("9993", 3.90, N),
    "btn1": ("9994", 2.90, N), "btn2": ("9994", 5.60, N), "btn3": ("9994", 8.00, N), "btn4": ("9994", 11.60, N),
    "mas1": ("9996", 6.60, N), "mas2": ("9996", 7.60, (1.25, .6, .75)), "rueda1": ("9990", 3.60, N), "rueda2": ("9990", 5.20, N),
    "velcro1": ("9991", .60, N), "velcro2": ("9991", 2.60, N), "velcro3": ("9991", 3.60, N), "ancla1": ("9989", 14.60, N), "ancla2": ("9989", 6.60, N), "ancla3": ("9989", 18.60, N),
    "caja1": ("0034", 3.20, Z),
    "h_res1": ("9998", 15.80, N), "h_res2": ("9998", 16.60, N), "h_men1": ("9998", 11.30, N), "h_men2": ("9998", 10.90, N), "h_mod1": ("9998", 2.70, N), "h_mod2": ("9998", 5.30, N), "h_mod3": ("9998", 4.80, N),
    "h_btn1": ("9995", 3.60, N), "h_btn2": ("9995", 4.20, N), "h_lig1": ("9988", 7.20, N), "h_lig2": ("9988", 7.60, N), "h_lig3": ("9988", 6.70, N),
    "h_pon1": ("9988", 16.40, N), "h_pon2": ("9988", 17.30, N), "h_pon3": ("9988", 15.60, N), "h_talla": ("9988", 28.40, N),
    "h_z1": ("0007", 3.60, N), "h_z2": ("0007", 4.50, N), "h_z3": ("0007", 4.10, N), "h_z4": ("0007", 5.60, N), "h_z5": ("0007", 5.00, N),
    "h_san1": ("0001", 2.10, N), "h_san2": ("0001", 4.60, N), "h_san3": ("0001", 5.40, N), "h_san4": ("0001", 6.20, N),
}
USADOS = set()
def I(k, bn=False, big=False):
    USADOS.add((k, bn, big)); return f"file://{TMP}/{k}{'_bn' if bn else ''}{'_g' if big else ''}.jpg".replace(" ", "%20")
def saca(x):
    k, bn, big = x; o = f"{TMP}/{k}{'_bn' if bn else ''}{'_g' if big else ''}.jpg"
    if k == "cierre": src, t, z = f"{PROJ}/FINAL_V1_todo_cabe_aqui.mp4", 58.6, N
    else: src, t, z = SRC[FOT[k][0]], FOT[k][1], FOT[k][2]
    w, h = (810, 1440) if big else (480, 854)
    vf = f"scale={2*round(540*z[0])}:{2*round(960*z[0])}:flags=lanczos,crop=1080:1920:(iw-1080)*{z[1]}:(ih-1920)*{z[2]},scale={w}:{h}:flags=lanczos" + (",hue=s=0,eq=contrast=1.07:brightness=-0.03" if bn else "")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "1", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-vf", vf, "-q:v", "4", o], check=True)

# ---------------------------------------------------------------- rótulos (medidas relativas al ancho del fotograma)
def tt(*lineas, sub=None, y=12.2, size=14):
    b = "".join(f'<b class="{c}" style="font-size:calc({size}cqw*var(--k))">{t}</b>' for t, c in lineas)
    return f'<div class="tt" style="top:{y}%">{b}{f"<small>{sub}</small>" if sub else ""}</div>'
cap = lambda t, y=70: f'<div class="cap" style="top:{y}%">{t}</div>'
def mando(pos, texto, lleno=False):
    return (f'<div class="card" style="top:10.6%"><span class="cl">Potencia</span><div class="rail">{f"<s style=width:{pos}%></s>" if lleno else ""}<i style="left:{pos}%"></i></div>'
            f'<div class="ends"><span>−</span><span>+</span></div><strong>{texto}</strong></div>')
IC = {"on": '<path d="M12 3v9"/><path d="M6.3 7a8 8 0 1 0 11.4 0"/>', "play": '<path d="M7 4.5v15l12-7.5z" fill="currentColor"/>', "pausa": '<path d="M8 5v14M16 5v14" stroke-width="4"/>', "ok": '<path d="M4.5 12.5l5 5 10-11"/>'}
ic = lambda k: f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">{IC[k]}</svg>'
estado = lambda k, t, lima=False: f'<div class="st {"lima" if lima else "tinta"}">{ic(k)}{t}</div>'
def aro(x, y, p, r=15, golpes=0):
    c = 2 * 3.1416 * r; d = "".join(f'<circle cx="{x - 3.2*(golpes-1) + 6.4*j}" cy="{y+r+6.5}" r="1.9" fill="#F6F6F1"/>' for j in range(golpes))
    base = f'<circle cx="{x}" cy="{y}" r="{r}" fill="none"'
    return (f'<svg class="full" viewBox="0 0 108 192">{base} stroke="#121311" stroke-opacity=".55" stroke-width="4.6"/>{base} stroke="#F6F6F1" stroke-opacity=".55" stroke-width="2.4"/>'
            f'{base} stroke="#BEBD39" stroke-width="2.8" stroke-linecap="round" stroke-dasharray="{c*p:.1f} {c:.1f}" transform="rotate(-90 {x} {y})"/>{d}</svg>')
def gestos(on):
    L = [("larga", "Pulsación larga", "enciende"), ("doble", "Doble clic", "play"), ("corto", "Clic corto", "pausa")]
    return '<div class="card ge" style="top:12%"><span class="cl">Un solo botón</span>' + "".join(f'<p class="{"on" if k == on else ""}"><u class="{k}"></u><span>{a}</span><em>{b}</em></p>' for k, a, b in L) + "</div>"
masmenos = lambda on: (f'<div class="card mm" style="top:10.6%"><span class="cl">Potencia</span><div><p class="{"on" if on == "+" else ""}">+<small>Lado derecho</small></p>'
                       f'<p class="{"on" if on == "-" else ""}">−<small>Lado izquierdo</small></p></div></div>')
def duda(n, preg, resp=None, sub=None):
    pg = "".join(f'<i class="{"si" if j <= n else ""}"></i>' for j in range(1, 9))
    return f'<div class="q"><div class="pg">{pg}</div><b class="blanco">{preg}</b>{f"<b class=lima>{resp}</b>" if resp else ""}{f"<small>{sub}</small>" if sub else ""}</div>'
tag = lambda t, x, y: f'<span class="tag" style="left:{x}%;top:{y}%">{t}</span>'
def senal(puntos):
    s = "".join(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#F6F6F1" stroke-width=".9"/><circle cx="{x2}" cy="{y2}" r="2" fill="#F6F6F1" stroke="#121311" stroke-width=".8"/>' for x1, y1, x2, y2, _, _ in puntos)
    return f'<svg class="full" viewBox="0 0 108 192">{s}</svg>' + "".join(f'<span class="lab {"lima" if on else "tinta"}" style="left:{x1/1.08:.1f}%;top:{y1/1.92:.1f}%">{l}</span>' for x1, y1, _, _, l, on in puntos)

class Plano(str): pass
def pl(img, ov="", tipo="", bn=False, big=False):
    if img == "split": pic, que = f'<div class="half" style="left:0"><img src="{I("piernas")}" style="object-position:62% 50%"></div><div class="half" style="left:50%"><img src="{I("corre2")}" style="object-position:66% 50%"></div>', ["piernas", "corre2"]
    elif img == "mitad": pic, que = f'<img src="{I("btn1", True, big)}"><img src="{I("btn1", False, big)}" style="clip-path:polygon(56% 0,100% 0,100% 100%,40% 100%)">', ["btn1"]
    elif img == "tele": pic, que = '<div class="tele"><i></i></div>', []
    else: pic, que = f'<img src="{I(img, bn, big)}">', [img]
    p = Plano(f'<figure><div class="fr{" borde" if img in ("cierre", "tele") else ""}">{pic}{ov}</div>{f"<figcaption>{tipo}</figcaption>" if tipo else ""}</figure>')
    p.que, p.tipo = que, tipo or "Arranque"
    return p

# ---------------------------------------------------------------- las tres ideas
H, D, M, X = "Hablando", "Detalle", "En marcha", "Imagen parada"
SUB = "Exoesqueleto DNSYS X1 en 60 s"; CIERRE = pl("cierre", "", "Cierre")
V = dict(
    menos="Y en el lado izquierdo un menos en el que se va restando potencia.", mas="Con el lado derecho hay un más en el que se va subiendo de potencia.",
    usar="Se puede usar andando, corriendo o incluso en bicicleta.", espalda="Se enciende y se apaga con un botón que está en la espalda.",
    tres="Es una pulsada larga para encender. Doble clic para poner en play. Un clic corto para ponerle en pausa.",
    partes="Tiene un anclaje en la cadera y estos anclajes para las rodillas, que permiten hacer un ajuste rápido con estas ruedas laterales.",
    rapido="Es un equipo que se coloca también muy rápido en la cadera.", ligero="Como veis es un exoesqueleto ligero. Su superficie y su volumen es mucho más pequeñito.",
    z1="Y el X1 también es compatible con el Z1, el modelo de DNSYS que tiene para las rodillas.")
IDEAS = [
 dict(n=4, name="Te lo pone más difícil", corte=("resist_g", 16.05),
  idea="Empieza por lo que no te esperas de un exoesqueleto: también puede hacer que <b>cueste más</b> mover las piernas. Desde ahí va hacia atrás, del uso al maletín.",
  hook=[(lambda b: pl("piernas", tt(("Te lo pone", "tinta"), ("más difícil", "lima"), sub=SUB, size=14.5), big=b), "Entra en el modo resistencia para hacer entrenamientos…", "Piernas muy cerca y a cámara lenta. Música grave."),
        (lambda b: pl("h_res1", mando(7, "Modo resistencia"), big=b), "…y que cueste más mover las piernas.", "Vuelve al plano hablando, justo cuando imita el gesto.")],
  orden=["Resistencia", "Menos y más", "Andar y correr", "Botón", "Ajuste", "Ponérselo", "Maletín", "Z1", "Para quién"],
  por="Dice lo contrario de lo que esperas. Quien se pregunta «¿y para qué querría eso?» se queda a ver el mando ir de un extremo al otro.",
  graba="Este exoesqueleto también te lo puede poner más difícil.",
  cover=("Entra en el modo resistencia…", "Hacia atrás: del uso al maletín.", "«¿Tú qué eliges?»"),
  rows=[("menos", pl("h_men1", mando(26, "Lado izquierdo: menos"), H), pl("lat", cap("se va restando"), D), V["menos"], "Lado izquierdo: menos", "El mando enseña cómo se llega ahí: restando."),
        ("mas", pl("mas1", mando(86, "Lado derecho: más", True), D), pl("h_mod2", cap("subiendo de potencia"), H), V["mas"], "Lado derecho: más", "El mando sube y la música coge ritmo."),
        ("solo_pot", pl("h_mod3", tt(("Tú eliges", "tinta"), ("cuánta", "lima"), size=11.5, y=11.6), H), pl("mas2", "", D), "Simplemente tiene más o menos potencia.", "Tú eliges cuánta", ""),
        ("usar", pl("anda1", cap("andando", 78), M), pl("corre2", cap("corriendo", 80), M), V["usar"], "", "A velocidad real, para que contraste con la cámara lenta."),
        ("espalda", pl("h_btn1", cap("con un botón", 72), H), pl("dedo1", cap("que está en la espalda", 74), D), V["espalda"], "", ""),
        ("encender", pl("btn1", gestos("larga"), D), pl("btn3", gestos("corto"), D), V["tres"], "Un solo botón", "Cada gesto se ilumina cuando lo dice."),
        ("anclajes", pl("ancla1", cap("para las rodillas", 76), D), pl("rueda1", cap("con estas ruedas", 76), D), V["partes"], "", "Entre un detalle y otro, un corte al plano hablando."),
        ("rapido", pl("h_pon1", cap("se coloca", 76), H), pl("velcro2", cap("también muy rápido", 76), D), V["rapido"], "", ""),
        ("ligero_c", pl("h_lig1", cap("es ligero", 76), H), pl("caja1", tt(("Cabe en", "tinta"), ("su maletín", "lima"), size=12.5), D), V["ligero"], "Cabe en su maletín", ""),
        ("z1", pl("h_z1", tt(("Compatible", "tinta"), ("con el Z1", "lima"), size=12), H), pl("h_z2", cap("para las rodillas", 80), H), V["z1"], "Compatible con el Z1", ""),
        ("sanas", pl("h_san3", cap("deportistas", 73), H), pl("viene3", cap("seguir su ritmo", 82), M), "Este equipo está pensado para personas que están sanas, es decir, aquellos que son deportistas o lo han sido y que quieren seguir aguantando su ritmo.", "", ""),
        ("final", pl("split", '<div class="pm" style="left:0">−</div><div class="pm lima" style="left:50%">+</div><div class="tt cen" style="top:66%"><b class="tinta" style="font-size:calc(11.5cqw*var(--k))">¿Tú qué eliges?</b></div>', M), CIERRE,
         None, "¿Tú qué eliges?", "La pantalla se parte en dos: lento a un lado, corriendo al otro. Logo en 0:57.")]),
 dict(n=5, name="El botón manda", corte=("encender", None),
  idea="El vídeo <b>obedece al botón</b> del X1. Al encender entran el color y la música. En pausa, todo se para. Y cuando lo apaga, se acaba el vídeo.",
  hook=[(lambda b: pl("dedo1", tt(("Mira lo que hace", "tinta"), ("este botón", "lima"), sub=SUB, size=11.8), bn=True, big=b), V["espalda"], "Blanco y negro, sin música. La mano va al botón."),
        (lambda b: pl("mitad", aro(63, 126, .86) + estado("on", "Encendido"), big=b), "Es una pulsada larga para encender.", "El aro se llena y entran de golpe el color y la música.")],
  orden=["Encender", "Ligero y maletín", "Ponérselo", "Play: uso y potencia", "Pausa: piezas y ajuste", "Play: Z1 y para quién", "Apagar"],
  por="Cada pulsación cambia lo que ves, así que cada corte tiene un motivo. Y el final se cierra solo: lo apaga y se va a negro.",
  graba="Mira lo que hace este botón.",
  cover=("Se enciende y se apaga con un botón…", "Encender, play, pausa, play y apagar.", "Lo apaga y se va a negro."),
  rows=[("ligero_c", pl("h_lig2", estado("on", "Encendido") + cap("es ligero", 76), H), pl("caja1", tt(("Cabe en", "tinta"), ("su maletín", "lima"), size=12.5), D), V["ligero"], "Cabe en su maletín", ""),
        ("rapido", pl("h_pon2", cap("también muy rápido", 76), H), pl("velcro1", cap("va con velcro", 76), D), V["rapido"] + " Va con velcro y existe de diferentes tallas.", "", ""),
        ("play", pl("btn2", aro(63, 126, 1, golpes=2) + estado("play", "Doble clic"), D), pl("viene1", estado("play", "Play", True), M), "Doble clic para poner en play.", "Play", "Suenan dos golpes y echa a andar justo en el segundo."),
        ("usar", pl("anda3", cap("andando", 80), M), pl("corre1", cap("corriendo", 82), M), V["usar"], "", "La parte más rápida del vídeo."),
        ("mas", pl("mas1", masmenos("+"), D), pl("h_mod2", cap("subiendo de potencia", 72), H), V["mas"], "+ Lado derecho", ""),
        ("menos", pl("h_men2", masmenos("-"), H), pl("lat", cap("se va restando", 72), D), V["menos"], "− Lado izquierdo", ""),
        ("resist", pl("h_res2", tt(("Modo", "tinta"), ("resistencia", "lima"), size=11.5, y=11.6), H), pl("zancada", cap("y que cueste más", 82), M), "O incluso entra en el modo resistencia para hacer entrenamientos y que cueste más mover las piernas.", "Modo resistencia", "Las zancadas, a cámara lenta."),
        ("pausa", pl("btn3", aro(68, 127, 1, golpes=1) + estado("pausa", "Clic corto"), D), pl("viene4", estado("pausa", "Pausa", True), X, bn=True), "Un clic corto para ponerle en pausa.", "Pausa", "Imagen y música se paran en seco, a mitad de un paso."),
        ("anclajes", pl("viene4", senal([(9, 83, 66, 83, "Cadera", True), (9, 104, 64, 105, "Rodillas", False)]), X, bn=True), pl("rueda2", cap("con estas ruedas", 76), D), V["partes"], "Cadera · Rodillas", "Con todo parado, las líneas señalan cada pieza."),
        ("z1", pl("h_z3", tt(("Compatible", "tinta"), ("con el Z1", "lima"), size=12), H), pl("h_z4", cap("para las rodillas", 80), H), V["z1"], "Compatible con el Z1", "Suena otro doble clic y todo vuelve a moverse."),
        ("sanas_c", pl("h_san4", cap("que están sanas", 73), H), pl("lado", cap("deportistas", 82), M), "Este equipo está pensado para personas que están sanas, es decir, aquellos que son deportistas.", "", ""),
        ("apagar", pl("btn4", aro(68, 127, .8) + estado("on", "Apagando"), D), pl("tele", "", "Negro"), "Y otra vez pulsada larga para apagarlo del todo.", "Apagando", "Se va el color y la imagen se cierra como una tele antigua. De ese negro sale el logo en 0:57.")]),
 dict(n=6, name="¿Es cosa de hospital?", corte=("sanas_c", 4.42),
  idea="<b>Ocho dudas, una detrás de otra.</b> La pregunta sale escrita y la contesta el presentador con lo que ya grabó. Una barra marca cuántas quedan.",
  hook=[(lambda b: pl("h_san1", duda(1, "¿Es cosa de hospital?", sub=SUB) + tag("¿Cuesta ponérselo?", 5, 29.5) + tag("¿Correr?", 66, 30.5) + tag("¿Abulta?", 7, 37.5) + tag("¿Tallas?", 68, 39) + tag("¿Es difícil?", 4, 46) + tag("¿Rodilla?", 69, 48), big=b),
         "Este equipo está pensado para personas que están sanas…", "Brazos abiertos y las dudas alrededor, nunca sobre la cara."),
        (lambda b: pl("h_san2", duda(1, "¿Es cosa de hospital?", "No, para deportistas"), big=b), "…es decir, aquellos que son deportistas.", "La primera queda contestada. Faltan siete.")],
  orden=["Para quién", "Correr", "Maletín", "Ponérselo", "Tallas", "Potencia", "Botón", "Z1"],
  por="Responde a un prejuicio en la primera frase y deja una cuenta pendiente: quien tiene otra duda espera a que salga la suya.",
  graba="¿Esto es cosa de hospital? No.",
  cover=("Este equipo está pensado para personas que están sanas…", "Ocho dudas, de una en una.", "«¿Te queda otra duda?»"),
  rows=[("usar", pl("anda2", duda(2, "¿Solo para andar?"), M), pl("corre3", duda(2, "¿Solo para andar?", "También corriendo"), M), V["usar"], ("¿Solo para andar?", "También corriendo"), ""),
        ("ligero_c", pl("h_lig3", duda(3, "¿Abulta mucho?"), H), pl("caja1", duda(3, "¿Abulta mucho?", "Cabe en su maletín"), D), V["ligero"], ("¿Abulta mucho?", "Cabe en su maletín"), ""),
        ("rapido", pl("h_pon3", duda(4, "¿Cuesta ponérselo?"), H), pl("velcro3", cap("también muy rápido", 76), D), V["rapido"], ("¿Cuesta ponérselo?", ""), ""),
        ("anclajes", pl("ancla2", cap("para las rodillas", 76), D), pl("rueda1", duda(4, "¿Cuesta ponérselo?", "Velcro y ruedas"), D), V["partes"], ("¿Cuesta ponérselo?", "Velcro y ruedas"), "Entre los dos detalles, un corte al plano hablando."),
        ("dif_tallas", pl("h_talla", duda(5, "¿Qué talla elijo?"), H), pl("ancla3", duda(5, "¿Qué talla elijo?", "La de tu cadera"), D), "Existe de diferentes tallas. Solo deja elegir la talla de cadera. La de longitud de pierna es la misma para todas las tallas.", ("¿Qué talla elijo?", "La de tu cadera"), "La frase de la talla no salía en los otros reels."),
        ("modos", pl("h_mod1", duda(6, "¿Es difícil de usar?"), H), pl("h_mod3", duda(6, "¿Es difícil de usar?", "Solo más y menos"), H), "Este equipo no tiene modos de funcionamiento, simplemente tiene más o menos potencia.", ("¿Es difícil de usar?", "Solo más y menos"), ""),
        ("mas", pl("mas1", masmenos("+"), D), pl("h_men1", masmenos("-"), H), V["mas"] + " " + V["menos"], ["+ Lado derecho", "− Lado izquierdo"], ""),
        ("espalda", pl("h_btn2", duda(7, "¿Cómo se enciende?"), H), pl("dedo2", duda(7, "¿Cómo se enciende?", "Botón en la espalda"), D), V["espalda"], ("¿Cómo se enciende?", "Botón en la espalda"), ""),
        ("encender", pl("btn1", gestos("larga"), D), pl("btn2", gestos("doble"), D), V["tres"], "Un solo botón", ""),
        ("z1", pl("h_z1", duda(8, "¿Y para la rodilla?"), H), pl("h_z5", duda(8, "¿Y para la rodilla?", "Compatible con el Z1"), H), V["z1"], ("¿Y para la rodilla?", "Compatible con el Z1"), "Se llena la barra: ocho de ocho."),
        ("final", pl("viene2", tt(("¿Te queda", "tinta"), ("otra duda?", "lima"), size=12.5, y=66), M), CIERRE, None, "¿Te queda otra duda?", "Una pregunta de verdad, para contestar en los comentarios. Logo en 0:57.")]),
]
NOTAS = ["Ninguna empieza diciendo «DNSYS X1 en 60 segundos»: ahora es un rótulo pequeño.", "Se alternan el plano hablando y los detalles, y siempre salen el maletín y el Z1.",
         "He quitado «de los más pequeños que hay en el mercado»: habría que poder demostrarlo.", "Subtítulos blancos, sin precio y sin promesas de salud, como en los tres reels que ya tienes.",
         "Todo sale de tus clips. Las frases por grabar son opcionales."]

# ---------------------------------------------------------------- páginas
fuente = lambda f, w, a: f"@font-face{{font-family:{f};font-weight:{w};src:url('file://{EST}/tipografias/{a}.woff2')}}".replace("Reels con", "Reels%20con").replace("Mi estilo", "Mi%20estilo")
CSS = fuente("Bebas", 400, "bebas-neue-400") + "".join(fuente("Fig", w, f"figtree-{w}") for w in (400, 500, 700, 800)) + fuente("JB", 600, "jetbrains-mono-600") + """
@page{size:1000px 1778px;margin:0} *{box-sizing:border-box;margin:0;padding:0} html,body{background:#121311}
body{font-family:Fig;color:#F6F6F1;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.p{width:1000px;height:1778px;padding:44px 40px 36px;position:relative;overflow:hidden;break-after:page;background:#121311;display:flex;flex-direction:column} .p:last-child{break-after:auto}
h1,h2,.b{font-family:Bebas;font-weight:400;text-transform:uppercase;letter-spacing:.01em;line-height:.94}
.lbl{font-weight:700;font-size:21px;letter-spacing:.06em;text-transform:uppercase;color:#A9A99E;display:block}
figure{flex:none} figcaption{font-weight:700;font-size:20px;letter-spacing:.05em;text-transform:uppercase;color:#A9A99E;margin-top:9px;text-align:center}
.fr{--k:1.18;position:relative;overflow:hidden;border-radius:16px;container-type:inline-size;background:#1B1C19;width:240px;height:426.7px}
.gr .fr{--k:1;width:450px;height:800px;border-radius:22px} .cv .fr{--k:1.06;width:293px;height:521px;border-radius:18px} .fr.borde{box-shadow:inset 0 0 0 2px #3A3B35} .fr.borde img{padding:2px;border-radius:16px}
.fr img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover} .fr .full{position:absolute;inset:0;width:100%;height:100%}
.half{position:absolute;top:0;width:50%;height:100%;overflow:hidden} .half+.half{border-left:.8cqw solid #121311}
.tele{position:absolute;inset:2px;background:#000;border-radius:14px} .tele i{position:absolute;left:8%;right:8%;top:50%;height:1.5cqw;margin-top:-.75cqw;border-radius:2cqw;background:#F6F6F1}
.tt{position:absolute;left:7cqw;display:flex;flex-direction:column;align-items:flex-start;gap:.9cqw} .tt.cen{left:0;right:0;align-items:center}
.tt b,.q b{font-family:Bebas;font-weight:400;text-transform:uppercase;line-height:.94;letter-spacing:.01em;padding:.13em .2em .05em;border-radius:1.8cqw;white-space:nowrap}
.tt small,.q small{font-family:Bebas;text-transform:uppercase;font-size:calc(5.6cqw*var(--k));line-height:1;padding:.24em .4em .14em;border-radius:1.4cqw;background:#121311;color:#F6F6F1;white-space:nowrap}
.lima{background:#BEBD39!important;color:#121311!important} .tinta{background:#121311;color:#F6F6F1} .blanco{background:#F6F6F1;color:#121311}
.cap{position:absolute;left:4cqw;right:4cqw;text-align:center;font-weight:700;font-size:calc(6.9cqw*var(--k));line-height:1.06;text-shadow:0 .4cqw 1.7cqw rgba(18,19,17,.85),0 0 .8cqw rgba(18,19,17,.75)}
.card{position:absolute;left:7cqw;right:9cqw;background:rgba(18,19,17,.92);border:.25cqw solid #3A3B35;border-radius:3cqw;padding:calc(3cqw*var(--k)) calc(3.4cqw*var(--k))}
.card .cl{display:block;font-weight:700;font-size:calc(3.3cqw*var(--k));letter-spacing:.06em;text-transform:uppercase;color:#A9A99E}
.card strong{display:block;font-family:Bebas;font-weight:400;text-transform:uppercase;font-size:calc(8.2cqw*var(--k));line-height:.95;margin-top:1cqw}
.rail{position:relative;height:1.8cqw;border-radius:2cqw;background:#3A3B35;margin:calc(3.4cqw*var(--k)) 2cqw calc(2cqw*var(--k))} .rail s{position:absolute;left:0;top:0;bottom:0;border-radius:2cqw;background:#BEBD39}
.rail i{position:absolute;top:50%;width:7cqw;height:7cqw;margin:-3.5cqw 0 0 -3.5cqw;border-radius:50%;background:#BEBD39;border:1cqw solid #121311}
.ends{display:flex;justify-content:space-between;font-weight:800;font-size:calc(6.4cqw*var(--k));line-height:.86;color:#F6F6F1}
.ge p{display:flex;align-items:center;gap:2cqw;font-weight:700;font-size:calc(4.3cqw*var(--k));padding:1.5cqw 1.8cqw;border-radius:1.6cqw;margin-top:1cqw} .ge p em{margin-left:auto;font-style:normal;font-weight:500;font-size:.9em} .ge p.on{background:#BEBD39;color:#121311}
.ge u{flex:none;width:6cqw;height:2cqw;border-radius:2cqw;background:currentColor;text-decoration:none} .ge u.corto{width:2.2cqw;height:2.2cqw;margin-right:3.8cqw}
.ge u.doble{background:radial-gradient(circle at 1.1cqw 50%,currentColor 1.05cqw,transparent 1.1cqw),radial-gradient(circle at 4.3cqw 50%,currentColor 1.05cqw,transparent 1.1cqw);border-radius:0;height:2.4cqw}
.mm>div{display:flex;gap:2cqw;margin-top:1.6cqw} .mm p{flex:1;text-align:center;font-weight:800;font-size:calc(9.6cqw*var(--k));line-height:.86;padding:1.6cqw 1cqw 2cqw;border-radius:2cqw;background:#262723} .mm p.on{background:#BEBD39;color:#121311} .mm small{display:block;font-weight:700;font-size:calc(3.7cqw*var(--k));line-height:1.15;margin-top:.8cqw}
.st{position:absolute;left:7cqw;top:12.2%;display:flex;align-items:center;gap:2cqw;font-family:Bebas;text-transform:uppercase;font-size:calc(10cqw*var(--k));line-height:1;padding:.2em .34em .12em .26em;border-radius:2cqw} .st svg{width:.86em;height:.86em;margin-top:-.08em}
.q{position:absolute;left:7cqw;right:7cqw;top:11.6%;display:flex;flex-direction:column;align-items:flex-start;gap:1cqw} .q b{font-size:calc(8.7cqw*var(--k))} .q b.lima{font-size:calc(9.4cqw*var(--k))}
.pg{display:flex;gap:1.2cqw;width:100%;margin-bottom:1.4cqw} .pg i{flex:1;height:1.4cqw;border-radius:1cqw;background:rgba(246,246,241,.38);box-shadow:0 0 0 .35cqw rgba(18,19,17,.28)} .pg i.si{background:#F6F6F1}
.tag{position:absolute;font-weight:700;font-size:calc(4.5cqw*var(--k));line-height:1;padding:.55em .75em;border-radius:9cqw;background:rgba(18,19,17,.9);white-space:nowrap}
.lab{position:absolute;transform:translateY(-50%);font-family:Bebas;text-transform:uppercase;font-size:calc(7.6cqw*var(--k));line-height:1;padding:.2em .32em .1em;border-radius:1.4cqw}
.pm{position:absolute;top:13%;margin-left:4cqw;font-weight:800;font-size:calc(17cqw*var(--k));line-height:.8;width:1.15em;height:1.15em;display:grid;place-items:center;border-radius:2cqw;background:#121311;padding-bottom:.12em}
.cv{padding-top:52px} .top{display:flex;justify-content:space-between;align-items:center} .top img{height:44px} .top span{font-weight:700;font-size:23px;letter-spacing:.05em;text-transform:uppercase;color:#A9A99E}
.cv h1{font-size:138px;margin:40px 0 16px} .cv .sub{font-size:34px;line-height:1.35;max-width:880px} .tri{display:flex;gap:20px;margin-top:34px} .tri>div{width:293px}
.tri .num{font-family:JB;font-weight:600;font-size:23px;color:#A9A99E;display:block;margin-top:18px} .tri h2{font-size:47px;margin:6px 0 0;min-height:90px} .tri dl{border-top:2px solid #3A3B35;padding-top:16px;margin-top:14px;display:grid;grid-template-rows:auto 136px auto 98px auto auto}
.tri dt{font-weight:700;font-size:20px;letter-spacing:.06em;text-transform:uppercase;color:#A9A99E} .tri dd{font-size:28px;line-height:1.28;margin:4px 0 0;font-weight:500}
.pie{margin-top:auto;font-size:26px;line-height:1.4;color:#A9A99E;border-top:2px solid #3A3B35;padding-top:18px}
.hd{display:flex;justify-content:space-between;align-items:center;margin-bottom:20px} .chip{font-weight:800;font-size:23px;letter-spacing:.04em;text-transform:uppercase;background:#262723;border-radius:99px;padding:11px 22px} .pg2{font-family:JB;font-weight:600;font-size:22px;color:#A9A99E}
.gr h1{font-size:100px} .gr .idea{font-size:31px;line-height:1.34;margin:10px 0 22px} .idea b{font-weight:700} .two{display:flex;gap:20px} .two>div{width:450px} .tm{font-family:JB;font-weight:600;font-size:29px;display:block;margin-top:14px}
.voz{font-size:29px;line-height:1.3;font-weight:500;margin-top:6px} .nt{font-size:25px;line-height:1.34;color:#A9A99E;margin-top:6px}
.ord{display:flex;flex-wrap:wrap;gap:9px 8px;margin-top:9px} .ord span{font-weight:700;font-size:23px;background:#262723;border-radius:99px;padding:8px 16px} .ord span:first-child{background:#BEBD39;color:#121311} .blk{margin-top:19px} .blk p{font-size:28px;line-height:1.33;margin-top:5px}
.es{padding-top:36px} .es .hd{margin-bottom:16px} .es .hd .b{font-size:44px;line-height:1;padding-top:6px} .es .hd .b span{color:#A9A99E}
.rows{flex:1;display:flex;flex-direction:column;justify-content:space-between} .row{display:flex;gap:26px;padding-top:22px;border-top:2px solid #3A3B35;min-height:500px} .par{display:flex;gap:12px;flex:none}
.tx{flex:1;min-width:0} .tx .tm{margin-top:0;font-size:33px} .tx .lbl{margin-top:15px} .tx .voz{font-size:32px;line-height:1.27;margin-top:4px} .tx .lee{font-family:Bebas;text-transform:uppercase;font-size:46px;line-height:.96;margin-top:7px;letter-spacing:.01em} .tx .lee em{display:block;font-style:normal;color:#BEBD39} .tx .nt{margin-top:13px;font-size:27px;line-height:1.3} .mudo{color:#A9A99E}
.nota{border-top:2px solid #3A3B35;padding-top:24px;min-height:500px} .nota h2{font-size:60px;margin-bottom:10px} .nota li{list-style:none;font-size:30px;line-height:1.32;padding:13px 0 13px 44px;position:relative;border-bottom:1px solid #262723} .nota li:last-child{border:0} .nota li svg{position:absolute;left:0;top:18px;width:28px;height:28px;color:#BEBD39}
"""
def lee_html(l):
    if not l: return ""
    if isinstance(l, list): l = "<br>".join(l)
    return f'<span class="lbl">Se lee</span><p class="lee">{l[0]}{f"<em>{l[1]}</em>" if l[1] else ""}</p>' if isinstance(l, tuple) else f'<span class="lbl">Se lee</span><p class="lee">{l}</p>'
def fila(r, a, b):
    _, p1, p2, voz, lee, nota = r
    v = f'<p class="voz">«{voz}»</p>' if voz else '<p class="voz mudo">Sin voz, solo música.</p>'
    return f'<div class="row"><div class="par">{p1}{p2}</div><div class="tx"><span class="tm">{rango(a, b)}</span><span class="lbl">Se oye</span>{v}{lee_html(lee)}{f"<p class=nt>{nota}</p>" if nota else ""}</div></div>'
def construye():
    pages, md = [], []
    tri = "".join(f'<div>{x["hook"][0][0](True)}<span class="num">IDEA {x["n"]}</span><h2>{x["name"]}</h2><dl><dt>Primera frase</dt><dd>«{x["cover"][0]}»</dd><dt>Orden</dt><dd>{x["cover"][1]}</dd><dt>Final</dt><dd>{x["cover"][2]}</dd></dl></div>' for x in IDEAS)
    logo = f"file://{EST}/logos/exomov-logo-blanco.png".replace(" ", "%20")
    pages.append(f'<section class="p cv"><div class="top"><img src="{logo}"><span>DNSYS X1 · Cadera</span></div><h1>Tres ideas nuevas<br>para el X1</h1><p class="sub">Otro arranque y otro orden en cada una. 60 segundos, con los clips y la voz que ya tienes.</p><div class="tri">{tri}</div>'
                 '<p class="pie">Las ideas 1, 2 y 3 son los reels que ya tienes montados: «Todo cabe aquí», «Para deportistas» y «Así se pone».</p></section>')
    md += ["# DNSYS X1 en 60 segundos · 3 ideas nuevas (4, 5 y 6)", "", "Otro arranque y otro orden en cada una. Usan solo los clips y la voz que ya están grabados. **Están sin montar.** La versión con imágenes es el PDF del mismo nombre.", ""]
    tomas = lambda p: f'{p.tipo}: ' + " + ".join(f"IMG_{FOT[k][0]} ({FOT[k][1]:.1f} s)" if k in FOT else "logo" for k in p.que) if p.que else p.tipo
    for x in IDEAS:
        T = tiempos(x["n"]); fr, seg = x["corte"]
        corte = LEAD + seg - FR[fr][0][1] if seg else T[fr]
        ini = [T[r[0]] for r in x["rows"]]; fin = ini[1:] + [60.0]
        if x["rows"][-1][0] == "final": ini[-1] = fin[-2] = T["final"]
        hk = [(0, corte), (corte, ini[0])]
        two = "".join(f'<div>{f(True)}<span class="tm">{rango(*t)}</span><p class="voz">«{v}»</p><p class="nt">{n}</p></div>' for (f, v, n), t in zip(x["hook"], hk))
        tot = 1 + -(-len(x["rows"]) // 3)
        pages.append(f'<section class="p gr"><div class="hd"><span class="chip">Idea {x["n"]} · El arranque</span><span class="pg2">1/{tot}</span></div><h1>{x["name"]}</h1><p class="idea">{x["idea"]}</p><div class="two">{two}</div>'
                     f'<div class="blk"><span class="lbl">El orden</span><div class="ord">{"".join(f"<span>{o}</span>" for o in x["orden"])}</div></div><div class="blk"><span class="lbl">Por qué engancha</span><p>{x["por"]}</p></div>'
                     f'<div class="blk"><span class="lbl">Opcional: graba esta primera frase</span><p>«{x["graba"]}»</p></div></section>')
        filas = [fila(r, a, b) for r, a, b in zip(x["rows"], ini, fin)]
        if x is IDEAS[-1]: filas.append('<div class="nota"><h2>En las tres</h2><ul>' + "".join(f"<li>{ic('ok')}{t}</li>" for t in NOTAS) + "</ul></div>")
        for k in range(0, len(filas), 3):
            pages.append(f'<section class="p es"><div class="hd"><span class="b"><span>{x["n"]} ·</span> {x["name"]}</span><span class="pg2">{k//3+2}/{tot}</span></div><div class="rows">{"".join(filas[k:k+3])}</div></section>')
        md += [f'## Idea {x["n"]} · {x["name"]}', "", x["idea"].replace("<b>", "**").replace("</b>", "**"), "", f'- **Orden:** {" → ".join(x["orden"])}.', f'- **Por qué engancha:** {x["por"]}', f'- **Opcional, para grabar:** «{x["graba"]}»', "",
               "| Tiempo | Imagen | Se oye | Se lee | Efecto |", "|---|---|---|---|---|"]
        rot = {4: ("Te lo pone más difícil · " + SUB, "Mando de potencia en «Modo resistencia»"), 5: ("Mira lo que hace este botón · " + SUB, "Encendido"), 6: ("¿Es cosa de hospital? · " + SUB, "No, para deportistas")}[x["n"]]
        md += [f'| {rango(*t)} | {tomas(f(True))} | «{v}» | {l} | {n} |' for (f, v, n), t, l in zip(x["hook"], hk, rot)]
        for r, a, b in zip(x["rows"], ini, fin):
            l = " → ".join(s for s in r[4] if s) if isinstance(r[4], tuple) else " · ".join(r[4]) if isinstance(r[4], list) else r[4]
            md.append(f'| {rango(a, b)} | {tomas(r[1])}<br>{tomas(r[2])} | {f"«{r[3]}»" if r[3] else "Sin voz, solo música"} | {l or "Subtítulos"} | {r[5]} |')
        md.append("")
        print(f'Idea {x["n"]}: voz hasta {T["voz"]:.1f} s · corte del arranque {corte:.2f} s')
    md += ["## En las tres", ""] + [f"- {t}" for t in NOTAS] + ["", "## Para el montaje: frases de voz nuevas", "", "Cortadas en silencios. El resto de las frases ya está en `scripts/dn_edl.py`.", "", "| Frase | Toma y corte | Qué dice |", "|---|---|---|"]
    md += [f'| `{k}` | {" + ".join(f"IMG_{s} {a:.2f}–{b:.2f}" for s, a, b in c)} | {t} |' for k, (c, t) in NUEVAS.items()]
    open(f"{PROJ}/{NOMBRE}.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    open(f"{TMP}/sb.html", "w", encoding="utf-8").write(f'<!doctype html><html lang="es"><meta charset="utf-8"><title>DNSYS X1 · Storyboards de las ideas 4, 5 y 6</title><style>{CSS}</style><body>{"".join(pages)}</body></html>')
    return len(pages)

JS = r"""const {chromium}=require('playwright');const [,,html,pdf,png]=process.argv;(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1000,height:1778}});
await p.goto('file://'+encodeURI(html));await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
const o=await p.evaluate(()=>{const R=[];document.querySelectorAll('img').forEach(i=>{if(!i.naturalWidth)R.push('imagen sin cargar: '+i.src.split('/').pop())});for(const f of ['Bebas','Fig','JB'])if(![...document.fonts].some(x=>x.family.replace(/['"]/g,'')===f&&x.status==='loaded'))R.push('fuente sin cargar: '+f);
document.querySelectorAll('.p').forEach((s,i)=>{const sr=s.getBoundingClientRect(),B=e=>e.getBoundingClientRect();const last=Math.max(...[...s.children].map(k=>B(k).bottom))-sr.top;if(last>1778-22)R.push(`pág ${i+1}: contenido hasta ${last.toFixed(0)}`);
s.querySelectorAll('.row').forEach((r,j)=>{const t=B(r.querySelector('.tx').lastElementChild).bottom,n=r.nextElementSibling,lim=n?B(n).top:sr.top+1778-20;if(t>lim-8)R.push(`pág ${i+1} fila ${j+1}: el texto se sale ${(t-lim).toFixed(0)}`)});
s.querySelectorAll('.tri dd').forEach(d=>{const n=d.nextElementSibling;if(n&&B(d).bottom>B(n).top+1)R.push(`pág ${i+1}: la portada pisa «${d.textContent.slice(0,20)}»`)});
s.querySelectorAll('.fr').forEach((f,j)=>{const a=B(f);f.querySelectorAll('.tt b,.tt small,.q b,.q small,.st,.tag,.lab,.card,.cap').forEach(e=>{const r=B(e);if(r.right>a.right-a.width*.02||r.left<a.left+a.width*.02)R.push(`pág ${i+1} fot ${j+1}: «${e.textContent.slice(0,24)}» se sale`)})})});return R});
console.log(o.length?o.join('\n'):'sin desbordes, fuentes e imágenes cargadas');
if(png){const s=await p.$$('.p');for(let i=0;i<s.length;i++)await s[i].screenshot({path:`${png}_${String(i+1).padStart(2,'0')}.png`})}
await p.pdf({path:pdf,width:'1000px',height:'1778px',printBackground:true,preferCSSPageSize:true});await b.close()})();"""
if __name__ == "__main__":
    n = construye()
    falta = [u for u in USADOS if not os.path.exists(f"{TMP}/{u[0]}{'_bn' if u[1] else ''}{'_g' if u[2] else ''}.jpg")]
    with ThreadPoolExecutor(4) as ex: list(ex.map(saca, falta))
    open(f"{TMP}/pdf.js", "w").write(JS)
    subprocess.run(["node", f"{TMP}/pdf.js", f"{TMP}/sb.html", f"{PROJ}/{NOMBRE}.pdf"] + ([f"{TMP}/pag"] if "ver" in sys.argv else []), check=True)
    print(n, "páginas ·", round(os.path.getsize(f"{PROJ}/{NOMBRE}.pdf") / 1e6, 1), "MB")

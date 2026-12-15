import subprocess,glob,os,sys,json
sys.path.insert(0,"../kylin")
import kylin_gfx as G
U="/root/.claude/uploads/d01835c0-842d-5f46-b60e-65aa20332005"
T="/home/user/editor-videos/Reels con Claude/Tomas/2026-11-27 · IFEMA Ortopedia"
def up(n): return sorted(glob.glob(f"{U}/*IMG_{n}.*"))[-1]
def tm(n): return glob.glob(f"{T}/IMG_{n}.*")[0]
V9611="/mnt/user-data/uploads/4c2598a6-821c-457a-80ff-0eed190d2b9e/IMG_9611.MOV"
V9739="/mnt/user-data/uploads/7797cc29-9c11-4914-8c72-e01d0d8584d1/IMG_9739.MOV"
# (video, va, vb, velocidad, audio(archivo,a,b,retraso) | None)
S=[(up(9612),0,11,2.2,(V9611,7.9,10.8,1.8)),
   (up(9613),0,7.7,3.5,(V9611,15.4,17.4,0.1)),
   (up(9614),0,7.7,1.35,(V9611,17.7,23.4,0)),
   (tm(9737),0,2.1,1,None),
   (up(9615),0,6.5,1.7,(V9611,53.8,57.6,0)),
   (up(9616),5,9,1,(V9611,60.8,64.8,0)),
   (V9611,65.5,69.5,1,"nat"),(V9611,70.2,78.5,1,"nat"),
   (V9739,10.9,21.9,1,"nat"),(V9739,21.9,28.0,1,None),(V9739,28.0,33.6,1,"nat"),
   (tm(9743),0,3.875,1,"nat")]
inp=[];idx={}
def I(f):
    if f not in idx: idx[f]=len(idx); inp.extend(["-i",f])
    return idx[f]
fc=[];dur=[]
for i,(f,a,b,sp,au) in enumerate(S):
    d=(b-a)/sp; dur.append(d); k=I(f)
    fc.append(f"[{k}:v]trim={a}:{b},setpts=(PTS-STARTPTS)/{sp},fps=30,scale=1080:1920,setsar=1,format=yuv420p[v{i}]")
    if au=="nat": af,aa,ab,dl=f,a,b,0
    elif au: af,aa,ab,dl=au
    else: af=None
    if af:
        ka=I(af); L=ab-aa
        fc.append(f"[{ka}:a]atrim={aa}:{ab},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=mono,afade=t=in:d=0.04,afade=t=out:st={L-0.04:.3f}:d=0.04,adelay={int(dl*1000)},apad,atrim=0:{d:.3f}[a{i}]")
    else: fc.append(f"anullsrc=r=48000:cl=mono,atrim=0:{d:.3f}[a{i}]")
n=len(S)
fc.append("".join(f"[v{i}][a{i}]" for i in range(n))+f"concat=n={n}:v=1:a=1[vv][aa]")
fc.append("[vv]tpad=stop_mode=clone:stop_duration=2.5[vo]")
fc.append("[aa]highpass=f=80,afftdn=nr=10,apad=pad_dur=2.5,loudnorm=I=-14:TP=-1.5:LRA=9[ao]")
subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*inp,"-filter_complex",";".join(fc),"-map","[vo]","-map","[ao]","-c:v","libx264","-crf","14","-preset","fast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ar","48000","ed/base_h1.mp4"],check=True)
off=[0]
for d in dur: off.append(off[-1]+d)
D=off[-1]; print("D",D,[round(x,2) for x in off])
Tp=G.TOP
C=[(1,0.1,1.9,"VIGX H1 PRO","Cómo funciona","Colocación y uso",Tp,1),(1,2.0,4.9,"Paso 1","Cintura","",Tp,0),
(2,0.1,2.1,"Paso 2","Rodillas","",Tp,0),(3,0.3,5.5,"Ajuste","3-4 dedos","por encima de la rodilla",Tp,0),
(5,0.1,3.7,"Paso 3","Encender","Interruptor general en la parte de atrás",Tp,0),(6,0.1,3.9,"Paso 4","Play","para empezar a funcionar",Tp,1),
(7,0.2,3.8,"Paso 5","Activado","Ya empieza a actuar",Tp,0),(8,0.2,8.1,"Mandos","Potencia y modos","se regulan desde los botones",Tp,0),
(9,0.3,4.3,"Batería","46 Wh","reemplazable",Tp,0),(9,4.7,8.7,"Autonomía","1–2 horas","8.000–12.000 pasos con una batería",Tp,0),
(9,9.1,13.2,"Carga","1,5 horas","tiempo de carga",Tp,0),(9,13.6,17.6,"Materiales","Fibra de carbono","y aleación de aluminio",Tp,0),
(9,18.0,22.4,"Protección","IP56","grado de protección",Tp,0),
(12,0.2,3.7,"Visitante en IFEMA","«Como un títere»","",Tp,0)]
cards=[(off[s-1]+a,off[s-1]+b,st,ti,su,po,li) for s,a,b,st,ti,su,po,li in C]
G.PR="/home/user/editor-videos/Reels con Claude/Reels/2026-12-15 · VIGX H1 Pro presentación"
G.S=os.path.abspath("ed"); G.build("0 Presentación","h1",D,cards)

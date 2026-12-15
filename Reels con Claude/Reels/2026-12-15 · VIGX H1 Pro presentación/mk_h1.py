import subprocess,glob,os,sys
sys.path.insert(0,"../kylin")
import kylin_gfx as G
U="/root/.claude/uploads/d01835c0-842d-5f46-b60e-65aa20332005"
T="/home/user/editor-videos/Reels con Claude/Tomas/2026-11-27 · IFEMA Ortopedia"
def up(n): return sorted(glob.glob(f"{U}/*IMG_{n}.*"))[-1]
def tm(n): return glob.glob(f"{T}/IMG_{n}.*")[0]
S=[(up(9612),0,4.2,1,1),(up(9612),4.2,9.1,3,0),(up(9612),9.1,11.2,1,1),(up(9613),0,7.8,3,0),(up(9614),0,7.7,2.5,0),(tm(9737),0,2.1,1,0),(up(9615),0,6.5,3,0),(up(9616),0,14.3,4,0),("/mnt/user-data/uploads/7797cc29-9c11-4914-8c72-e01d0d8584d1/IMG_9739.MOV",10.9,21.9,1,1),("/mnt/user-data/uploads/7797cc29-9c11-4914-8c72-e01d0d8584d1/IMG_9739.MOV",28.0,33.6,1,1),(tm(9743),0,3.875,1,1)]
inp=[];fc=[];dur=[]
for i,(f,a,b,sp,au) in enumerate(S):
    inp+=["-i",f]; d=(b-a)/sp; dur.append(d)
    fc.append(f"[{i}:v]trim={a}:{b},setpts=(PTS-STARTPTS)/{sp},fps=30,scale=1080:1920,setsar=1,format=yuv420p[v{i}]")
    if au: fc.append(f"[{i}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=mono,afade=t=in:d=0.04,afade=t=out:st={d-0.04:.3f}:d=0.04[a{i}]")
    else: fc.append(f"anullsrc=r=48000:cl=mono,atrim=0:{d:.3f}[a{i}]")
n=len(S)
fc.append("".join(f"[v{i}][a{i}]" for i in range(n))+f"concat=n={n}:v=1:a=1[vv][aa]")
fc.append("[vv]tpad=stop_mode=clone:stop_duration=2.5[vo]")
fc.append("[aa]highpass=f=80,afftdn=nr=10,apad=pad_dur=2.5,loudnorm=I=-14:TP=-1.5:LRA=9[ao]")
subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*inp,"-filter_complex",";".join(fc),"-map","[vo]","-map","[ao]","-c:v","libx264","-crf","14","-preset","fast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ar","48000","ed/base_h1.mp4"],check=True)
off=[0]
for d in dur: off.append(off[-1]+d)
D=off[-1]; print("D",D,[round(x,2) for x in off])
Tp,L=G.TOP,G.LOW
C=[(1,0.1,2.6,"VIGX H1 PRO","Cómo funciona","Colocación y modos",Tp,1),(1,2.8,5.7,"Paso 1","Cintura","",Tp,0),(3,0.1,4.6,"Paso 2","Rodillas","",Tp,0),(5,0.1,3.0,"Ajuste","3-4 dedos","por encima de la rodilla",Tp,0),
(7,0.1,2.1,"Paso 3","Encender","Interruptor general",Tp,0),(8,0.1,3.5,"Paso 4","Play","para empezar a funcionar",Tp,1),
(9,0.1,3.9,"Configuración","Se guarda en el equipo","",Tp,0),(9,4.3,10.8,"Modos","Diferentes modos","por ejemplo, que te inicie el movimiento",Tp,0),(10,0.1,5.5,"Asistencia","Simétrica o en una pierna","",Tp,0),
(11,0.2,3.7,"Visitante en IFEMA","«Como un títere»","",Tp,0)]
cards=[(off[s-1]+a,off[s-1]+b,st,ti,su,po,li) for s,a,b,st,ti,su,po,li in C]
import json; json.dump({"D":D,"cards":cards},open("ed/plan.json","w"),ensure_ascii=False)
label="0 Presentación"
G.PR="/home/user/editor-videos/Reels con Claude/Reels/2026-12-15 · VIGX H1 Pro presentación"
G.S=os.path.abspath("ed"); 
G.build(label,"h1",D,cards)

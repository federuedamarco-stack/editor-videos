import subprocess,glob,os,sys
sys.path.insert(0,"../kylin")
import kylin_gfx as G
U="/root/.claude/uploads/d01835c0-842d-5f46-b60e-65aa20332005"
T="/home/user/editor-videos/Reels con Claude/Tomas/2026-11-27 · IFEMA Ortopedia"
def up(n): return sorted(glob.glob(f"{U}/*IMG_{n}.*"))[-1]
def tm(n): return glob.glob(f"{T}/IMG_{n}.*")[0]
S=[ (tm("9738_comprimido"),23.3,26.3,1,1),(tm(9762),5.6,12.2,1,1),
 (up(9612),0,11,3,0),(up(9613),0,7.8,3,0),(up(9614),0,7.7,2.5,0),(tm(9737),0,2.1,1,0),(up(9615),0,6.5,3,0),(up(9616),0,14.3,4,0),
 (tm(9734),1.6,9.3,1,1),(tm(9735),4.9,8.6,1,1),(tm(9743),0,3.875,1,1),
 (tm(1486),4.3,7.9,1,1),(tm(1486),13.0,15.4,1,1),(tm("9738_comprimido"),5.0,7.6,1,1),(tm(9744),0.7,3.9,1,1),
 (tm("9738_comprimido"),9.0,15.0,1,0)]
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
C=[(1,0.2,2.9,"ExoMov","VIGX H1 PRO","Así funciona",Tp,1),(2,0.5,5.8,"Qué es","Exoesqueleto de cadera","Presentación en IFEMA Ortopedia",Tp,0),
(3,0.2,3.5,"Paso 1","Cintura","",Tp,0),(4,0.2,2.5,"Paso 2","Rodillas","",Tp,0),(5,0.1,3.0,"Ajuste","3-4 dedos","por encima de la rodilla",Tp,0),
(7,0.1,2.1,"Paso 3","Encender","Interruptor general",Tp,0),(8,0.1,3.5,"Paso 4","Play","para empezar a funcionar",Tp,1),
(9,0.2,2.6,"Potencia","Regulable","",Tp,0),(9,3.0,7.5,"Modo estándar","Copia tu paso","al ritmo al que andas",Tp,1),
(10,0.1,3.6,"Cadencia","Imita tu movimiento","hacia delante y hacia atrás",Tp,0),(11,0.2,3.7,"Visitante en IFEMA","«Como un títere»","",Tp,0),
(12,0.2,3.5,"Reacciones en IFEMA","«Se nota un montón»","",Tp,0),(13,0.1,2.3,"Reacciones en IFEMA","«Te ayuda a ir más rápido»","",Tp,0),
(14,0.1,2.5,"Reacciones en IFEMA","«Una sensación muy curiosa»","",Tp,0),(15,0.1,3.1,"Modo de uso","Persona sana","",Tp,0),
(16,0.3,5.8,"Para quién","Caminar · Trabajar","Senderismo y rehabilitación",Tp,0),(16,2.8,5.8,"Uso","6 modos","según el usuario",L,1)]
cards=[(off[s-1]+a,off[s-1]+b,st,ti,su,po,li) for s,a,b,st,ti,su,po,li in C]
import json; json.dump({"D":D,"cards":cards},open("ed/plan.json","w"),ensure_ascii=False)
label="0 Presentación"
G.PR="/home/user/editor-videos/Reels con Claude/Reels/2026-12-15 · VIGX H1 Pro presentación"
G.S=os.path.abspath("ed"); 
G.build(label,"h1",D,cards)

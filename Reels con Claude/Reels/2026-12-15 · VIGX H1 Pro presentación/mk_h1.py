import subprocess,glob,os,sys
sys.path.insert(0,"../kylin")
import kylin_gfx as G
U="/root/.claude/uploads/d01835c0-842d-5f46-b60e-65aa20332005"
def up(n): return sorted(glob.glob(f"{U}/*IMG_{n}.*"))[-1]
V9611="/mnt/user-data/uploads/4c2598a6-821c-457a-80ff-0eed190d2b9e/IMG_9611.MOV"
V9739="/mnt/user-data/uploads/7797cc29-9c11-4914-8c72-e01d0d8584d1/IMG_9739.MOV"
V9746="/mnt/user-data/uploads/bca7165d-0e79-4bab-b73c-4b8154f7d39f/IMG_9746.MOV"
import shutil
W="ed/parts"; shutil.rmtree(W,ignore_errors=True); os.makedirs(W)
def run(*a): subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-threads","2",*a],check=True)
VF="fps=30,scale=1080:1920,setsar=1,format=yuv420p"
ENC=["-c:v","libx264","-crf","14","-preset","veryfast","-pix_fmt","yuv420p"]
P=[(up(9612),3.5,2.4,1),(up(9612),6.0,1.1,2),(up(9613),0.5,4.0,1),(up(9614),1.5,4.0,1),(up(9615),0.3,3.2,1),(up(9616),6.5,3.6,1),
   (V9611,64.97,0.533,1),(V9611,65.93,1.233,1),(V9611,67.97,1.633,1),(up(9616),10.1,4.2,1),(up(9617),2.0,3.67,1)]
VZ=[(0.08,8.01,8.88),(1.03,9.18,10.54),(3.58,14.52,14.98),(4.12,15.57,17.25),(5.98,17.76,18.56),(6.86,18.86,23.29),(11.58,54.33,57.43),
    (14.83,60.82,61.02),(15.11,61.42,64.56),(18.38,65.02,65.47),(18.91,65.98,67.13),(20.14,68.02,69.48),(21.83,69.95,72.15),(24.11,72.7,74.54),(26.03,74.92,78.43)]
A=sum(d for _,_,d,_ in P)
# voz de la sección A (solo audio)
inp=[];fc=[]
for j,(st,a,b) in enumerate(VZ):
    L=b-a; inp+=["-ss",str(a),"-t",str(L),"-i",V9611]
    fc.append(f"[{j}:a]aresample=48000,aformat=channel_layouts=mono,afade=t=in:d=0.02,afade=t=out:st={L-0.02:.3f}:d=0.02,adelay={int(st*1000)}[w{j}]")
fc.append("".join(f"[w{j}]" for j in range(len(VZ)))+f"amix=inputs={len(VZ)}:normalize=0:duration=longest,apad,atrim=0:{A:.3f}[aA]")
run(*inp,"-filter_complex",";".join(fc),"-map","[aA]","-c:a","pcm_s16le",f"{W}/A.wav")
# vídeo de la sección A, pieza a pieza
lst=[]
for i,(f,a,d,sp) in enumerate(P):
    run("-ss",str(a),"-t",str(d*sp),"-i",f,"-an","-vf",f"setpts=(PTS-STARTPTS)/{sp},{VF}",*ENC,f"{W}/p{i}.mp4"); lst.append(f"file 'p{i}.mp4'")
open(f"{W}/l.txt","w").write("\n".join(lst))
run("-f","concat","-safe","0","-i",f"{W}/l.txt","-i",f"{W}/A.wav","-map","0:v","-map","1:a","-c:v","copy","-c:a","pcm_s16le",f"{W}/A.mov")
R=[(V9739,10.9,21.9),(V9739,28.0,33.6),(V9746,0,15.0),(V9746,38.7,47.3)]
dur=[A];lst=["file 'A.mov'"]
for i,(f,a,b) in enumerate(R):
    d=b-a; dur.append(d)
    run("-ss",str(a),"-t",str(d),"-i",f,"-vf",VF,"-af",f"aresample=48000,aformat=channel_layouts=mono,afade=t=in:d=0.04,afade=t=out:st={d-0.04:.3f}:d=0.04",*ENC,"-c:a","pcm_s16le",f"{W}/r{i}.mov"); lst.append(f"file 'r{i}.mov'")
open(f"{W}/l2.txt","w").write("\n".join(lst))
run("-f","concat","-safe","0","-i",f"{W}/l2.txt","-vf","tpad=stop_mode=clone:stop_duration=2.5","-af","highpass=f=80,afftdn=nr=10,apad=pad_dur=2.5,loudnorm=I=-14:TP=-1.5:LRA=9","-c:v","libx264","-crf","14","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ar","48000","ed/base_h1.mp4")
D=sum(dur); print("A",A,"D",D)
Tp=G.TOP
cards=[(0.05,1.25,"VIGX H1 PRO","Cómo funciona","Colocación y uso",Tp,1),(1.4,3.5,"Paso 1","Cintura","",Tp,0),(3.6,6.3,"Paso 2","Rodillas","",Tp,0),
(6.5,11.4,"Ajuste","3-4 dedos","por encima de la rodilla",Tp,0),(11.5,14.6,"Paso 3","Encender","Interruptor general en la parte de atrás",Tp,0),
(14.7,18.3,"Paso 4","Play","para empezar a funcionar",Tp,1),(18.4,21.7,"Paso 5","Activado","Ya empieza a actuar",Tp,0),(21.9,29.5,"Mandos","Potencia y modos","se regulan desde los botones",Tp,0)]
data=[("Batería","46 Wh","reemplazable"),("Autonomía","1–2 horas","8.000–12.000 pasos con una batería"),("Carga","1,5 horas","tiempo de carga"),
("Materiales","Fibra de carbono","y aleación de aluminio"),("Protección","IP56","grado de protección"),("Velocidad máx.","11 km/h",""),("App","Bluetooth","app para Android e iOS")]
for i,(s,t,u) in enumerate(data):
    a=A+0.4+i*(D-A-0.8)/len(data); cards.append((a,a+ (D-A-0.8)/len(data)-0.5,s,t,u,Tp,0))
G.PR="/home/user/editor-videos/Reels con Claude/Reels/2026-12-15 · VIGX H1 Pro presentación"
G.S=os.path.abspath("ed"); G.build("0 Presentación","h1",D,cards)

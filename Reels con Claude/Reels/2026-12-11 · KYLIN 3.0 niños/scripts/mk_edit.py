import subprocess, kylin_gfx as G
segs=[("vbox",1.5,4.5),("vbox",7.5,10.5),("vbox",12,19.5),("v4",0,4),("v4",10,13),("v4",16,19),("v4",21,23.5),("v1",9,12.6),("v2",0.2,3.7),("v2",15,20.5),("v3",4,8),("v3",12,16),("v3",22,26),("v4",46,53)]
inp=[];flt=[]
for i,(k,a,b) in enumerate(segs):
    inp+=["-i",f"base_{k}.mp4"]
    flt.append(f"[{i}:v]trim={a}:{b},setpts=PTS-STARTPTS,fps=30,format=yuv420p[s{i}]")
n=len(segs)
fc=";".join(flt)+";"+"".join(f"[s{i}]" for i in range(n))+f"concat=n={n}:v=1:a=0,tpad=stop_mode=clone:stop_duration=2.5[o]"
subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*inp,"-filter_complex",fc,"-map","[o]","-an","-c:v","libx264","-crf","14","-preset","fast","-pix_fmt","yuv420p","base_edit.mp4"],check=True)
D=sum(b-a for _,a,b in segs); print("D",D)
T,L=G.TOP,G.LOW
cards=[(0.3,2.9,"ExoMov","KYLIN 3.0","Exoesqueleto para niños",T,0),
(14.0,17.3,"Colocación","Sencilla","Correas ajustables",T,0),
(17.7,20.4,"Cierres","Liberación rápida","para ponerlo y quitarlo",T,0),
(21.0,25.8,"Ajuste","Pierna de 29–59 cm","longitud según el niño",T,0),
(26.1,29.4,"Ajuste","Cintura de 50–70 cm","",L,0),
(29.8,33.0,"Peso","Solo 1,8 kg","",T,0),
(33.4,38.4,"Asistencia","Adaptativa","Reconoce el movimiento",T,1),
(39.0,42.4,"Autonomía","Hasta 24.000 pasos","",L,1),
(43.0,46.4,"Materiales","Aluminio y fibra de carbono","",L,0),
(51.2,57.0,"KYLIN 3.0","Exoesqueleto infantil","",L,0)]
G.V={"5 Edit completo":("edit",D,cards)}
G.build("5 Edit completo","edit",D,cards)

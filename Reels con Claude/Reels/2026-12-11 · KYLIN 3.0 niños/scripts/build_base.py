import cv2, numpy as np, subprocess, sys
END=2.5
# ventanas de pixelado en coordenadas del vídeo original (478x850): [(t, x0,y0,x1,y1), ...]; entre claves se interpola
WIN={
 "v1":[[(0.0,40,0,340,230),(0.85,40,0,340,230)],[(7.9,140,0,400,190),(9.7,140,0,400,190)]],
 "v2":[],
 "v3":[[(2.35,80,0,300,150),(2.9,80,0,300,150)],[(3.65,40,0,330,210),(5.6,40,0,330,210)],
       [(11.0,170,110,400,290),(11.3,170,110,400,290),(11.75,220,110,430,280),(12.0,240,90,430,250),(12.25,240,40,430,200),(12.5,230,0,430,170),(13.05,230,0,430,170)],
       [(23.4,100,0,340,170),(24.3,100,0,340,170)],[(30.4,20,0,300,190),(31.45,20,0,300,190)]],
 "v4":[[(43.0,80,0,290,150),(44.0,70,10,290,200),(45.0,150,0,350,160),(46.0,90,0,270,170),(46.5,60,0,250,160),(47.5,80,20,230,190),(48.25,200,30,340,200),(48.6,170,0,330,170),(50.2,170,0,330,170)],
       [(52.3,140,70,330,230),(53.3,140,70,330,230)]],
}
def box_at(wins,t):
    for w in wins:
        if w[0][0]<=t<=w[-1][0]:
            for a,b in zip(w,w[1:]):
                if a[0]<=t<=b[0]:
                    k=(t-a[0])/max(b[0]-a[0],1e-6); return [a[i]+(b[i]-a[i])*k for i in range(1,5)]
    return None
def pixel(f,b):
    x0,y0,x1,y1=[int(round(v)) for v in b]; H,W=f.shape[:2]
    x0=max(0,x0);y0=max(0,y0);x1=min(W,x1);y1=min(H,y1)
    r=f[y0:y1,x0:x1]; bw=max(2,(x1-x0)//9); bh=max(2,(y1-y0)//9)
    s=cv2.resize(r,(max(1,(x1-x0)//bw),max(1,(y1-y0)//bh)),interpolation=cv2.INTER_AREA)
    f[y0:y1,x0:x1]=cv2.resize(s,(x1-x0,y1-y0),interpolation=cv2.INTER_NEAREST)
def run(name,src,out,segs=None):
    """segs: lista de (inicio, fin, velocidad) en segundos del original; None = todo"""
    cap=cv2.VideoCapture(src); fps=cap.get(5); N=int(cap.get(7)); wins=WIN.get(name,[])
    frames_out=[]
    if segs is None: segs=[(0,N/fps,1.0)]
    p=subprocess.Popen(["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","1080x1920","-r","30","-i","-","-vf",f"tpad=stop_mode=clone:stop_duration={END}","-c:v","libx264","-crf","14","-preset","fast","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    last=None
    for a,b,sp in segs:
        n=int((b-a)/sp*30)
        for k in range(n):
            t=a+k*sp/30; i=int(round(t*fps))
            if last!=i:
                cap.set(cv2.CAP_PROP_POS_FRAMES,i); ok,f=cap.read()
                if not ok: break
                bx=box_at(wins,t)
                if bx: pixel(f,bx)
                up=cv2.resize(f,(1080,1920),interpolation=cv2.INTER_LANCZOS4); last=i
            p.stdin.write(up.tobytes())
    p.stdin.close(); p.wait()
if __name__=="__main__":
    name=sys.argv[1]
    if name=="vbox":
        segs=[(2.0,8.0,2.0),(18.0,30.0,2.0),(66.0,72.0,1.5),(83.0,90.0,1.0),(90.0,104.0,2.0)]
        run("vbox","vbox.mp4","base_vbox.mp4",segs)
    else:
        run(name,name+".mp4","base_"+name+".mp4")
    print("ok",name)

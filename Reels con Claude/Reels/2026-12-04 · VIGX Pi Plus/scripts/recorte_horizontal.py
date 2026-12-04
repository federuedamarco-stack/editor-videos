import cv2, numpy as np, subprocess, sys, json
from scipy.ndimage import gaussian_filter1d
src,out,keys = sys.argv[1],sys.argv[2],json.loads(sys.argv[3])  # keys: [[t,x],...]
cap=cv2.VideoCapture(src); W=int(cap.get(3)); H=int(cap.get(4)); fps=cap.get(5); N=int(cap.get(7)); cw=int(H*9/16)
t=np.array([k[0] for k in keys]); x=np.array([k[1] for k in keys],float)
allx=np.interp(np.arange(N)/fps,t,x); allx=gaussian_filter1d(allx,fps*0.5,mode="nearest")
p=subprocess.Popen(["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","1080x1920","-r","30","-i","-","-c:v","libx264","-crf","14","-preset","fast","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
i=0
while True:
    ok,f=cap.read()
    if not ok: break
    if i%2==0:
        x0=int(np.clip(allx[i]-cw/2,0,W-cw)); p.stdin.write(cv2.resize(f[:,x0:x0+cw],(1080,1920),interpolation=cv2.INTER_LANCZOS4).tobytes())
    i+=1
p.stdin.close(); p.wait(); print(out)

"""Find low-energy gaps (pauses) from the audio envelope. Prints gaps > MIN s."""
import sys, subprocess, numpy as np
src=sys.argv[1]; thr_db=float(sys.argv[2]) if len(sys.argv)>2 else -28; MIN=float(sys.argv[3]) if len(sys.argv)>3 else 0.25
raw=subprocess.run(["ffmpeg","-v","error","-i",src,"-ac","1","-ar","16000","-f","s16le","-"],capture_output=True).stdout
a=np.frombuffer(raw,dtype=np.int16).astype(np.float32)/32768
hop=160; n=len(a)//hop
rms=np.sqrt((a[:n*hop].reshape(n,hop)**2).mean(1)+1e-12); db=20*np.log10(rms)
db=np.convolve(db,np.ones(3)/3,mode='same')
ref=np.percentile(db[db>-60],90)
quiet=db<ref+thr_db
gaps=[];st=None
for i,q in enumerate(quiet):
    t=i*hop/16000
    if q and st is None: st=t
    if not q and st is not None:
        if t-st>=MIN: gaps.append((round(st,3),round(t,3)))
        st=None
if st is not None: gaps.append((round(st,3),round(n*hop/16000,3)))
print(f"ref={ref:.1f}dB thr={ref+thr_db:.1f}dB")
for g in gaps: print(f"{g[0]:.2f}-{g[1]:.2f} ({g[1]-g[0]:.2f})")

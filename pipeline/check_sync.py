"""Cross-correlate source audio at the start of range k with final.mp4 at the expected cut time."""
import sys, json, subprocess, numpy as np
from pathlib import Path
E=Path(sys.argv[1]).resolve(); final=E/(sys.argv[2] if len(sys.argv)>2 and not sys.argv[2].startswith("--") else "final.mp4")
edl=json.loads((E/"edl.json").read_text()); src=edl["sources"]["VID"]; SR=8000
if final.suffix.lower()!=".wav":   # seeking inside AAC/MP4 near the end is inaccurate: decode once to WAV
    tmpw=E/"verify"/"_final_audio.wav"
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(final),"-vn","-ac","1","-ar","48000","-c:a","pcm_s16le",str(tmpw)],check=True); final=tmpw
def aud(p,ss,t):
    raw=subprocess.run(["ffmpeg","-v","error","-ss",f"{ss:.3f}","-i",str(p),"-t",f"{t:.3f}","-ac","1","-ar",str(SR),"-f","s16le","-"],capture_output=True).stdout
    return np.frombuffer(raw,dtype=np.int16).astype(np.float32)
seg=[]
for i,r in enumerate(edl["ranges"]):
    p=E/"clips_graded"/f"seg_{i:02d}_{r['source']}.mp4"
    seg.append(float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)],capture_output=True,text=True).stdout))
cuts=np.concatenate([[0],np.cumsum(seg)])
n=len(edl["ranges"]); ks=range(n) if "--all" in sys.argv else sorted(set([0]+[int(n*f) for f in (0.25,0.5,0.75)]+[n-1]))
for k in ks:
    r=edl["ranges"][k]; L=min(1.5,r["end"]-r["start"])
    a=aud(src,r["start"],L); M=0.3; b=aud(final,max(0,cuts[k]-M),L+2*M); m=M if cuts[k]>=M else cuts[k]
    a=a-a.mean(); best=None
    for lag in range(0,len(b)-len(a)):
        seg_b=b[lag:lag+len(a)]; c=np.dot(a,seg_b-seg_b.mean())/(np.linalg.norm(a)*np.linalg.norm(seg_b-seg_b.mean())+1e-9)
        if best is None or c>best[0]: best=(c,lag)
    off=best[1]/SR-m
    print(f"seg {k:3d}: expected {cuts[k]:7.2f}s  found {cuts[k]+off:7.2f}s  offset {off:+.3f}s  (corr {best[0]:.2f})")

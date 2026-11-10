"""EDL from the audio envelope: shrink every pause >= MINGAP to a short natural residue.
usage: build_edl.py SRC EDIT_DIR [--thr -22] [--mingap 0.30] [--end T] [--excise a-b ...]"""
import sys, json, subprocess, argparse, numpy as np
from pathlib import Path
ap=argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("edit")
ap.add_argument("--thr",type=float,default=-22); ap.add_argument("--mingap",type=float,default=0.30)
ap.add_argument("--post",type=float,default=0.11); ap.add_argument("--pre",type=float,default=0.07)
ap.add_argument("--end",type=float); ap.add_argument("--excise",nargs="*",default=[])
a=ap.parse_args(); E=Path(a.edit)
raw=subprocess.run(["ffmpeg","-v","error","-i",a.src,"-ac","1","-ar","16000","-f","s16le","-"],capture_output=True).stdout
x=np.frombuffer(raw,dtype=np.int16).astype(np.float32)/32768; hop=160; n=len(x)//hop
db=20*np.log10(np.sqrt((x[:n*hop].reshape(n,hop)**2).mean(1)+1e-12)); db=np.convolve(db,np.ones(3)/3,mode='same')
ref=np.percentile(db[db>-60],90); quiet=db<ref+a.thr; dur=n*hop/16000
gaps=[];st=None
for i,q in enumerate(list(quiet)+[False]):
    t=i*hop/16000
    if q and st is None: st=t
    if not q and st is not None:
        if t-st>=a.mingap or st==0: gaps.append((st,min(t,dur)))
        st=None
if quiet[-1] and (not gaps or gaps[-1][1]<dur-0.05): pass
# speech ranges = complement of gaps, padded into the gap
ranges=[]; cur=0.0
for g0,g1 in gaps:
    if g0>cur: ranges.append([cur,g0])
    cur=g1
if cur<dur: ranges.append([cur,dur])
out=[]
for k,(s,e) in enumerate(ranges):
    s2=s-a.pre if s>0.01 else s
    e2=e+a.post
    out.append([max(0,s2),min(dur,e2)])
# drop leading/trailing pure-silence ranges handled by gaps; apply end hold
if a.end: out=[r for r in out if r[0]<a.end]; out[-1][1]=a.end
for ex in a.excise:
    c0,c1=map(float,ex.split("-")); nxt=[]
    for s,e in out:
        if c1<=s or c0>=e: nxt.append([s,e]); continue
        if c0>s: nxt.append([s,c0])
        if c1<e: nxt.append([c1,e])
    out=nxt
out=[r for r in out if r[1]-r[0]>0.12]
edl={"version":1,"sources":{"VID":str(Path(a.src).resolve())},
     "ranges":[{"source":"VID","start":round(s,3),"end":round(e,3)} for s,e in out],
     "grade":(E/"grade_filter.txt").read_text().strip()}
edl["total_duration_s"]=round(sum(e-s for s,e in out),2)
(E/"edl.json").write_text(json.dumps(edl,ensure_ascii=False,indent=1))
print(f"ref={ref:.1f} thr={ref+a.thr:.1f}  {len(out)} ranges, {edl['total_duration_s']}s of {dur:.1f}s")
for s,e in out: print(f"{s:.2f}-{e:.2f}",end="  ")
print()

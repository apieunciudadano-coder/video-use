"""base.mp4 + card PNGs (alpha fades) + processed voice_track.wav -> final.mp4 (-14 LUFS, TP<=-1)."""
import sys, json, subprocess
from pathlib import Path
sys.path.insert(0,"/home/user/video-use/helpers")
import render
E=Path(sys.argv[1]).resolve(); edl=json.loads((E/"edl.json").read_text())
VOICE=(E/"voice_chain.txt").read_text().strip(); cards=edl.get("cards",[])
cmd=["ffmpeg","-v","error","-y","-i",str(E/"base.mp4")]
for c in cards: cmd+=["-loop","1","-t",f"{c['duration']:.3f}","-framerate","30","-i",c["file"]]
cmd+=["-i",str(E/"voice_track.wav")]; vi=len(cards)+1
parts=[]; prev="0:v"
for k,c in enumerate(cards):
    d=c["duration"]; fi,fo=c["fade_in"],c["fade_out"]
    parts.append(f"[{k+1}:v]format=rgba,fade=t=in:st=0:d={fi}:alpha=1,fade=t=out:st={d-fo:.3f}:d={fo}:alpha=1,setpts=PTS-STARTPTS+{c['start']:.3f}/TB[c{k}]")
    parts.append(f"[{prev}][c{k}]overlay=0:0:enable='between(t,{c['start']:.3f},{c['start']+d:.3f})':eof_action=pass[v{k}]")
    prev=f"v{k}"
parts.append(f"[{prev}]format=yuv420p[outv]")
parts.append(f"[{vi}:a]{VOICE},atrim=start=0.025,asetpts=PTS-STARTPTS,apad=pad_dur=0.05[outa]")
pre=E/"final.prenorm.mov"
cmd+=["-filter_complex",";".join(parts),"-map","[outv]","-map","[outa]","-c:v","libx264","-preset","slow","-crf","16","-pix_fmt","yuv420p","-r","30",
      "-c:a","pcm_s16le","-ar","48000","-shortest",str(pre)]
subprocess.run(cmd,check=True)
render.apply_loudnorm_two_pass(pre,E/"final.mp4")
out=subprocess.run(["ffmpeg","-nostats","-i",str(E/"final.mp4"),"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
tp=float([l for l in out.splitlines() if l.strip().startswith("Peak:")][-1].split()[1])
if tp>-1.0:
    tmp=E/"final_l.mp4"
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(E/"final.mp4"),"-c:v","copy","-af","aresample=192000,alimiter=limit=0.85:level=disabled:latency=1,aresample=48000","-c:a","aac","-b:a","320k",str(tmp)],check=True)
    tmp.replace(E/"final.mp4"); print(f"true peak {tp} -> limited")
pre.unlink(missing_ok=True)
out=subprocess.run(["ffmpeg","-nostats","-i",str(E/"final.mp4"),"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
print("\n".join(l for l in out.splitlines() if l.strip().startswith(("I:","Peak:"))))

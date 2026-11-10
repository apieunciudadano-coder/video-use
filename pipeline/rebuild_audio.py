"""voice_track.wav: per-segment audio padded/trimmed to that segment's exact video length (no drift)."""
import sys, json, subprocess
from pathlib import Path
E=Path(sys.argv[1]).resolve(); edl=json.loads((E/"edl.json").read_text())
tmp=E/"verify/aud"; tmp.mkdir(parents=True,exist_ok=True); parts=[]; tv=0
for i,r in enumerate(edl["ranges"]):
    p=E/"clips_graded"/f"seg_{i:02d}_{r['source']}.mp4"
    d=float(subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=duration","-of","csv=p=0",str(p)],capture_output=True,text=True).stdout.strip() or 0) \
      or float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)],capture_output=True,text=True).stdout)
    o=tmp/f"a_{i:02d}.wav"
    N=round(d*48000)
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(p),"-vn","-af",f"aresample=48000,apad=whole_len={N},atrim=end_sample={N}","-ac","1","-c:a","pcm_s16le",str(o)],check=True)
    parts.append(o); tv+=d
lst=tmp/"list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(lst),"-c","copy",str(E/"voice_track.wav")],check=True)
va=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(E/"voice_track.wav")],capture_output=True,text=True).stdout)
vb=float(subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=duration","-of","csv=p=0",str(E/"base.mp4")],capture_output=True,text=True).stdout)
print(f"voice track {va:.3f}s, segments {tv:.3f}s, base video {vb:.3f}s")

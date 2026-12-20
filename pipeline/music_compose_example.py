import json, subprocess, glob
E="/home/user/music01/edit"
e=json.load(open(f"{E}/edl.json"))
L=[float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f"{E}/clips_graded/seg_{i:02d}_VID.mp4"],capture_output=True,text=True).stdout) for i in range(len(e['ranges']))]
def ot(t):
    o=0
    for r,l in zip(e['ranges'],L):
        if r['start']<=t<=r['end']: return o+t-r['start']
        o+=l
a=round(ot(23.80),3); b=round(ot(29.42),3); d=round(b-a,3); total=round(sum(L),3)
print("ins1",a,b,d,"total",total)
CROP="crop=574:1020:73:200,scale=1080:1920:flags=lanczos,setsar=1,fps=30,format=yuv420p"
# measure loudness of music excerpt
S2,D2=51.2,5.4
m=subprocess.run(["ffmpeg","-nostats","-ss",str(S2),"-t",str(D2),"-i",f"{E}/assets/short.mp4","-af","ebur128","-f","null","-"],capture_output=True,text=True).stderr
I=float([l for l in m.splitlines() if l.strip().startswith("I:")][-1].split()[1]); g=round(-15.0-I,2); print("music I",I,"gain",g)
fc=(f"[1:v]{CROP},trim=0:{d},setpts=PTS-STARTPTS,format=yuva420p,fade=t=in:st=0:d=0.25:alpha=1,fade=t=out:st={d-0.25:.3f}:d=0.25:alpha=1,setpts=PTS+{a}/TB[i1];"
    f"[0:v][i1]overlay=0:0:eof_action=pass,format=yuv420p,fps=30,settb=1/30[v0];"
    f"[2:v]{CROP},trim=0:{D2},setpts=PTS-STARTPTS,fade=t=out:st={D2-0.4}:d=0.4,settb=1/30[v2];"
    f"[v0][v2]xfade=transition=fade:duration=0.25:offset={total-0.25:.3f}[vout];"
    f"[2:a]atrim=0:{D2},asetpts=PTS-STARTPTS,aresample=48000,volume={g}dB,afade=t=in:st=0:d=0.3,afade=t=out:st={D2-0.6}:d=0.6[a2];"
    f"[0:a]aresample=48000[a0];[a0][a2]acrossfade=d=0.25[aout]")
subprocess.run(["ffmpeg","-v","warning","-y","-i",f"{E}/final.mp4","-ss","8.4","-t",str(d+0.5),"-i",f"{E}/assets/short.mp4","-ss",str(S2),"-t",str(D2+0.5),"-i",f"{E}/assets/short.mp4",
 "-filter_complex",fc,"-map","[vout]","-map","[aout]","-c:v","libx264","-preset","slow","-crf","16","-pix_fmt","yuv420p","-c:a","pcm_s16le",f"{E}/composite.mov"],check=True,capture_output=False)
subprocess.run(["ffmpeg","-v","error","-y","-i",f"{E}/composite.mov","-c:v","copy","-af","aresample=192000,alimiter=limit=0.85:level=disabled:latency=1,aresample=48000","-c:a","aac","-b:a","320k","-movflags","+faststart",f"{E}/final_music.mp4"],check=True,capture_output=False)
print(subprocess.run(["ffmpeg","-nostats","-i",f"{E}/final_music.mp4","-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr.splitlines()[-12:])

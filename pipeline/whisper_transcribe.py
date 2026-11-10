"""Local fallback: faster-whisper word timestamps -> Scribe-like JSON (words with type word/spacing)."""
import sys, json, subprocess
from pathlib import Path
from faster_whisper import WhisperModel
src, out = Path(sys.argv[1]), Path(sys.argv[2])
wav = out.with_suffix(".wav")
subprocess.run(["ffmpeg","-v","error","-y","-i",str(src),"-ac","1","-ar","16000",str(wav)],check=True)
model = WhisperModel(sys.argv[3] if len(sys.argv)>3 else "large-v3-turbo", device="cpu", compute_type="int8")
import wave, numpy as np
wf=wave.open(str(wav)); audio=np.frombuffer(wf.readframes(wf.getnframes()),dtype=np.int16).astype(np.float32)/32768
segs, info = model.transcribe(audio, language="es", word_timestamps=True, vad_filter=False,
                              condition_on_previous_text=False, beam_size=5)
words=[]; prev=None
for s in segs:
    for w in s.words:
        t=w.word.strip()
        if not t: continue
        if prev is not None and w.start>prev:
            words.append({"text":" ","start":round(prev,3),"end":round(w.start,3),"type":"spacing"})
        words.append({"text":t,"start":round(w.start,3),"end":round(w.end,3),"type":"word","prob":round(w.probability,3)})
        prev=w.end
out.write_text(json.dumps({"language_code":"es","text":" ".join(x["text"] for x in words if x["type"]=="word"),"words":words},ensure_ascii=False,indent=1))
print("words:",sum(1 for x in words if x["type"]=="word"))

"""Render card PNGs (lower band + optional opening hook) and store timings in edl.json["cards"].
usage: make_cards.py EDIT_DIR TRANSCRIPT_JSON   (EDIT_DIR/scripts/cards_list.py defines CARDS and optional HOOK)"""
import sys, json, subprocess, importlib.util
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
E=Path(sys.argv[1]).resolve(); TR=Path(sys.argv[2]).resolve()
spec=importlib.util.spec_from_file_location("cl",E/"scripts/cards_list.py"); cl=importlib.util.module_from_spec(spec); spec.loader.exec_module(cl)
CARDS=cl.CARDS; HOOK=getattr(cl,"HOOK",None)
FD="/usr/share/fonts/opentype/inter/"
W,H=1080,1920; GOLD=(232,194,106,255); WHITE=(255,255,255,255); SUBC=(222,222,222,255)
BAND=(14,16,15,185); BAND_CY=1360; MAXW=860

def runs_of(text):
    """split into words, each a list of (chars,color); '*' toggles gold. Punctuation stays glued."""
    words=[]; gold=False
    for wtok in text.split(" "):
        runs=[]; buf=""
        for ch in wtok:
            if ch=="*":
                if buf: runs.append((buf,GOLD if gold else None)); buf=""
                gold=not gold
            else: buf+=ch
        if buf: runs.append((buf,GOLD if gold else None))
        if runs: words.append(runs)
    return words

def wrap(words,font,maxw):
    sp=font.getlength(" "); lines=[[]]; cw=0
    for w in words:
        ww=sum(font.getlength(t) for t,_ in w)
        if lines[-1] and cw+sp+ww>maxw: lines.append([]); cw=0
        cw+=(sp if lines[-1] else 0)+ww; lines[-1].append(w)
    # never leave a lone punctuation-only word on a line
    for i in range(1,len(lines)):
        if len(lines[i])==1 and all(not c.isalnum() for t,_ in lines[i][0] for c in t):
            lines[i-1]+=lines[i]; lines[i]=[]
    return [l for l in lines if l]

def line_w(line,font): return sum(sum(font.getlength(t) for t,_ in w) for w in line)+font.getlength(" ")*(len(line)-1)

def draw_line(d,x,y,line,font,base):
    sp=font.getlength(" ")
    for j,w in enumerate(line):
        if j: x+=sp
        for t,c in w:
            d.text((x,y),t,font=font,fill=c or base); x+=font.getlength(t)

def card_image(title,sub=None):
    ft=ImageFont.truetype(FD+"Inter-Bold.otf",54); fs=ImageFont.truetype(FD+"Inter-Medium.otf",34)
    tl=wrap(runs_of(title),ft,MAXW); sl=wrap(runs_of(sub),fs,MAXW) if sub else []
    lh_t,lh_s=68,46
    tw=max([line_w(l,ft) for l in tl]+[line_w(l,fs) for l in sl])
    padx,pady,bar=36,26,8
    bw=int(tw+2*padx+bar+14); bh=int(len(tl)*lh_t+(len(sl)*lh_s+8 if sl else 0)+2*pady-10)
    img=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(img)
    x0=(W-bw)//2; y0=BAND_CY-bh//2
    d.rounded_rectangle([x0,y0,x0+bw,y0+bh],18,fill=BAND)
    d.rounded_rectangle([x0+padx-6,y0+pady,x0+padx-6+bar,y0+bh-pady],4,fill=GOLD)
    tx=x0+padx+bar+8; y=y0+pady-6
    for l in tl: draw_line(d,tx,y,l,ft,WHITE); y+=lh_t
    if sl:
        y+=4
        for l in sl: draw_line(d,tx,y,l,fs,SUBC); y+=lh_s
    return img

def hook_image(text):
    size=84
    while True:
        f=ImageFont.truetype(FD+"Inter-Black.otf",size); parts=text.split("|")
        lines=[l for part in parts for l in wrap(runs_of(part.strip()),f,880)]
        if len(lines)==len(parts) or size<=64: break
        size-=2
    lh=int(size*1.24)
    img=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(img)
    tw=max(line_w(l,f) for l in lines); bw=int(tw+96); bh=len(lines)*lh+70
    x0=(W-bw)//2; y0=1010-bh//2
    d.rounded_rectangle([x0,y0,x0+bw,y0+bh],28,fill=(10,10,12,170))
    sh=Image.new("RGBA",(W,H),(0,0,0,0)); ds=ImageDraw.Draw(sh); y=y0+28
    for l in lines: draw_line(ds,(W-line_w(l,f))/2+3,y+4,l,f,(0,0,0,170)); y+=lh
    img=Image.alpha_composite(img,sh.filter(ImageFilter.GaussianBlur(3))); d=ImageDraw.Draw(img); y=y0+28
    for l in lines: draw_line(d,(W-line_w(l,f))/2,y,l,f,WHITE); y+=lh
    return img

if __name__=="__main__":
    edl=json.loads((E/"edl.json").read_text())
    words=[x for x in json.loads(TR.read_text())["words"] if x["type"] in ("word","audio_event")]
    def seg_len(i,r):
        p=E/"clips_graded"/f"seg_{i:02d}_{r['source']}.mp4"
        if p.exists():
            return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)],capture_output=True,text=True).stdout)
        return r["end"]-r["start"]
    SEG=[seg_len(i,r) for i,r in enumerate(edl["ranges"])]; total=sum(SEG)
    def out_time(t):
        off=0.0
        for r,L in zip(edl["ranges"],SEG):
            if r["start"]<=t<r["end"]: return off+t-r["start"]
            if t<r["start"]: return off
            off+=L
        return off
    A=E/"animations"; A.mkdir(exist_ok=True); cards=[]
    floor=0.25
    if HOOK:
        htext,hdur=HOOK; hook_image(htext).save(A/"hook.png")
        cards.append({"file":str(A/"hook.png"),"start":0.0,"duration":hdur,"fade_in":0.2,"fade_out":0.2,"text":htext.replace("*","").replace("|"," ")})
        print(f"hook:    0.00s +{hdur:.2f}s  {htext.replace('*','').replace('|',' ')}   (first cut at {SEG[0]:.2f}s)")
        floor=hdur+0.4
    starts=[max(floor,out_time(words[i]["start"])-0.15) for i,*_ in CARDS]
    for k,((wi,title,sub),t0) in enumerate(zip(CARDS,starts)):
        n=len(title.split())+(len(sub.split()) if sub else 0)
        dur=min(5.5,min(5.0,max(3.2,1.6+0.32*n))+1.5)
        nxt=starts[k+1] if k+1<len(starts) else total
        dur=round(min(dur,nxt-t0-0.3,total-t0-0.2),2)
        p=A/f"card_{k}.png"; card_image(title,sub).save(p)
        cards.append({"file":str(p),"start":round(t0,3),"duration":dur,"fade_in":0.45,"fade_out":0.25,"text":title.replace("*","")})
        print(f"card_{k}: {t0:6.2f}s +{dur:.2f}s  [{n}w] {title.replace('*','')}" + ("  <3s!" if dur<3 else ""))
    cov=sum(c["duration"] for c in cards if "hook" not in c["file"])
    print(f"total {total:.2f}s, lower-card coverage {cov/total:.0%}")
    edl["cards"]=cards; (E/"edl.json").write_text(json.dumps(edl,ensure_ascii=False,indent=1))

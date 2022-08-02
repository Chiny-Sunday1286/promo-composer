#!/usr/bin/env python3
"""Promo-video composer: one ffmpeg filter_complex graph, rendered in a single pass.

Reads per-scene narration durations (ffprobe) and derives every timing from them,
then emits scene chains (looped stock clips, per-scene grade, handheld shake,
pop-in animated text), a synthesized SFX bank (aevalsrc math - no sample files),
an arcade HUD with a $-counter/XP bar/blink, xfade transitions, bgm+VO+SFX mix
normalized to -16 LUFS. Writes the exact ffmpeg command to cmd.sh so any build
is reproducible/diffable byte-for-byte.

Layout expected in the repo dir (or PROMO_DIR):
  vo/<scene>.mp3, clips/<name>.mp4, bgm.mp3  ->  promo_final.mp4 + cmd.sh
"""
import subprocess, os, sys

D = os.environ.get("PROMO_DIR") or os.path.dirname(os.path.abspath(__file__))
os.chdir(D)

def find_font():
    if os.environ.get("FONT"):
        return os.environ["FONT"]
    for c in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf"):
        if os.path.exists(c):
            return c
    sys.exit("No bold TTF found; set FONT=/path/to/bold.ttf")

FONT = find_font()
GREEN = "0x1DBF73"

def dur(f):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip()
    return float(out)

VS = ["S0","S0B","S1","S2","S3","S4","S5","S6"]
VO = {s: dur(f"vo/{s}.mp3") for s in VS}

def pop(txt, ts, size, col, yfrac, hold=None):
    """Bounce-in text: alpha ramp, font-size overshoot+cos decay, slide-down ease."""
    if hold is not None:
        al = rf"if(lt(t\,{ts})\,0\,if(lt(t\,{ts+hold})\,min(1\,(t-{ts})/0.18)\,max(0\,1-(t-{ts+hold})/0.3)))"
    else:
        al = rf"if(lt(t\,{ts})\,0\,min(1\,(t-{ts})/0.18))"
    fs = rf"{size}*(1+0.16*exp(-7*max(0\,t-{ts}))*cos(10*max(0\,t-{ts})))"
    y = rf"h*{yfrac}+36*exp(-9*max(0\,t-{ts}))"
    return (rf",drawtext=fontfile={FONT}:text='{txt}':fontcolor={col}:fontsize='{fs}':"
            rf"x='(w-text_w)/2':y='{y}':borderw=5:bordercolor=black@0.7:"
            rf"box=1:boxcolor=black@0.45:boxborderw=24:alpha='{al}'")

def shake(vfx, freq=0.55):
    return (rf"scale=2040:1148:force_original_aspect_ratio=increase,crop=2040:1148,"
            rf"crop=1920:1080:x='(iw-1920)/2+14*sin(2*PI*t*{freq})':y='(ih-1080)/2+10*cos(2*PI*t*{freq*0.75})',"
            rf"{vfx}")

def gameplay(vfx, freq=0.9, speed=1.18):
    """Gameplay-cam FX: speed-up, handheld shake, punchy grade, scanlines, hue pulse.
    Pre-corrects the global olive grade: blue mids, heavy sat/contrast, sharpen."""
    return (rf"setpts=PTS/{speed},{shake(vfx + ',colorbalance=gm=-0.06:bm=0.05,unsharp=5:5:0.8:5:5:0.0', freq)},"
            rf"drawgrid=w=iw:h=4:t=1:c=black@0.07,"
            rf"hue=h='5*sin(2*PI*t/0.7)':s=1.06")

# scene: (vo, clip, video_fx_before_text, [texts])
S = [
 ("S0","navy","eq=brightness=0.02:saturation=1.1",[
    pop("★  REAL REVIEWS. REAL RESULTS.  ★",0.2,52,GREEN,0.16),
    pop("★★★★★  \"Hooks that actually hook. 4X watch time in 30 days.\"  — @QuietCashYT",1.2,38,"white",0.36,hold=2.9),
    pop("★★★★★  \"Best money spent on my channel. Period.\"  — @DocuDan",2.2,38,"white",0.50,hold=2.4),
    pop("★★★★★  \"Video batches like clockwork. Shorts too.\"  — @SleepyChannel",3.2,38,"white",0.64,hold=1.7)]),
 ("S0B","tl2","eq=brightness=0.2:gamma=1.35:saturation=1.2",[
    pop("REAL TIMELINE.  REAL EDITOR.",0.3,60,"white",0.40),
    pop("No resold stock. No gimmicks.",2.6,44,GREEN,0.58)]),
 ("S1","bills","eq=brightness=0.03:saturation=1.2",[
    pop("Make money while you sleep",0.3,72,"white",0.38),
    pop("No camera.  No face.  No problem.",2.0,48,GREEN,0.54)]),
 ("S2","gta6_launch",gameplay("eq=saturation=1.55:contrast=1.22:brightness=0.03:gamma=1.06"),[
    pop("Faceless channels are BOOMING on YouTube",0.5,64,"white",0.40),
    pop("You sleep.  The channel earns.",4.5,48,GREEN,0.56)]),
 ("S3","tl2","eq=brightness=0.15:gamma=1.3:saturation=1.15",[
    pop("✔  Hook-first scripts",1.0,64,"white",0.42,hold=3.2),
    pop("✔  Clean, natural voiceovers",4.5,64,"white",0.42,hold=3.2),
    pop("✔  Full-HD edits, captions, music & SFX",8.0,58,GREEN,0.42)]),
 ("S4","graph","eq=brightness=0.04:saturation=1.2",[
    pop("+100 XP  Click-worthy thumbnails included",0.5,58,"white",0.40),
    pop("+1,000 reach  SEO titles, tags & descriptions",3.2,48,GREEN,0.56)]),
 ("S5","gta6_launch",gameplay("eq=saturation=1.45:contrast=1.18:brightness=0.03:gamma=1.05",freq=0.7,speed=1.12),[
    pop("PICK YOUR TRACK",0.5,62,"white",0.36),
    pop("3-min starter  ▸  8-min documentary",2.2,48,GREEN,0.52),
    pop("Monthly batches + Shorts included",4.6,44,"white",0.64)]),
 ("S6","bills","eq=brightness=-0.05:saturation=1.05,drawbox=x=0:y=0:w=1920:h=1080:color=black@0.45:t=fill,fade=t=in:st=0:d=0.25:color=white",[
    pop("Message me your niche TODAY",0.3,68,"white",0.30),
    pop("Free sample ideas within 24 hours",2.4,44,"white",0.66),
    pop("ORDER NOW",4.2,96,GREEN,0.47)]),
]
TRANS = ["circleopen","fadewhite","wipetr","hlslice","smoothleft","radial","circleclose"]

GAP = 0.5
XFADE = 0.3
lens = [round(VO[s]+GAP, 3) for s,*_ in S]
vstarts = [round(sum(lens[:i]) - i*XFADE, 3) for i in range(len(S))]
TOTAL = round(sum(lens) - (len(S)-1)*XFADE, 3)
RATE = int(5200/TOTAL)   # $-counter ticks up to ~$5,200 by the end
print("plan:", list(zip([s[0] for s in S], vstarts, lens)), "TOTAL", TOTAL)

ins, fl = [], []
START = {"S2": 4.0, "S5": 26.0}   # skip dark/blury clip intros; S5 uses a different sunset window
for i,(sid,clip,vfx,texts) in enumerate(S):
    ins += ["-stream_loop","-1","-i",f"clips/{clip}.mp4"]
    trims = f"trim=start={START[sid]},setpts=PTS-STARTPTS," if sid in START else ""
    v = (f"[{i}:v]fps=30,setsar=1,{trims}{vfx},scale=1920:1080:force_original_aspect_ratio=increase,"
         f"crop=1920:1080,format=yuv420p,trim=duration={lens[i]},setpts=PTS-STARTPTS")
    v += "".join(texts)
    fl.append(v+f"[s{i}]")

# ---- SFX synth: coin/ding/whoosh built from sine+decay math, nothing downloaded ----
def gen(name, expr, d, af=None):
    wav = f"sfx/{name}.wav"
    cmd = ["ffmpeg","-y","-v","error","-f","lavfi","-i",f"aevalsrc={expr}:d={d}","-ar","48000","-c:a","pcm_s16le"]
    if af: cmd += ["-af",af]
    cmd.append(wav)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print("SFX FAIL", name, r.stderr[-400:]); sys.exit(1)
    return wav
os.makedirs("sfx", exist_ok=True)
COIN  = gen("coin",  r"0.22*sin(2*PI*1320*t)*between(t\,0\,0.12)+0.2*sin(2*PI*1760*t)*between(t\,0.12\,0.24)+0.18*sin(2*PI*2640*t)*between(t\,0.24\,0.4)", 0.4)
DING  = gen("ding",  r"0.32*sin(2*PI*1318*t)*exp(-7*t)+0.18*sin(2*PI*2637*t)*exp(-9*t)", 0.55)
BIG   = gen("big",   r"0.38*(sin(2*PI*880*t)+0.5*sin(2*PI*1320*t))*exp(-3.5*t)", 1.0)
BLIP  = gen("blip",  r"0.28*sin(2*PI*880*t)*between(t\,0\,0.13)", 0.15)
WHOOSH= gen("whoosh",r"(random(0)-0.5)*0.75*pow(sin(PI*t/0.5)\,2)", 0.5, af="lowpass=f=900")
STAR  = gen("star",  r"0.25*sin(2*PI*1568*t)*exp(-6*t)+0.2*sin(2*PI*2093*t)*exp(-8*t)+0.15*sin(2*PI*3136*t)*exp(-10*t)", 0.6)

events = []
def E(t, wav, g=1.0): events.append((round(max(0.0,t),3), wav, g))
E(vstarts[0]+0.2, STAR); E(vstarts[0]+1.2, STAR, 0.9); E(vstarts[0]+2.2, STAR, 0.9); E(vstarts[0]+3.2, STAR, 0.9)
E(vstarts[1]+0.3, DING); E(vstarts[1]+2.6, BLIP)
E(vstarts[2]+0.3, COIN); E(vstarts[2]+2.0, BLIP)
E(vstarts[3]+0.5, DING); E(vstarts[3]+4.5, BLIP)
for o in (1.0,4.5,8.0): E(vstarts[4]+o, DING, 0.9)
E(vstarts[5]+0.5, COIN); E(vstarts[5]+3.2, COIN); E(vstarts[6]+0.5, BLIP)
E(vstarts[7]+0.35, DING); E(vstarts[7]+4.2, BIG, 1.3); E(TOTAL-2.6, BLIP)
acc = lens[0]
for i in range(1,len(S)):
    E(acc - XFADE - 0.12, WHOOSH, 0.7); acc = round(acc + lens[i] - XFADE, 3)

# ---- audio: bgm + vo + sfx ----
ins += ["-stream_loop","-1","-i","bgm.mp3"]
bgm_idx = len(S)
a = [f"[{bgm_idx}:a]atrim=0:{TOTAL},asetpts=PTS-STARTPTS,volume=0.17,afade=t=in:d=0.8,afade=t=out:st={TOTAL-1.5}:d=1.4[bgm]"]
mix = ["bgm"]
for i in range(len(S)):
    ins += ["-i",f"vo/{S[i][0]}.mp3"]
    vi = bgm_idx + 1 + i
    dly = int((vstarts[i]+0.25)*1000)
    a.append(f"[{vi}:a]aresample=48000,adelay={dly}|{dly}[v{i}]")
    mix.append(f"v{i}")
base = bgm_idx + 1 + len(S)
for j,(t,wav,g) in enumerate(events):
    ins += ["-i",wav]
    dly = int(t*1000)
    a.append(f"[{base+j}:a]aresample=48000,volume={g},adelay={dly}|{dly}[fx{j}]")
    mix.append(f"fx{j}")
a.append("".join(f"[{m}]" for m in mix)+f"amix=inputs={len(mix)}:normalize=0,loudnorm=I=-16:TP=-1.5,aformat=sample_rates=48000:channel_layouts=stereo[aout]")

# ---- xfade chain ----
prev = "s0"; acc = lens[0]
for i in range(1, len(S)):
    off = round(acc - XFADE, 3)
    fl.append(f"[{prev}][s{i}]xfade=transition={TRANS[i-1]}:duration={XFADE}:offset={off}[x{i}]")
    prev = f"x{i}"; acc = round(acc + lens[i] - XFADE, 3)

# ---- global grade + letterbox + HUD ----
grade = (rf"curves=all='0/0.02 0.25/0.19 0.5/0.52 0.75/0.83 1/0.98',"
         rf"eq=contrast=1.05:saturation=1.13:gamma=0.98,"
         rf"colorbalance=bs=0.09:rs=0.02:rh=0.05:gh=0.015:bh=-0.06,"
         rf"vignette=angle=PI/4.6,noise=alls=5:allf=t+u")
bars = (rf"drawbox=x=0:y=0:w=iw:h=100:color=black:t=fill,"
        rf"drawbox=x=0:y=ih-100:w=iw:h=100:color=black:t=fill")
hud = (
 rf"drawtext=fontfile={FONT}:text='LVL 7 ▸ FACELESS CHANNEL TYCOON':fontcolor=white@0.9:fontsize=30:x=42:y=36,"
 rf"drawtext=fontfile={FONT}:text='BANK $%{{eif\:t*{RATE}\:d}}':fontcolor={GREEN}:fontsize='36*(1+0.06*sin(6*t))':x=w-text_w-42:y=30,"
 rf"drawbox=x=42:y=76:w=420:h=9:color=white@0.28:t=fill,"
 + ",".join(rf"drawbox=x={42+84*k}:y=76:w=84:h=9:color={GREEN}:t=fill:enable='gte(t\,{TOTAL*(k+1)/5.0-0.7})'" for k in range(5)) + ","
 rf"drawtext=fontfile={FONT}:text='XP':fontcolor=white@0.9:fontsize=19:x=472:y=71,"
 rf"drawtext=fontfile={FONT}:text='PRESS START ▸':fontcolor=white:fontsize='40*(1+0.1*exp(-7*max(0\,t-{TOTAL-2.6})))':x=(w-text_w)/2:y=h-170:"
 rf"alpha='if(between(t\,{TOTAL-2.6}\,{TOTAL})\,if(gt(mod(t\,0.8)\,0.4)\,1\,0.08)\,0)':box=1:boxcolor=black@0.4:boxborderw=18"
)
fl.append(f"[{prev}]{grade},{bars}[vb]")
fl.append(f"[vb]{hud},format=yuv420p[vout]")

cmd = (["ffmpeg","-y","-v","error","-stats_period","30"] + ins + ["-filter_complex",";".join(fl+a),
       "-map","[vout]","-map","[aout]","-c:v","libx264","-crf","21","-preset","medium",
       "-c:a","aac","-b:a","192k","-movflags","+faststart", "promo_final.mp4"])
open("cmd.sh","w").write("#!/bin/sh\ncd \"$(dirname \"$0\")\"\n" + " \\\n ".join(cmd) + "\n")
os.chmod("cmd.sh", 0o755)
r = subprocess.run(cmd, capture_output=True, text=True)
print(r.stderr[-2000:] if r.returncode else "ENCODE-OK")
sys.exit(r.returncode)

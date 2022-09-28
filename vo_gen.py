#!/usr/bin/env python3
"""Per-scene voiceover: script.txt lines "SCENE_ID|narration" -> vo/<SCENE_ID>.mp3.

edge-tts (free Microsoft neural voices, local CLI, no API key). Long narration is
synthesized per sentence and concatenated - edge-tts truncates very long text.
Each sentence retries up to 4x and rejects clips under 0.9 s (flaky synth).
"""
import subprocess, re, os, sys, shutil

D = os.environ.get("PROMO_DIR") or os.path.dirname(os.path.abspath(__file__))
os.chdir(D)
E = os.environ.get("EDGE_TTS") or shutil.which("edge-tts")
if not E:
    sys.exit("edge-tts not found - pip install edge-tts (or set EDGE_TTS=/path/to/edge-tts)")

VOICE = os.environ.get("VO_VOICE", "en-US-AndrewMultilingualNeural")
RATE  = os.environ.get("VO_RATE", "+16%")
PITCH = os.environ.get("VO_PITCH", "+6Hz")

def dur(f):
    out = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)

os.makedirs("vo", exist_ok=True)
for line in open("script.txt"):
    line = line.rstrip("\n")
    if "|" not in line:
        continue
    s, txt = line.split("|", 1)
    sents = [x.strip() for x in re.split(r"(?<=[.?])\s+", txt) if x.strip()]
    parts, lst = [], []
    for i, sen in enumerate(sents):
        p = f"vo/{s}_p{i}.mp3"
        for a in range(4):
            subprocess.run([E,"--voice",VOICE,"--rate",RATE,"--pitch",PITCH,"--text",sen,"--write-media",p],
                           capture_output=True, text=True)
            d = dur(p)
            if d > 0.9:
                break
        if d <= 0.9:
            print(f"FAIL {s} p{i}: {d}", sen[:40]); sys.exit(1)
        parts.append(p); lst.append(round(d,2))
    if len(parts) == 1:
        subprocess.run(["cp", parts[0], f"vo/{s}.mp3"])
    else:
        # concat demuxer resolves list paths relative to the list file - must be absolute
        open(f"vo/{s}_list.txt","w").write("\n".join(f"file '{os.path.abspath(p)}'" for p in parts))
        r = subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",
                            f"vo/{s}_list.txt","-c","copy",f"vo/{s}.mp3"], capture_output=True, text=True)
        if r.returncode:
            print("CONCAT FAIL", s, r.stderr[-200:]); sys.exit(1)
    print(s, dur(f"vo/{s}.mp3"), lst)
print("VO-DONE")

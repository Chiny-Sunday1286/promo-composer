# promo-composer

Turn a text script into a narrated 1080p promo video — one ffmpeg `filter_complex`
graph, rendered in a single pass, no NLE and no keyframes.

[![CI](https://github.com/Chiny-Sunday1286/promo-composer/actions/workflows/ci.yml/badge.svg)](https://github.com/Chiny-Sunday1286/promo-composer/actions/workflows/ci.yml)

[▶ demo.mp4](demo.mp4) — finished 1080p render of exactly this script

## How it works

1. `script.txt` — one line per scene: `SCENE_ID|narration`.
2. `vo_gen.py` — synthesizes each scene's voiceover with
   [edge-tts](https://github.com/rany2/edge-tts) (free neural voices, no API key),
   per sentence with concat + retry, because long text gets truncated.
3. `composer.py` — `ffprobe`s every VO clip, so **every scene length is derived
   from the actual narration** (never hardcoded). From those durations it emits:

   - scene chains: looped stock clips → per-scene grade → handheld-crop shake →
     pop-in animated text (alpha ramp + font-size overshoot + slide ease, all
     per-frame drawtext expressions) → 0.3 s `xfade` transitions
   - an SFX bank (coin / ding / whoosh / star) **synthesized from sine + decay
     math via `aevalsrc`** — nothing downloaded, nothing licensed
   - an arcade HUD: `$`-counter that ticks with video time, XP bar that fills on
     scene boundaries, blinking `PRESS START` outro
   - global film grade (curves + vignette + grain), letterbox, and a
     bgm+VO+SFX mix loudness-normalized to −16 LUFS
   - the exact ffmpeg command to `cmd.sh` — every build is reproducible and
     diffable byte-for-byte

## Quickstart

```
pip install edge-tts          # plus ffmpeg 7+ on PATH
# drop clips as clips/<name>.mp4 (names referenced in scenes.json)
# drop a music bed as bgm.mp3
./vo_gen.py                   # -> vo/<scene>.mp3
./composer.py                 # -> promo_final.mp4 + cmd.sh  (~2 min audio, ~15 min video @ preset medium)
```

Working dir is the repo dir (or set `PROMO_DIR=...`); font overridable with
`FONT=`, voice/rate/pitch with `VO_VOICE` / `VO_RATE` / `VO_PITCH`.

The cut itself lives in `scenes.json` — clips, grades, animated texts, transitions,
HUD title. Edit that and re-run to re-cut; no Python knowledge required.

## Assets

Stock clips and music aren't committed (license sizes) — `sources.json` lists
where the demo's footage came from; `demo.mp4` is a finished render of exactly
this script (`demo_cmd.sh` is its recorded command).

## QC

Frame-strip the result before shipping:
`ffmpeg -i promo_final.mp4 -vf "select=not(mod(n\,300)),tile=6x2" -fps_mode vfr strip.jpg`

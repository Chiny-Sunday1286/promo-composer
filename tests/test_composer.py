"""Pure-function tests: no ffmpeg, no assets needed."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from composer import pop, plan, load_scenes  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def test_plan_offsets_subtract_xfade():
    lens = [4.244, 5.684, 4.604]
    vstarts, total = plan(lens, 0.3)
    assert vstarts[0] == 0.0
    assert vstarts[1] == round(4.244 - 0.3, 3)
    assert vstarts[2] == round(4.244 + 5.684 - 2 * 0.3, 3)
    assert total == round(sum(lens) - 2 * 0.3, 3)

def test_pop_builds_full_animated_drawtext():
    s = pop("HI", 1.2, 38, "white", 0.36)
    assert "drawtext" in s and "text='HI'" in s
    assert "alpha='if(lt(t\\,1.2)\\,0\\,min(1\\,(t-1.2)/0.18))'" in s
    assert "exp(-7*max(0\\,t-1.2))" in s           # size overshoot
    assert "+36*exp(-9*max(0\\,t-1.2))" in s       # slide-down ease

def test_pop_hold_adds_fadeout_window():
    s = pop("BYE", 2.0, 44, "white", 0.5, hold=2.4)
    assert "if(lt(t\\,4.4)\\,min(1\\,(t-2.0)/0.18)\\,max(0\\,1-(t-4.4)/0.3))" in s

def test_scenes_json_contract():
    S, START, cfg = load_scenes(os.path.join(ROOT, "scenes.json"))
    vos = [s[0] for s in S]
    assert len(S) == len(set(vos)) == 8
    assert set(START) <= set(vos)
    assert len(cfg["transitions"]) == len(S) - 1
    for _vo, _clip, vfx, texts in S:
        assert vfx and all("drawtext" in t for t in texts)
    assert "$green" not in "".join(s[2] + "".join(s[3]) for s in S)  # tokens resolved

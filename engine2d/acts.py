"""acts.py - what somebody does. act(verb, t, d, k, w) for people -> pose, look, moves; beast_act for creatures. t: time in the shot, d: its length, k: the moment it happens."""
from ink import *
VERBS = {
    "stand": "stand wait stay is are be watch", "walk": "walk go move come arrive enter approach follow wander travel", "leave": "leave exit walk_away go_away", "run": "run chase race rush hurry escape flee run_away sprint", "sneak": "sneak tiptoe creep crawl", "jump": "jump leap hop bounce", "fall": "fall drop slip tumble",
    "sit": "sit rest", "sleep": "sleep nap lie faint die dead lie_down asleep", "wake": "wake wake_up get_up", "wave": "wave greet hello", "point": "point show_way accuse", "hold": "hold show carry_small lift raise present find", "carry": "carry", "take": "take grab pick pick_up steal catch reach touch", "give": "give hand offer pay buy sell trade",
    "throw": "throw toss launch shoot fire", "eat": "eat bite taste chew swallow", "drink": "drink sip", "read": "read look_at study write draw", "knock": "knock ring", "open": "open unlock", "press": "press push_button pull_lever switch turn_on use", "push": "push close shut block", "pull": "pull drag tug", "climb": "climb", "hide": "hide duck", "cry": "cry weep sob", "laugh": "laugh giggle joke",
    "scream": "scream shout yell panic roar", "think": "think wonder plan guess remember", "dance": "dance party sing", "hit": "hit fight attack punch kick smash break slap cut", "hug": "hug kiss love comfort", "beg": "beg kneel pray plead", "lookup": "look_up", "lookdown": "look_down", "around": "look_around search look turn", "shake": "shake tremble shiver fear", "shrug": "shrug", "cheer": "cheer celebrate win", "phone": "phone call", "shh": "shh whisper quiet hush", "swim": "swim dive float", "fly": "fly hover", "cook": "cook stir mix clean dig work build fix", "ride": "ride drive", "talk": "talk say speak ask answer tell explain promise lie_to", "smile": "smile grin", "nod": "nod agree", "no": "refuse shake_head disagree"}
WORD = {w: k for k, ws in VERBS.items() for w in ws.split()}
def verb(q):
    q = re_(q); 
    if q in WORD: return WORD[q]
    for w in q.split("_"):
        for z in (w, w.rstrip("s"), w[:-3] if w.endswith("ing") else w, w[:-3] + "e" if w.endswith("ing") else w, w[:-4] if w.endswith("ing") and len(w) > 5 and w[-4] == w[-5] else w, w[:-2] if w.endswith("ed") else w, w[:-1] if w.endswith("ed") else w):
            if z in WORD: return WORD[z]
    return "stand"
def re_(q): return "_".join("".join(ch if ch.isalpha() else " " for ch in str(q or "").lower()).split())
MOODS = {"happy": "happy glad joy smile smiling proud excited love cheerful friendly", "sad": "sad cry crying sorry lonely hurt disappointed", "angry": "angry mad furious annoyed rage", "scared": "scared afraid fear terrified nervous worried panic", "shock": "shock shocked surprised surprise amazed confused", "smug": "smug sly bored cool sneaky suspicious evil mean", "grit": "determined brave serious focused grit pain", "calm": "calm normal neutral quiet sleepy tired thinking curious none"}
MW = {w: k for k, ws in MOODS.items() for w in ws.split()}
def mood(q, d="calm"): return next((MW[w] for w in re_(q).split("_") if w in MW), d)
def osc(t, f, p=0.0): return math.sin(t * f * 2 * PI + p)
def hit_(t, k, w=.16): return math.exp(-((t - k) / w) ** 2)
def act(v, t, d, k, h, flip=False, has=None, talk=0.0):
    """-> dict: p pose, look, dx, dy (in body heights, to where the person looks), spin, item: None | 'hand' | 'both' | 'up' | 'fly'"""
    r = {"p": breathe(t), "look": {}, "dx": 0.0, "dy": 0.0, "spin": 0.0, "item": "hand" if has else None, "ground": True}; g = lambda **q: r.update(q); u = ss((t - k + .10) / .22); hold = dict(ra=(1.15, .55)) if has else {}
    if v == "stand": g(p=breathe(t, 0, **hold))
    elif v in ("talk", "smile"): q = osc(t, .9); g(p=breathe(t, 0, ra=(.75 + .25 * q, .9 - .3 * q), la=(-.30 - .1 * q, .5), tilt=.03 * osc(t, 1.3)))
    elif v == "nod": g(p=breathe(t, 0, tilt=.10 * max(0, osc(t, 2.2)), **hold))
    elif v == "no": g(p=breathe(t, 0, **hold), look={"turn": .7 * osc(t, 1.8)})
    elif v == "walk": g(p=walk(t * 1.9, **hold), dx=-1.0)
    elif v == "leave": g(p=walk(t * 1.9, **hold), dx=1.0)
    elif v == "run": g(p=run(t * 2.7), look={"wind": 1.0}, dx=0.0)
    elif v == "sneak": g(p=walk(t * 1.15, .26, .11, .2, lean=.24, tilt=-.10, la=(-.7, -1.7), ra=(.9, 1.5)), dx=-.55)
    elif v == "jump": q = clamp((t - k + .28) / .56); up = 4 * q * (1 - q); g(p=lerp(pose(y=.10, lean=.18, la=(-.8, .4), ra=(-.5, .4)), pose(la=(-2.5, .2), ra=(2.5, .2), lf=(-.14, -.12), rf=(.16, -.10), lt=.4, rt=.2), ss(up * 2)), dy=-.62 * up)
    elif v == "fall": g(p=flail(t), spin=t * 1.6, dy=-.30 + .06 * osc(t, 1.1), ground=False, look={"wind": 1.4})
    elif v == "sit": g(p=pose(y=.19, lean=-.04, lf=(.20, 0), rf=(.27, 0), la=(.35, .5), ra=(.5, .5) if not has else (.8, .8), tilt=.02 * osc(t, .5)), sit=1)
    elif v == "sleep": g(p=pose(la=(.1, .1), ra=(.15, .2), lf=(-.03, 0), rf=(.03, 0), y=.004 * osc(t, .4)), spin=-1.50, dy=.43, dx=.0, look={"open": .02, "mouth": "o" if osc(t, .4) > 0 else "smile"}, ground=False, lie=1)
    elif v == "wake": g(p=lerp(pose(la=(.1, .1), ra=(.15, .2)), pose(y=.20, lf=(.30, 0), rf=(.36, 0), la=(-.7, .6), ra=(.8, .6)), u), spin=-1.50 * (1 - u), dy=.43 * (1 - u), look={"open": .02} if u < .4 else {}, ground=u > .6, lie=1 - u)
    elif v == "wave": g(p=breathe(t, 0, ra=(2.75 + .22 * osc(t, 2.6), .2)))
    elif v == "point": g(p=breathe(t, 0, ra=(lerp(.3, 1.50, u) + .02 * osc(t, 6) * u, .04), lean=.05 * u), look={"lx": .6})
    elif v == "hold": g(p=breathe(t, 0, ra=(lerp(.4, 1.55, u), lerp(.8, .45, u)), la=(-.25, .5)), look={"lx": .7, "ly": .1})
    elif v == "carry": g(p=walk(t * 1.6, la=(-2.75, .25), ra=(2.75, -.25)) if d > 9 else breathe(t, 0, la=(-2.75, .25), ra=(2.75, -.25)), item="up" if has else None)
    elif v == "take": q = hit_(t, k, .30); g(p=breathe(t, 0, ra=(lerp(.5, 1.45, max(q, .55 * (t > k))), .2 + .5 * (t > k)), lean=.20 * q), item="hand" if has and t > k else None)
    elif v == "give": q = ss((t - k + .25) / .25); g(p=breathe(t, 0, ra=(lerp(.7, 1.50, q), lerp(1.0, .06, q)), lean=.10 * q))
    elif v == "throw": q = clamp((t - k + .30) / .30); z = clamp((t - k) / .14); g(p=lerp(lerp(pose(), pose(ra=(-2.6, -.5), la=(.9, .3), lean=-.22, lf=(-.12, 0), rf=(.12, 0)), ss(q)), pose(ra=(1.5, .1), la=(-.8, .4), lean=.30, lf=(-.12, 0), rf=(.16, 0)), ss(z)), item=("hand" if t < k else "fly") if has else None)
    elif v in ("eat", "drink"): q = .5 + .5 * osc(t, 1.5 if v == "eat" else .5); g(p=breathe(t, 0, ra=(.95 + .25 * q, 1.75 + .35 * q), tilt=(-.02 - .12 * q) if v == "drink" else .05 * q), look={"talk": .7 * (1 - q) if v == "eat" else 0})
    elif v == "read": g(p=breathe(t, 0, la=(.55, 1.15), ra=(.75, 1.05), tilt=.10), look={"ly": .8, "lx": .4}, item="both" if has else None)
    elif v == "knock": q = max(0, math.sin((t - .05) * 4 * 2 * PI)) if t < 1.0 else 0; g(p=breathe(t, 0, ra=(1.42 + .28 * q, .16), lean=.05))
    elif v in ("open", "press"): q = ss((t - k + .22) / .20); g(p=breathe(t, 0, ra=(lerp(.5, 1.35 if v == "open" else 1.05, q), lerp(.7, .15, q)), lean=.12 * q))
    elif v == "push": g(p=pose(lean=.34 + .02 * osc(t, 3), la=(1.30, .10), ra=(1.45, .06), lf=(-.24, 0), rf=(.02, 0), tilt=.05))
    elif v == "pull": g(p=pose(lean=-.30 + .05 * osc(t, 2), la=(1.35, .10), ra=(1.5, .06), lf=(.16, 0), rf=(.26, 0)))
    elif v == "climb": q = osc(t, 1.4); g(p=pose(la=(-.045, -.62 - .08 * q, 1), ra=(.10, -.62 + .08 * q, -1), lf=(-.05, -.06 - .08 * q), rf=(.07, -.06 + .08 * q)), dy=-.22 * t, look={"ly": -.8})
    elif v == "hide": g(p=pose(y=.20, lean=.22, la=(.5, 1.9), ra=(.7, 1.9), lf=(-.08, 0), rf=(.12, 0), x=.006 * osc(t, 9)), look={"lx": .8, "ly": -.3})
    elif v == "cry": g(p=breathe(t, 0, la=(.30, 2.35), ra=(.45, 2.30), tilt=.14 + .02 * osc(t, 4), lean=.08), look={"mood": "sad", "tear": (t * 1.3) % 1, "mouth": "frown"}, item=None)
    elif v == "laugh": q = osc(t, 4); g(p=breathe(t, 0, la=(-.5, 1.3), ra=(.6, 1.2), tilt=-.16 + .05 * q, lean=-.08 + .02 * q, y=.008 * q), look={"mood": "happy", "talk": .55 + .35 * q})
    elif v == "scream": g(p=pose(la=(-.55, -2.2), ra=(.55, 2.2), x=.006 * osc(t, 11), tilt=-.05), look={"mood": "shock", "talk": .85 + .15 * osc(t, 9)}, item=None)
    elif v == "think": g(p=breathe(t, 0, ra=(.70, 1.95), la=(.35, 1.0), tilt=-.10 + .03 * osc(t, .5)), look={"ly": -.8, "lx": .5}, mark="?", item=None)
    elif v == "dance": q = osc(t, 1.7); g(p=pose(la=(-1.9 - .6 * q, .5), ra=(1.9 - .6 * q, -.5), lean=.10 * q, tilt=-.10 * q, y=.02 * abs(q), lf=(-.09, -.05 * max(0, q)), rf=(.09, -.05 * max(0, -q))), look={"mood": "happy"})
    elif v == "hit": q = clamp((t - k + .26) / .26); z = clamp((t - k) / .10); b = 1 - clamp((t - k - .22) / .25) if t > k + .22 else 1; g(p=lerp(lerp(pose(), pose(ra=(-2.4, -.6), la=(.8, .9), lean=-.20, lf=(-.10, 0), rf=(.12, 0)), ss(q) * b), pose(ra=(1.45, .05), la=(-.9, .9), lean=.32, lf=(-.18, 0), rf=(.20, 0)), ss(z) * b), dx=.18 * ss(z) * b, look={"mood": "angry", "mouth": "grit"})
    elif v == "hug": g(p=breathe(t, 0, la=(1.25, .5), ra=(1.45, .45), lean=.12, tilt=.10), look={"open": .02 if osc(t, .2) > -.9 else 1, "mouth": "smile"}, near=1, item=None)
    elif v == "beg": g(p=pose(y=.17, lean=.06, lf=(-.20, 0), rf=(.14, 0), la=(.85, 1.35 + .1 * osc(t, 3)), ra=(.95, 1.30 + .1 * osc(t, 3)), tilt=-.12), look={"ly": -.8}, item=None)
    elif v == "lookup": g(p=breathe(t, 0, tilt=-.24, lean=-.04, **hold), look={"ly": -1, "lx": .3})
    elif v == "lookdown": g(p=breathe(t, 0, tilt=.18, lean=.06, **hold), look={"ly": 1, "lx": .4})
    elif v == "around": q = osc(t, .55); g(p=breathe(t, 0, tilt=.04 * q, **hold), look={"turn": .85 * (1 if q > 0 else -1) * min(1, abs(q) * 4), "lx": .7 * q})
    elif v == "shake": g(p=pose(x=.008 * osc(t, 10), la=(.35, 1.9), ra=(.5, 1.9), y=.03, lean=.04), look={"sweat": (t * .9) % 1}, item=None)
    elif v == "shrug": q = ss((t - k + .2) / .2); g(p=breathe(t, 0, la=(lerp(-.1, -.85, q), lerp(.2, -1.0, q)), ra=(lerp(.1, .85, q), lerp(.2, 1.0, q)), tilt=.12 * q))
    elif v == "cheer": q = abs(osc(t, 1.4)); g(p=pose(la=(-2.6 - .1 * q, .2), ra=(2.6 + .1 * q, -.2), lf=(-.07, -.03 * q), rf=(.07, -.03 * q)), dy=-.12 * q, look={"mood": "happy", "mouth": "grin"})
    elif v == "phone": g(p=breathe(t, 0, ra=(.92, 2.35), tilt=.08), item="ear")
    elif v == "shh": g(p=breathe(t, 0, ra=(.88, 2.12), la=(-.2, .4), lean=.06), look={"mouth": "o"}, item=None)
    elif v == "swim": q = osc(t, 1.1); g(p=pose(la=(-2.7 + .8 * q, .3), ra=(2.7 - .8 * q, .3), lf=(-.05, .02 + .05 * q), rf=(.05, .02 - .05 * q)), spin=1.15, dy=-.35 + .04 * osc(t, .7), ground=False, look={"mouth": "puff"})
    elif v == "fly": q = osc(t, .7); g(p=pose(la=(-1.7, .1), ra=(1.7, .1), lf=(-.05, .02), rf=(.05, .02), lean=.10 * q), spin=.9, dy=-.55 + .07 * q, ground=False, look={"wind": 1.2})
    elif v == "cook": q = t * 5; g(p=breathe(t, 0, ra=(1.05 + .16 * math.cos(q), .70 + .16 * math.sin(q)), la=(.5, .8), lean=.08), look={"ly": .7, "lx": .5})
    elif v == "ride": g(p=pose(y=.19, lean=.08 + .02 * osc(t, 2), lf=(.18, .02), rf=(.26, .02), la=(.9, .4), ra=(1.05, .35)), look={"wind": 1.0}, sit=1)
    if talk > 0: r["look"]["talk"] = max(talk, r["look"].get("talk", 0) * .5)
    return r
def beast_act(v, t, d, k, m, talk=0.0):
    """-> go, ph, op, up, mood, dx, dy, a, spin for creatures and living things"""
    r = dict(go=0.0, ph=0.0, op=0.0, up=0.15, mood=m, dx=0.0, dy=0.0, a=0.0, spin=0.0); q = lambda f: .5 + .5 * osc(t, f); g = lambda **z: r.update(z)
    if v in ("walk", "sneak"): g(go=1.0, ph=t * (1.6 if v == "walk" else .9), dx=-.8 if v == "walk" else -.45)
    elif v == "leave": g(go=1.0, ph=t * 1.6, dx=.8)
    elif v == "run": g(go=1.0, ph=t * 2.6, up=.9, op=.55 + .25 * osc(t, 3), mood="angry" if m == "calm" else m)
    elif v == "jump": z = clamp((t - k + .3) / .6); g(dy=-.7 * 4 * z * (1 - z), up=.9)
    elif v == "fall": g(spin=t * 2, dy=-.3, up=1.0, op=.6)
    elif v in ("sleep",): g(mood="sleep", dy=0.0)
    elif v == "wake": g(mood="sleep" if t < k else "shock")
    elif v in ("scream",): g(op=.75 + .25 * osc(t, 8), up=.95, mood="angry" if m in ("calm", "smug") else m, dx=.01 * osc(t, 11))
    elif v == "hit": z = hit_(t, k, .16); g(op=.4 + .6 * z, up=.6 + .4 * z, dx=.35 * z, mood="angry")
    elif v in ("eat",): z = abs(osc(t, 1.6)); g(op=z, mood="hungry" if m in ("calm", "smug") else m)
    elif v == "laugh": g(op=.4 + .3 * osc(t, 4), up=.4, mood="happy", dy=-.02 * abs(osc(t, 4)))
    elif v in ("cheer", "dance", "wave"): g(up=.75 + .25 * osc(t, 2), mood="happy" if m == "calm" else m, dy=-.06 * abs(osc(t, 1.4)))
    elif v == "cry": g(mood="sad")
    elif v in ("shake", "hide"): g(mood="scared", dx=.01 * osc(t, 11), dy=.10 if v == "hide" else 0)
    elif v in ("fly", "swim"): g(dy=-.45 + .06 * osc(t, .8), go=.8, up=1.0, ph=t)
    elif v in ("take", "point", "give", "open", "press", "push", "knock"): g(up=.6 * ss((t - k + .2) / .2))
    elif v == "hug": g(up=.55, mood="happy", near=1)
    elif v == "around": g(look=(.8 * osc(t, .5), 0))
    if talk > 0: r["op"] = max(r["op"], .15 + .5 * talk)
    return r

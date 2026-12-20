"""Metadata-ranked SFX selection. Semantic labels must come from observed evidence."""
import json
import math
import re
from collections import Counter
from pathlib import Path

RULES = {
    'hard_cut': ('cinematic-hits impacts kenney-impact booms-and-bass', 'hit impact thud punch', .35),
    'flash': ('shimmers cinematic-hits', 'flash shimmer sparkle', .3),
    'fade': ('risers-and-fallers reverse-whooshes', 'soft fade fall rise', .8),
    'pan': ('whooshes swipes swishes-and-zips', 'swipe sweep whoosh', .55),
    'zoom': ('bounce-spin-zoom whooshes', 'zoom whoosh', .55),
    'rotation': ('whooshes swishes-and-zips bounce-spin-zoom', 'spin rotate swish', .65),
    'foreground_motion': ('swishes-and-zips whooshes', 'swish movement', .35),
    'text_pop': ('pops appear-and-vanish kenney-ui ui interface', 'pop click appear', .25),
    'water_pour': ('water water-mud-slime misc_foley', 'pour water liquid stream', 1.2),
    'footstep': ('footsteps foley', 'step walk foot', .3),
    'logo_reveal': ('logo-stings cinematic-hits shimmers', 'logo reveal sting', .8),
}
def tokens(value):
    return set(re.findall(r'[a-z0-9]+', str(value).lower()))

def select(report, library, min_strength=.35, min_gap=.35):
    root = Path(library).resolve()
    manifest = json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    assets = []
    for m in manifest:
        try:
            f = (root/m['file']).resolve()
            d, peak = float(m['duration']), float(m['peak'])
            if f.is_relative_to(root) and f.is_file() and .08 <= d <= 5 and .005 <= peak <= 1 and m.get('license'):
                assets.append((m, d, peak, tokens(m['file'])))
        except (KeyError, ValueError, TypeError, OSError):
            continue
    used, packs = Counter(), Counter()
    cues = []
    duration = float(report['duration'])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('Invalid report duration')
    for e in sorted(report['events'], key=lambda x: float(x['time'])):
        kind = e['type']
        t, strength = float(e['time']), float(e.get('strength', .5))
        if kind not in RULES or not math.isfinite(t) or not math.isfinite(strength) or not 0 <= t < duration or strength < min_strength:
            continue
        if cues and t-cues[-1]['time'] < min_gap:
            continue
        cats, words, target = RULES[kind]
        cats = cats.replace('misc_foley','misc foley').split() if kind != 'water_pour' else ['water','water-mud-slime','misc foley']
        wanted = tokens(words)
        strength = min(1., strength)
        target *= .75 + .5*strength
        candidates = []
        for m,d,peak,words_in_file in assets:
            cat = m.get('category')
            matches = len(wanted & words_in_file)
            if cat not in cats and not matches:
                continue
            pack = m['file'].split('/')[0]
            score = (4 - .55*cats.index(cat) if cat in cats else 0) + 1.3*min(matches,3)
            score -= 1.8*abs(math.log(d/target)) + 3*used[m['file']] + .35*packs[pack]
            if strength < .55 and words_in_file & {'heavy','strong','huge','explosion'}:
                score -= 2
            if kind == 'water_pour' and not words_in_file & {'pour','stream','liquid','water'}:
                continue
            candidates.append((score,m,d,peak,pack))
        if not candidates:
            continue
        score,m,d,peak,pack = min(candidates,key=lambda x:(-x[0],x[1]['file']))
        if score < 1:
            continue
        used[m['file']] += 1
        packs[pack] += 1
        gain = max(-36., min(-12., -27 + 7*strength - 20*math.log10(peak)))
        cues.append({'time':t,'file':m['file'],'gain_db':round(gain,1),
                     'duration':min(d,duration-t),'reason':kind+' metadata match',
                     'selection_score':round(score,3)})
        if len(cues)>=100:
            break
    return cues

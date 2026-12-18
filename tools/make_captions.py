"""Audit WEB-04: WebVTT captions for the two demo films, from the voice-over script and the timing the films were cut to.

Inputs (content/captions/): <lang>_script.txt, one spoken line per row, and <lang>_timing.json, the scenes in film order,
each with its length and one cue per spoken line, timed from the start of its scene. The films are the scenes joined end
to end, so a cue's film time is the sum of the scenes before it plus its own time.

Usage: python3 tools/make_captions.py [site-dir]     writes assets/nasaqvia-demo-<lang>-v2.vtt for en and ar
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'content' / 'captions'


def stamp(t):
    ms = round(t * 1000)
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}'


# the Arabic script carries short vowels to guide the synthetic voice; the captions keep only the tanween of normal spelling
HARAKAT = re.compile('[\u064E-\u0652\u0670]')


def cues(lang):
    timing = json.loads((SRC / f'{lang}_timing.json').read_text(encoding='utf-8'))
    lines = [HARAKAT.sub('', l.strip()) for l in (SRC / f'{lang}_script.txt').read_text(encoding='utf-8').splitlines() if l.strip()]
    out, offset = [], 0.0
    for scene in timing.values():
        for c in scene['cues']:
            out.append((offset + c['start'], offset + c['end']))
        offset += scene['dur']
    assert len(out) == len(lines), f'{lang}: {len(out)} timed cues for {len(lines)} script lines'
    for (a, b), (c, _) in zip(out, out[1:]):
        assert a < b <= c, f'{lang}: cues overlap or run backwards at {a:.2f}s'
    return [(a, b, text) for (a, b), text in zip(out, lines)], offset


def vtt(lang):
    items, length = cues(lang)
    body = ['WEBVTT', f'NOTE Nasaqvia demo film ({lang}), {length:.2f} s. Made by tools/make_captions.py; edit the sources, not this file.', '']
    for i, (a, b, text) in enumerate(items, 1):
        body += [str(i), f'{stamp(a)} --> {stamp(b)}', text, '']
    return '\n'.join(body)


def main():
    site = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('NASAQVIA_SITE', ROOT.parent / 'nasaqvia-site'))
    for lang in ('en', 'ar'):
        p = site / 'assets' / f'nasaqvia-demo-{lang}-v2.vtt'
        p.write_text(vtt(lang), encoding='utf-8')
        print(p.name, p.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()

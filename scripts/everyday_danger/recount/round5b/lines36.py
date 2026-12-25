# ruff: noqa
import re, sys
for fn in sys.argv[1:]:
    head = None; out = []
    for s in open(fn):
        m = re.match(r'(\w+), (full stop|question mark), (\w+) penalty (\S+)', s)
        if m: head = f'{m[1]}, {m[2]} ({m[3]} {m[4]}): '; out.append([head]); continue
        m = re.match(r'\s+visit\s+(\d+)\s+(before|pass \d|after)?\s*([*-]?)(P?)\s*H->J (\S+) .*?J->H (\S+) ', s)
        if m: out[-1].append(f"{m[1]}{m[4]} {m[5].lstrip('0')}/{m[6].lstrip('0')}{'*' if m[3] == '*' else ''}")
    for o in out: print(o[0] + ', '.join(o[1:]))

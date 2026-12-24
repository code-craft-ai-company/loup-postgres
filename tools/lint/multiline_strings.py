#!/usr/bin/env python3
# Reports string literals that span source lines (Loup accepts them, with the newline and blanks as part of the text).
import glob
import re
import sys

bad = 0
for p in glob.glob('source/**/*.l*',recursive=True):
    if not p.endswith(('.loup','.lphc')) or 'generated' in p: continue
    for i,l in enumerate(open(p,encoding='utf-8',errors='replace'),1):
        t=re.sub(r'\\.','',l.rstrip('\n')); q=False
        for c in t:
            if c=='"': q=not q
            elif c=='#' and not q: break
        if q: print(p, i, l.strip()[:120]); bad = 1

sys.exit(bad)

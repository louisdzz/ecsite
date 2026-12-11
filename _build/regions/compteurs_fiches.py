#!/usr/bin/env python3
"""Met à jour, dans les fiches f/*.html et les pages du site, le nombre de cabinets par région
(« Voir les N cabinets de gestion de patrimoine en <région> », liens /regions/<slug> avec compteur).
Source : _build/regions/index.json, écrit par gen.py. Lancé par _build/auto/integre.py."""
import json, os, re, glob
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
R = json.load(open('_build/regions/index.json', encoding='utf-8'))
PAR_NOM = {v['nom']: v['n'] for v in R.values()}
pat = re.compile(r'Voir les \d+ cabinets de gestion de patrimoine (en|dans le|dans les) ([^<→]+?) →')
def rep(m):
    n = PAR_NOM.get(m.group(2).strip())
    return 'Voir les %d cabinets de gestion de patrimoine %s %s →' % (n, m.group(1), m.group(2)) if n else m.group(0)
slots = re.compile(r'(<a href="/regions/([a-z\-]+)">[^<]*<span>)\d+(</span>)')
def rep2(m):
    r = R.get(m.group(2))
    return '%s%d%s' % (m.group(1), r['n'], m.group(3)) if r else m.group(0)
nf = 0
for f in glob.glob('f/*.html') + glob.glob('*.html'):
    t = open(f, encoding='utf-8').read()
    if 'cabinets de gestion de patrimoine' not in t and '/regions/' not in t:
        continue
    u = slots.sub(rep2, pat.sub(rep, t))
    if u != t:
        open(f, 'w', encoding='utf-8').write(u); nf += 1
print('compteurs régionaux mis à jour dans %d pages' % nf)

#!/usr/bin/env python3
"""Recalcule depuis data.json les compteurs et les listes de ecosysteme-ligues.html (page /ligues).
La page était une copie figée (4 238 institutions, 3 069 CGP) ; elle suit désormais le répertoire.
Lancé par _build/auto/integre.py à chaque intégration de fiches."""
import json, os, re, html, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'ecosysteme-ligues.html')
D = json.load(open(os.path.join(ROOT, 'assets/ecosysteme/maison/data.json'), encoding='utf-8'))
H = D['houses']
GROUPES = {'conseil-ma': {'banques-affaires', 'boutiques-ma'}}
def key(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().casefold()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()
def fr(n):
    return '{:,}'.format(n).replace(',', '&nbsp;')
t = open(P, encoding='utf-8').read()
def sec(m):
    cid, s = m.group(1), m.group(0)
    cats = GROUPES.get(cid, {cid})
    rows = sorted({h['slug']: h['name'] for h in H if cats & set(h['categories'])}.items(), key=lambda x: key(x[1]))
    if not rows:
        return s
    ul = '<ul class="firms">%s</ul>' % ''.join('<li><a href="/f/%s">%s</a></li>' % (sl, html.escape(n, quote=False)) for sl, n in rows)
    s = re.sub(r'<ul class="firms">.*?</ul>', lambda _: ul, s, count=1, flags=re.S)
    return re.sub(r'(class="count"><b>)\d+(</b>)', r'\g<1>%d\2' % len(rows), s, count=1)
t = re.sub(r'<section class="cat" id="([^"]+)">.*?</section>', sec, t, flags=re.S)
R = json.load(open(os.path.join(ROOT, '_build/regions/index.json'), encoding='utf-8'))
for slug, r in R.items():
    t = re.sub(r'(<a href="/regions/%s">[^<]*<span>)\d+(</span>)' % re.escape(slug), r'\g<1>%d\2' % r['n'], t)
tot = len(H)
ncgp = sum(1 for h in H if 'cgp' in h['categories'])
ncat = len({c for h in H for c in h['categories']})
t = re.sub(r'L’Annuaire de l’Exit : \d+ acteurs référencés', 'L’Annuaire de l’Exit : %d acteurs référencés' % tot, t)
t = re.sub(r'content="\d+ institutions recensées dans \d+ catégories', 'content="%d institutions recensées dans %d catégories' % (tot, ncat), t)
t = re.sub(r'(<div class="kpi"><b>)[\d&nbsp; ]+(</b><span>institutions recensées)', r'\g<1>%s\2' % fr(tot), t)
t = re.sub(r'Voir les [\d&nbsp; ]+ cabinets recensés', 'Voir les %s cabinets recensés' % fr(ncgp), t)
t = re.sub(r'parmi les \d+ recensées', 'parmi les %d recensées' % tot, t)
t = re.sub(r'Un aperçu des maisons recensées, [\d&nbsp; ]+ profils au total', 'Un aperçu des maisons recensées, %s profils au total' % fr(tot), t)
nb = lambda c: sum(1 for h in H if c in h['categories'])
t = re.sub(r'(type=boutiques#annuaire">Boutiques : )\d+', r'\g<1>%d' % nb('boutiques-ma'), t)
t = re.sub(r'(type=banques#annuaire">Banques d’affaires : )\d+', r'\g<1>%d' % nb('banques-affaires'), t)
nsec = len(re.findall(r'<section class="cat" id=', t))
t = re.sub(r'Explorer les \d+ catégories', 'Explorer les %d catégories' % nsec, t)
open(P, 'w', encoding='utf-8').write(t)
print('ligues : %d institutions · %d CGP' % (tot, ncgp))

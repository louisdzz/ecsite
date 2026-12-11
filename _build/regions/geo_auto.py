#!/usr/bin/env python3
"""Localise les cabinets CGP créés par le pipeline automatique (_build/auto/donnees, catégorie cgp)
pour les pages régionales. Sortie : _build/cgp-geo-auto.json (slug -> {nom, siren, commune, cp, dep}).
Département déduit de la commune du siège (référentiel geo.api.gouv.fr). Commune présente dans
plusieurs départements : code postal du siège lu au registre (fichier _build/regions/cp_registre.json).
Usage : python3 geo_auto.py [communes.json] [cp_registre.json]  (par défaut, les fichiers de _build/regions)"""
import json, glob, re, sys, os, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
def n(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper()
    s = re.sub(r"[^A-Z0-9]+", ' ', s).strip()
    return re.sub(r'^(SAINTE|SAINT) ', lambda m: 'STE ' if m.group(1) == 'SAINTE' else 'ST ', s)
M = {}
for c in json.load(open(sys.argv[1] if len(sys.argv) > 1 else '_build/regions/communes.json')):
    M.setdefault(n(c['nom']), set()).add((c['codeDepartement'], (c.get('codesPostaux') or [''])[0]))
_cpr = sys.argv[2] if len(sys.argv) > 2 else '_build/regions/cp_registre.json'
CPR = json.load(open(_cpr)) if os.path.exists(_cpr) else {}
idx = {}
for f in glob.glob('f/*.html'):
    t = open(f, encoding='utf-8', errors='ignore').read()
    for s in set(re.findall(r'annuaire-entreprises\.data\.gouv\.fr/entreprise/(\d{9})', t)):
        idx.setdefault(s, os.path.basename(f)[:-5])
geo = json.load(open('_build/cgp-geo.json'))
gs = {v.get('siren') for v in geo.values()}
out, manque = {}, []
for f in sorted(glob.glob('_build/auto/donnees/[0-9]*.json')):
    d = json.load(open(f))
    if d.get('categorie') != 'cgp' or d['siren'] in gs or d['siren'] not in idx or d.get('actif') is False:
        continue
    v = re.sub(r'\s+\d+(E|ER|EME)?$', '', (d.get('ville') or '').upper().strip())
    cp = CPR.get(d['siren'])
    if cp:
        dep = cp[:3] if cp[:2] in ('97', '98') else cp[:2]
    else:
        r = M.get(n(v)) or set()
        deps = {x[0] for x in r}
        if len(deps) != 1:
            manque.append(d['siren']); continue
        dep, cp = next(iter(r))
    if dep in ('2A', '2B'):
        dep = '20'                       # les pages régionales comptent la Corse en « 20 »
    if not re.fullmatch(r'\d\d|9[78]\d', dep or ''):
        manque.append(d['siren']); continue
    out[idx[d['siren']]] = {'nom': d.get('nom_usuel') or d.get('denomination'), 'siren': d['siren'],
                            'commune': v, 'cp': cp, 'dep': dep, 'etat': 'A', 'match': 'auto'}
json.dump(out, open('_build/cgp-geo-auto.json', 'w'), ensure_ascii=False, indent=0)
json.dump(manque, open('_build/regions/cp_manquants.json', 'w'))
print(len(out), 'localisés ·', len(manque), 'à lire au registre')

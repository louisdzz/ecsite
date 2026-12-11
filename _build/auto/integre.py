#!/usr/bin/env python3
"""Intègre les fiches automatiques au site : répertoire (data.json), liste statique de
annuaire.html, sitemap. Idempotent. Usage : python3 _build/auto/integre.py [version-cache]"""
import json, os, re, sys, html, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
m = json.load(open(os.path.join(ROOT, "_build/auto/manifeste.json"), encoding="utf-8"))
key = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()

# 1. Répertoire dynamique
pd = os.path.join(ROOT, "assets/ecosysteme/maison/data.json")
raw = open(pd, encoding="utf-8").read()
d = json.loads(raw)
have = {h["slug"] for h in d["houses"]}
add = [x for x in m["maisons"] if x["slug"] not in have]
for x in add:
    # L'ordre existant du répertoire est conservé : insertion avant la première maison de slug supérieur.
    i = next((k for k, h in enumerate(d["houses"]) if h["slug"] > x["slug"]), len(d["houses"]))
    d["houses"].insert(i, {"slug": x["slug"], "name": x["nom"], "categories": [x["categorie"]], "logo": False})
# Nom affiché corrigé (site officiel vérifié, sinon dénomination exacte du registre) : répercuté au répertoire.
par_slug = {h["slug"]: h for h in d["houses"]}
ren = 0
for x in m["maisons"]:
    if par_slug[x["slug"]]["name"] != x["nom"]:
        par_slug[x["slug"]]["name"] = x["nom"]; ren += 1
if add or ren:
    compact = ": " not in raw[:200]
    open(pd, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, separators=(",", ":")) if compact else json.dumps(d, ensure_ascii=False))

# 2. Liste statique (noscript) de annuaire.html
# Les rubriques d'un groupe (« Conseil M&A » : boutiques et banques d'affaires) partagent une section de la liste statique.
GROUPE = {c: g["id"] for g in d.get("categoryGroups") or [] for c in g["categoryIds"]}
pa = os.path.join(ROOT, "annuaire.html")
h = open(pa, encoding="utf-8").read()
n_static = 0
for x in m["maisons"]:
    li_ok = '<li><a href="/f/%s">%s</a></li>' % (x["slug"], html.escape(x["nom"], quote=False))
    if li_ok in h:
        continue
    h = re.sub(r'<li><a href="/f/%s">.*?</a></li>' % re.escape(x["slug"]), "", h)
    sec = re.search(r'(<section id="%s">.*?<ul>)(.*?)(</ul>)' % re.escape(GROUPE.get(x["categorie"], x["categorie"])), h, re.S)
    if not sec:
        continue  # rubrique sans section dans la liste statique (ex. immobilier-patrimonial) : la fiche reste dans data.json et le sitemap
    items = re.findall(r'<li><a href="/f/[^"]+">.*?</a></li>', sec.group(2))
    items.append('<li><a href="/f/%s">%s</a></li>' % (x["slug"], html.escape(x["nom"], quote=False)))
    items.sort(key=lambda li: key(html.unescape(re.sub(r"<[^>]+>", "", li))))
    h = h[:sec.start(2)] + "".join(items) + h[sec.end(2):]
    n_static += 1
if len(sys.argv) > 1:
    h = re.sub(r'(/assets/ecosysteme/maison/app\.js\?v=)[^"]+', r"\g<1>" + sys.argv[1], h)
    pj = os.path.join(ROOT, "assets/ecosysteme/maison/app.js")
    js = open(pj, encoding="utf-8").read()
    open(pj, "w", encoding="utf-8").write(re.sub(r"(/assets/ecosysteme/maison/data\.json\?v=)[^']+", r"\g<1>" + sys.argv[1], js))
open(pa, "w", encoding="utf-8").write(h)

# 3. Sitemap : reconstruit à partir des pages présentes (fiches publiques, retraits exclus) ; voir _build/sitemap.py
import subprocess
r = subprocess.run([sys.executable, os.path.join(ROOT, "_build", "sitemap.py")], check=True, capture_output=True, text=True)
n_map = r.stdout.strip()

# 4. Pages régionales : chaque nouveau cabinet CGP y entre au même passage (consigne du 11/12/2026,
#    elles étaient restées figées à 2 301 cabinets depuis juillet).
r = subprocess.run([sys.executable, os.path.join(ROOT, "_build", "regions", "geo_auto.py")], check=True, capture_output=True, text=True)
subprocess.run([sys.executable, os.path.join(ROOT, "_build", "regions", "gen.py")], check=True, capture_output=True, text=True, cwd=ROOT)
n_map += " · régions : " + r.stdout.strip()
subprocess.run([sys.executable, os.path.join(ROOT, "_build", "regions", "compteurs_fiches.py")], check=True, capture_output=True, text=True)
r = subprocess.run([sys.executable, os.path.join(ROOT, "_build", "compteurs_ligues.py")], check=True, capture_output=True, text=True)
n_map += " · " + r.stdout.strip()
subprocess.run([sys.executable, os.path.join(ROOT, "_build", "ligue-cgp", "gen.py")], check=True, capture_output=True, text=True, cwd=ROOT)
print("renommées %d ·" % ren, "répertoire +%d · liste statique +%d · %s" % (len(add), n_static, n_map))

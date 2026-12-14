#!/usr/bin/env python3
"""Classements, arrêté au 14 décembre 2026 (veille hebdomadaire). Ajoute à assets/annuaire/profils.js les opérations
sourcées publiées depuis le 11 novembre où un conseil suivi est nommé, passe Napta/Unit4 en réalisée (finalisation
publiée), puis régénère par le calcul les lignes concernées de assets/annuaire/classements.js (compteur = réalisations
distinctes depuis le 1er janvier 2026 ; annonces à part ; fiscalistes : practice tax ; dette : category financing).
Contrôles : avant modification, le calcul redonne les compteurs en ligne ; après, les lignes non concernées sont
identiques. Idempotent.
"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://annuaire-exit-classement-maquette.louisdeb.chatgpt.site/assets/"
PREV = "2026-11-11"; FIN = "2026-12-14"; CHK = "14 décembre 2026"
pp = os.path.join(ROOT, "assets/annuaire/profils.js"); pc = os.path.join(ROOT, "assets/annuaire/classements.js")
t = open(pp, encoding="utf-8").read(); lines = t.split("\n"); L = lines[2]
dec = json.JSONDecoder()
def load(name, s):
    i = s.index(name + "=") + len(name) + 1; v, j = dec.raw_decode(s[i:]); return v, i, i + j
houses, hi, hj = load("houses", L); people, pi, pj = load("people", L); deals, di, dj = load("deals", L)
full = lambda d: d + "-01" if len(d) == 7 else d
def calc(p, fin):
    out = []
    for d in deals:
        if not ("2026-01-01" <= full(d["date"]) <= fin): continue
        debt = d.get("category") == "financing"
        if (p["profession"] == "debt") != debt: continue
        ps = d.get("participants") or [{"pid": d.get("pid")}]
        if any(x["pid"] == p["id"] and (p["profession"] != "tax" or x.get("practice") == "tax") and (p["profession"] != "debt" or x.get("practice") == "debt") for x in ps):
            out.append(d)
    return out
c = open(pc, encoding="utf-8").read(); ei = c.index("const entries=") + len("const entries="); entries, ej = dec.raw_decode(c[ei:]); ej += ei
byid = {p["id"]: p for p in people}
before = json.loads(json.dumps(entries))
if not any(d["id"] == "eramet-ape-20261204" for d in deals):
    for e in entries:  # contrôle de cohérence sur l'état en ligne
        ds = calc(byid[e["id"]], PREV)
        assert (sum(d["state"] == "closed" for d in ds), sum(d["state"] != "closed" for d in ds)) == (e["closed"], e["announced"]), e["id"]
    print("contrôle : le calcul redonne les", len(entries), "compteurs en ligne")

MOIS = ["JANV.", "FÉVR.", "MARS", "AVR.", "MAI", "JUIN", "JUIL.", "AOÛT", "SEPT.", "OCT.", "NOV.", "DÉC."]
def label(d):
    y, m = d[:4], int(d[5:7])
    return (str(int(d[8:10])) + " " if len(d) == 10 else "") + MOIS[m - 1] + " " + y
def part(pid, house, side, src, practice=None):
    x = {"pid": pid, "house": house, "side": side, "sources": [src]}
    if practice: x["practice"] = practice
    return x
def deal(id, target, buyer, date, state, sector, kind, side, note, src, parts, **extra):
    d = {"id": id, "target": target, "buyer": buyer, "date": date, "label": label(date), "state": state, "sector": sector, "kind": kind, "side": side, "note": note, "sources": [src], "checked": CHK, "participants": parts}
    d.update(extra); return d

S = dict(
 medi="https://www.bredinprat.fr/fr/actualites/bredin-prat-conseille-koninklijke-philips-n-v-dans-le-cadre-de-lacquisition-de-medireport/",
 hgh="https://www.bredinprat.fr/fr/actualites/bredin-prat-conseille-theon-international-plc-dans-le-cadre-de-lacquisition-de-hgh-systemes-infrarouges/",
 eramet="https://www.bredinprat.fr/fr/actualites/bredin-prat-conseille-eramet-dans-le-cadre-de-linvestissement-strategique-de-letat-francais-et-de-son-augmentation-de-capital-de-500-millions-deuros/",
 stell="https://www.oaklins.com/fr/en/deals/112448/",
 sodi="https://www.siparex.com/wp-content/uploads/2026/11/Groupe-Sodikart-Communique-de-presse-Latour-Capital-Siparex-ETI.pdf",
 evx="https://www.alantra.com/ib-transaction/naxicap-partners-sell-side-and-debt-advisory-sell-side-and-debt-advisory-latour-capital/",
 implid="https://www.gide.com/en/news-insights/gide-advises-implid-on-the-acquisition-of-prieur-associes-and-extentis/",
 pearl="https://www.gide.com/en/news-insights/gide-advises-keensight-capital-on-the-lbo-of-pearl-group/",
 insmed="https://www.bredinprat.fr/fr/actualites/bredin-prat-conseille-sanofi-aux-cotes-de-cravath-swaine-moore-dans-le-cadre-de-la-signature-dun-accord-en-vue-de-lacquisition-dinsmed-pour-41-milliards-de-dollars/",
 m6="https://www.bredinprat.fr/fr/actualites/bredin-prat-conseille-m6-dans-le-cadre-du-projet-dacquisition-par-bouygues-et-tf1-de-la-participation-de-rtl-group-dans-m6-qui-serait-suivie-dune-offre-publique-obligatoire/",
 ubi="https://www.bredinprat.fr/fr/actualites/bredin-prat-conseille-ubisoft-dans-le-cadre-dun-investissement-denviron-450-millions-deuros-de-tencent/",
 octo="https://www.monceyavocats.com/fr/actualites/conseil-doctopus-digital-kitchen-dans-le-cadre-de-la-cession-de-lintegralite-de-son-capital-a-chr-group",
 asph="https://www.monceyavocats.com/fr/actualites/conseil-des-fondateurs-et-actionnaires-dasphalte-dans-le-cadre-de-lentree-de-credit-mutuel-equity-a-son-capital",
 nova="https://lamartineconseil.com/nos-references/albarest-partners-accompagne-la-transmission-de-novaressort/",
 slm="https://www.siparex.com/wp-content/uploads/2026/11/CP-Siparex-Entrepreneurs-SLM.pdf",
 sicame="https://www.goodwinlaw.com/en/news-and-events/news/2026/12/announcements-privateequity-goodwin-advises-sicame-sales-talks-cinven-equistone-reinvestment",
 eos="https://www.goodwinlaw.com/en/news-and-events/news/2026/11/announcements-privateequity-eos-corrugated-five-arrows",
)
NAPTA_CLOSE = "https://www.consultancy.uk/news/45824/unit4-completes-acquisition-of-professional-services-platform-napta"
ND = "Montant non documenté."
D = [
 # Réalisées
 deal("medireport-philips-20261030", "MediReport", "Koninklijke Philips", "2026-10-30", "closed", "Logiciels médicaux", "Acquisition", "Conseil fiscal de Philips, acquéreur ; nommé par Bredin Prat.",
      "Bredin Prat publie le 13 novembre avoir conseillé Philips dans le cadre de l’acquisition, réalisée le 30 octobre 2026, de MediReport, et nomme Adrien Soumagne en droit fiscal. " + ND, S["medi"],
      [part("soumagne", "bredin", "Conseil fiscal de Philips, acquéreur ; nommé en droit fiscal par Bredin Prat.", S["medi"], "tax")]),
 deal("hgh-theon-20261202", "HGH Systèmes Infrarouges", "Theon International", "2026-12-02", "closed", "Optronique de défense", "Acquisition", "Conseil fiscal de Theon, acquéreur ; nommé par Bredin Prat.",
      "Bredin Prat indique que la réalisation de l’acquisition de HGH par Theon est intervenue après l’obtention des autorisations requises, et nomme Adrien Soumagne en droit fiscal. Le 2 décembre est la date de réalisation rapportée. " + ND, S["hgh"],
      [part("soumagne", "bredin", "Conseil fiscal de Theon, acquéreur ; nommé en droit fiscal par Bredin Prat.", S["hgh"], "tax")]),
 deal("eramet-ape-20261204", "Eramet", "État français (APE)", "2026-12-04", "closed", "Mines et métallurgie", "Investissement stratégique et augmentation de capital de 500 M€", "Conseil d’Eramet ; rôles détaillés par intervenant.",
      "Bredin Prat rapporte le 4 décembre l’investissement stratégique de l’État et l’augmentation de capital de 500 M€ d’Eramet ; « à l’issue de l’opération, l’APE est devenu le premier actionnaire d’Eramet ». Karine Angel est nommée en corporate, Adrien Soumagne en droit fiscal. Le 4 décembre est la date de publication.", S["eramet"],
      [part("angel", "bredin", "Conseil d’Eramet ; nommée en corporate par Bredin Prat.", S["eramet"]),
       part("soumagne", "bredin", "Conseil fiscal d’Eramet ; nommé en droit fiscal par Bredin Prat.", S["eramet"], "tax")]),
 deal("stelleesti-civinity-202611", "Stell Eesti", "Management et Civinity", "2026-11", "closed", "Services aux entreprises (Estonie)", "MBO", "Conseil financier exclusif des actionnaires cédants, Oaklins France.",
      "Oaklins indique en novembre 2026 que Stell Eesti a réalisé un MBO aux côtés de Civinity et que son équipe en France a été conseil financier exclusif des actionnaires. Eric Félix-Faure figure dans l’équipe de l’opération. Mois de publication seulement. " + ND, S["stell"],
      [part("felixfaure", "oaklins", "Conseil financier exclusif des actionnaires de Stell ; nommé dans l’équipe de l’opération par Oaklins.", S["stell"])]),
 # Annoncées, hors compteur
 deal("sodikart-latour-20261119", "Groupe Sodikart", "Latour Capital", "2026-11-19", "announced", "Fabrication de karts", "LBO", "Conseil M&A de Latour Capital, acquéreur.",
      "Communiqué du 19 novembre : Latour Capital et Siparex entrent en négociations exclusives pour réorganiser le capital de Sodikart ; Natixis Partners (Olivier Dardel) est conseil M&A. Annonce, hors compteur. " + ND, S["sodi"],
      [part("dardel", "natixis", "Conseil M&A de Latour Capital ; nommé dans le communiqué.", S["sodi"])]),
 deal("everaxis-latour-20261201", "Everaxis", "Latour Capital", "2026-12-01", "announced", "Aéronautique et défense", "LBO (co-contrôle)", "Conseil M&A exclusif de Naxicap Partners, cédant, Alantra.",
      "Alantra indique le 1er décembre avoir été conseil financier exclusif de Naxicap Partners pour la cession d’une participation de co-contrôle d’Everaxis à Latour Capital ; Fabrice Scheer est cité. Aucun mot de finalisation : annonce, hors compteur. " + ND, S["evx"],
      [part("scheer", "alantra", "Conseil M&A exclusif de Naxicap Partners ; cité par Alantra.", S["evx"])]),
 deal("everaxis-financement-20261201", "Everaxis · financement adossé", "Latour Capital", "2026-12-01", "announced", "Aéronautique et défense", "Financement d’acquisition adossé", "Conseil en dette exclusif de Naxicap Partners, Alantra.",
      "Alantra indique le 1er décembre avoir structuré et arrangé un financement adossé pour l’opération Everaxis ; Pierre-Louis Nahon est cité. Aucune mise à disposition publiée : annonce, hors compteur. " + ND, S["evx"],
      [part("nahon", "alantra", "Conseil en dette exclusif de Naxicap Partners ; cité par Alantra.", S["evx"], "debt")], category="financing", geo="France"),
 deal("implid-prieur-extentis-20261118", "Prieur & Associés et Extentis", "Groupe Implid", "2026-11-18", "announced", "Expertise comptable", "Acquisitions", "Conseil juridique d’Implid, acquéreur ; nommés par Gide.",
      "Gide publie le 18 novembre avoir conseillé Implid dans deux opérations de croissance externe et nomme Sébastien Crépy et Adèle Patinier. La source ne dit pas que les opérations sont finalisées : annonce, hors compteur. " + ND, S["implid"],
      [part(x, "gide", "Conseil juridique d’Implid, acquéreur ; nommés par Gide.", S["implid"]) for x in ("crepy", "patinier")]),
 deal("pearlgroup-keensight-20261130", "Pearl Group", "Keensight Capital", "2026-11-30", "announced", "Services SAP", "LBO", "Conseil juridique de Keensight Capital ; nommé par Gide.",
      "Gide publie le 30 novembre avoir conseillé Keensight Capital sur la signature d’un accord pour devenir actionnaire majoritaire de Pearl Group ; Vincent Nacinovic est nommé. Signature : annonce, hors compteur. " + ND, S["pearl"],
      [part("nacinovic", "gide", "Conseil juridique de Keensight Capital ; nommé par Gide.", S["pearl"])]),
 deal("insmed-sanofi-20261127", "Insmed", "Sanofi", "2026-11-27", "announced", "Biotechnologie", "Acquisition (41 Md$)", "Conseil de Sanofi, acquéreur ; nommée par Bredin Prat.",
      "Bredin Prat publie le 27 novembre avoir conseillé Sanofi pour la signature d’un accord en vue d’acquérir Insmed pour 41 Md$ ; Kate Romain est nommée en corporate. Signature : annonce, hors compteur.", S["insmed"],
      [part("romain", "bredin", "Conseil de Sanofi ; nommée en corporate par Bredin Prat.", S["insmed"])]),
 deal("m6-bouygues-tf1-20261214", "M6", "Bouygues et TF1", "2026-12-14", "announced", "Médias", "Acquisition de bloc et offre publique", "Conseil de M6 ; nommée par Bredin Prat.",
      "Bredin Prat publie le 14 décembre conseiller M6 dans le projet d’acquisition par Bouygues et TF1 de la participation de RTL Group ; Karine Angel est nommée. Projet, réalisation envisagée en 2028 : annonce, hors compteur.", S["m6"],
      [part("angel", "bredin", "Conseil de M6 ; nommée par Bredin Prat.", S["m6"])]),
 deal("ubisoft-tencent-20261211", "Ubisoft", "Tencent", "2026-12-11", "announced", "Jeux vidéo", "Investissement d’environ 450 M€", "Conseil fiscal d’Ubisoft ; nommée par Bredin Prat.",
      "Bredin Prat publie le 11 décembre avoir conseillé Ubisoft pour la signature d’un accord avec Tencent ; Anne Robert est nommée en droit fiscal. Signature : annonce, hors compteur.", S["ubi"],
      [part("robert", "bredin", "Conseil fiscal d’Ubisoft ; nommée en droit fiscal par Bredin Prat.", S["ubi"], "tax")]),
 deal("octopus-chrgroup-20261112", "Octopus Digital Kitchen", "CHR Group", "2026-11-12", "announced", "Logiciels pour la restauration", "Cession", "Conseil corporate d’Octopus Digital Kitchen ; nommé par Moncey.",
      "Moncey publie le 12 novembre avoir conseillé Octopus Digital Kitchen pour la cession de l’intégralité de son capital à CHR Group ; Guillaume Giuliani est nommé en corporate. Aucun mot de finalisation : annonce, hors compteur. " + ND, S["octo"],
      [part("giuliani", "moncey", "Conseil corporate de la société cédée ; nommé par Moncey.", S["octo"])]),
 deal("asphalte-cmequity-20261203", "Asphalte", "Crédit Mutuel Equity", "2026-12-03", "announced", "Prêt-à-porter", "LBO (minoritaire)", "Conseil fiscal des fondateurs ; nommé par Moncey.",
      "Moncey publie le 3 décembre avoir conseillé les fondateurs d’Asphalte lors d’un LBO avec l’entrée de Crédit Mutuel Equity ; Frédéric Bosc est nommé sur les aspects fiscaux. Aucun mot de finalisation : annonce, hors compteur. " + ND, S["asph"],
      [part("bosc", "moncey", "Conseil fiscal des fondateurs et actionnaires majoritaires ; nommé par Moncey.", S["asph"], "tax")]),
 deal("novaressort-albarest-20261201", "Novaressort", "Albarest Partners", "2026-12-01", "announced", "Ressorts industriels", "LBO majoritaire", "Conseil juridique d’Albarest Partners ; nommé par Lamartine Conseil.",
      "Lamartine Conseil indique avoir accompagné Albarest Partners dans sa prise de participation majoritaire au capital de Novaressort et nomme Stéphane Rodriguez. Page mise à jour le 1er décembre, sans mot de finalisation : annonce, hors compteur. " + ND, S["nova"],
      [part("rodriguez", "lamartine", "Conseil juridique d’Albarest Partners ; nommé par Lamartine Conseil.", S["nova"])]),
 deal("slm-siparex-20261130", "SLM", "Siparex Entrepreneurs", "2026-11-30", "announced", "Vidéosurveillance", "Entrée minoritaire", "Conseil juridique de l’investisseur ; nommés dans le communiqué.",
      "Communiqué Siparex de novembre : Siparex Entrepreneurs entre au capital de SLM ; Lexicube (Thibault Ricome, Déborah Laubert) est conseil juridique de l’investisseur. Aucun mot de finalisation : annonce, hors compteur. " + ND, S["slm"],
      [part(x, "lexicube", "Conseil juridique de Siparex Entrepreneurs ; nommés dans le communiqué.", S["slm"]) for x in ("ricome", "laubert")]),
 deal("sicame-cinven-20261207", "Sicame", "Cinven", "2026-12-07", "announced", "Équipements pour réseaux électriques", "Cession", "Conseil fiscal des actionnaires cédants ; nommée par Goodwin.",
      "Goodwin publie le 7 décembre conseiller les actionnaires de Sicame dans des négociations exclusives avec Cinven ; Marie-Laure Bruneel est nommée sur la fiscalité. Négociations exclusives : annonce, hors compteur.", S["sicame"],
      [part("bruneel", "goodwin", "Conseil fiscal des actionnaires cédants ; nommée par Goodwin.", S["sicame"], "tax")]),
 deal("eoscorrugated-fivearrows-20261112", "EOS Corrugated", "Five Arrows", "2026-11-12", "announced", "Consommables pour le carton ondulé", "LBO", "Conseil fiscal des cédants ; nommée par Goodwin.",
      "Goodwin publie le 12 novembre conseiller les cédants d’EOS Corrugated dans leur entrée en négociations exclusives avec Five Arrows ; Marie-Laure Bruneel est nommée sur la fiscalité. Négociations exclusives : annonce, hors compteur.", S["eos"],
      [part("bruneel", "goodwin", "Conseil fiscal des cédants ; nommée par Goodwin.", S["eos"], "tax")]),
]
hids = {h["id"] for h in houses}
for x in D:
    for q in x["participants"]:
        assert q["pid"] in byid and q["house"] == byid[q["pid"]]["house"] and q["house"] in hids, (x["id"], q["pid"])
    if not any(y["id"] == x["id"] for y in deals): deals.append(x)
napta = next(d for d in deals if d["id"] == "napta-unit4-2026")
if napta["state"] != "closed":
    napta["state"] = "closed"; napta["sources"].append(NAPTA_CLOSE); napta["checked"] = CHK
    napta["note"] = "Clipperton décrit la cession et nomme ses intervenants. Consultancy.uk rapporte le 6 octobre 2026 que Unit4 a finalisé l’acquisition de Napta : réalisée."
dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
L = L[:hi] + dump(houses) + L[hj:pi] + dump(people) + L[pj:di] + dump(deals) + L[dj:]
lines[2] = L
t2 = "\n".join(lines).replace("arrêté au 11 novembre 2026", "arrêté au 14 décembre 2026").replace("<='%s'" % PREV, "<='%s'" % FIN)
assert "<='%s'" % FIN in t2
open(pp, "w", encoding="utf-8").write(t2)
hb = {h["id"]: h for h in houses}
def entry(p, old=None):
    ds = sorted(calc(p, FIN), key=lambda d: full(d["date"]), reverse=True)
    h = hb[p["house"]]; ph = p.get("photo") or ""
    e = {"id": p["id"], "name": p["name"], "profession": p["profession"], "house": h["full"], "logo": (BASE + "logos/" + h["logo"]) if h.get("logo") else "",
         "photo": (ph if ph.startswith("/") or ph.startswith("https://") else BASE + "portraits/" + ph) if ph else "",
         "closed": sum(d["state"] == "closed" for d in ds), "announced": sum(d["state"] != "closed" for d in ds),
         "refs": [{"id": d["id"], "target": d["target"], "date": d["date"], "state": d["state"], "sources": d["sources"]} for d in ds]}
    if old:  # garde l'écriture en ligne des champs non concernés
        for k in ("house", "logo", "photo"): e[k] = old[k]
        for k in [k for k in old if k not in e]: e[k] = old[k]
        oldrefs = {r["id"]: r for r in old["refs"]}
        e["refs"] = [r if r["id"] == "napta-unit4-2026" else oldrefs.get(r["id"], r) for r in e["refs"]]
    return e
touched = sorted({q["pid"] for x in D for q in x["participants"]} | {q["pid"] for q in napta["participants"]})
eb = {e["id"]: e for e in entries}; chg = []
for pid in touched:
    e = entry(byid[pid], eb.get(pid))
    if pid in eb:
        if e != eb[pid]: entries[entries.index(eb[pid])] = e; chg.append(pid)
    else: entries.append(e); chg.append(pid)
for e in entries:  # contrôle final : tout le fichier concorde avec le calcul
    ds = calc(byid[e["id"]], FIN); assert (sum(d["state"] == "closed" for d in ds), sum(d["state"] != "closed" for d in ds)) == (e["closed"], e["announced"]), e["id"]
bb = {e["id"]: e for e in before}
for e in entries:  # contrôle : les lignes non concernées n'ont pas bougé
    if e["id"] not in touched: assert e == bb[e["id"]], e["id"]
c2 = c[:ei] + dump(entries) + c[ej:]
c2 = c2.replace("arrêté au 11 novembre 2026", "arrêté au 14 décembre 2026").replace("Du 1er janvier au 11 novembre 2026", "Du 1er janvier au 14 décembre 2026").replace("const ASOF='%s'" % PREV, "const ASOF='%s'" % FIN)
assert "const ASOF='%s'" % FIN in c2
open(pc, "w", encoding="utf-8").write(c2)
pa = os.path.join(ROOT, "annuaire.html"); a = open(pa, encoding="utf-8").read()
import re
a2 = re.sub(r"classements\.js\?v=[\w-]+", "classements.js?v=20261214-arrete", a)
a2 = re.sub(r"profils\.js\?v=[\w-]+", "profils.js?v=20261214-arrete", a2)
open(pa, "w", encoding="utf-8").write(a2)
print("modifiés :", chg, "· opérations", len(deals), "· lignes du classement", len(entries))
def board(es):
    out = {}
    for prof in ("bankers", "lawyers", "tax", "debt"):
        r = sorted([e for e in es if e["profession"] == prof and e["closed"] > 0], key=lambda e: (-e["closed"], e["name"]))
        out[prof] = [(1 + sum(q["closed"] > e["closed"] for q in r), e["name"], e["closed"]) for e in r[:10]]
    return out
b0, b1 = board(before), board(entries)
for prof in b1:
    print(prof, "AVANT", b0[prof]); print(prof, "APRÈS", b1[prof])

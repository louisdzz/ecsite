#!/usr/bin/env python3
"""Fabrique /bourse.json, la source de la page /bourse (tableau de cotation des offres ouvertes).

Aucune donnée nouvelle : tout vient de assets/ecosysteme/maison/data.json (champ « remploi » et
rubriques secondaire) déjà publié et sourcé dans l'Annuaire. Le script en tire, pour chaque offre de
remploi, un statut, une date de clôture et un ticket lisibles par la page. Les taux de trésorerie ne
sont pas copiés : la page lit /tresorerie.json directement.

Relancer après chaque mise à jour des offres : python3 _build/bourse_build.py
"""
import json, os, re, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOIS = {m: i + 1 for i, m in enumerate("janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split())}
DATE = r"(\d{1,2}|1er)\s+(" + "|".join(MOIS) + r")\s+(\d{4})"


def date_iso(m):
    j = 1 if m.group(1) == "1er" else int(m.group(1))
    return datetime.date(int(m.group(3)), MOIS[m.group(2)], j).isoformat()


def lire(detail):
    """Statut, clôture, ticket : seulement ce que le texte publié dit en toutes lettres."""
    cloture = ferme_le = None
    m = re.search(r"(?:Ouverte? jusqu’au|Ouverture jusqu’au|Souscriptions jusqu’au|clôture annoncée au|Délai de souscription au)\s+" + DATE, detail, re.I)
    if m:
        cloture = date_iso(m)
    f = re.search(r"Fermé à la commercialisation depuis le\s+" + DATE, detail, re.I)
    if f:
        ferme_le = date_iso(f)
    t = re.search(r"(?:ticket(?: indicatif)?|minimum|à partir de)\s+([\d  ]+)\s*€", detail, re.I)
    ticket = int(re.sub(r"\D", "", t.group(1))) if t else None
    if ferme_le:
        statut = "ferme"
    elif cloture or re.search(r"\bouverte?\b|levée en cours|souscription à tout moment", detail, re.I):
        statut = "ouvert"
    else:
        statut = "non_publie"
    return statut, cloture, ferme_le, ticket


def genre(o):
    """Fonds, club deal ou société en direct. Le champ « format » de data.json fait foi quand il existe."""
    f = o.get("format")
    if f in ("fonds", "club"):
        return f
    if o.get("type"):
        return o["type"]
    n = o["fonds"]
    if re.match(r"(FPCI|FCPR|SLP|FPS)\b", n) or n in ("Immo Remploi 1", "Access Hotel 150"):
        return "fonds"
    return "club" if re.search(r"\bclub\b", n, re.I) else "societe"


def main():
    data = json.load(open(os.path.join(ROOT, "assets/ecosysteme/maison/data.json"), encoding="utf-8"))
    offres = {}
    for h in data["houses"]:
        for r in h.get("remploi", []):
            o = offres.setdefault(r["fonds"], {"fonds": r["fonds"], "maisons": [], **{k: r[k] for k in ("detail", "regime", "source", "verdict", "verifie")},
                                               **{k: r[k] for k in ("format", "minimum", "cloture", "ferme") if k in r}})
            o["maisons"].append({"slug": h["slug"], "nom": h["name"]})
    noms = {h["slug"]: h["name"] for h in data["houses"]}
    comp = json.load(open(os.path.join(ROOT, "_build/bourse_complements.json"), encoding="utf-8"))
    themes = {t["fonds"]: t for t in comp.get("themes", [])}
    logos = {h["slug"]: {"src": h["logo"]["src"], "dark": bool(h["logo"].get("dark"))} for h in data["houses"] if h.get("logo")}
    for c in comp["remploi"]:
        if c["fonds"] not in offres:  # data.json fait foi dès que l'offre y figure
            offres[c["fonds"]] = {**{k: v for k, v in c.items() if k != "maison"}, "maisons": [{"slug": c["maison"], "nom": noms[c["maison"]]}]}
    remploi = []
    for o in offres.values():
        statut, cloture, ferme_le, ticket = lire(o["detail"])
        # champs structurés (quand data.json les porte) avant la lecture du texte
        o["cloture"] = o.get("cloture") or cloture
        o["ferme_le"] = (o.pop("ferme", None) if isinstance(o.get("ferme"), str) else None) or ferme_le
        o["ticket"] = o.pop("minimum", None) or ticket
        o["statut"] = "ferme" if o["ferme_le"] or o.get("ferme") is True else "ouvert" if o["cloture"] else statut
        for m in comp.get("maj", []):  # information plus récente donnée par la maison
            if m["fonds"] == o["fonds"] and any(x["slug"] == m["maison"] for x in o["maisons"]):
                o.update({k: v for k, v in m.items() if k not in ("maison", "fonds")})
        o["type"] = genre(o)
        o.pop("format", None); o.pop("ferme", None)
        th = themes.get(o["fonds"])  # ce que le fonds finance : relevé sourcé, sinon l'étiquette générale d'un FPCI ou FCPR
        if th:
            o["theme"] = th["theme"]
            if th["source"].startswith("http") or th["source"] == "nom du fonds":
                o["theme_source"] = th["source"]
        elif re.match(r"(FPCI|FCPR)\b", o["fonds"]):
            o["theme"] = "Capital-investissement"
        for m in o["maisons"]:
            if logos.get(m["slug"]):
                m["logo"] = logos[m["slug"]]
        remploi.append(o)
    remploi.sort(key=lambda o: o["fonds"].lower())
    roles = {"acces": "Accès par véhicule", "plateformes": "Plateforme", "investisseurs": "Investisseur"}
    secondaire = [{"slug": h["slug"], "nom": h["name"], "note": h.get("note", ""), **({"logo": logos[h["slug"]]} if logos.get(h["slug"]) else {}),
                   "role": roles.get(h.get("secondaryRole"), "Secondaire de fonds" if "secondaire-fonds" in h["categories"] else "")}
                  for h in data["houses"] if {"secondaire", "secondaire-fonds"} & set(h["categories"])]
    secondaire.sort(key=lambda h: h["nom"].lower())
    # dette privée et private equity : relevé à la main, une source par ligne
    noms = {h["slug"]: h["name"] for h in data["houses"]}
    dette_pe = []
    for f in json.load(open(os.path.join(ROOT, "_build", "bourse_dette_pe.json"), encoding="utf-8"))["fonds"]:
        assert f["classe"] in ("dette", "pe") and f["source"].startswith("https://") and f["verifie"], f["fonds"]
        f["maisons"] = [{"slug": s, "nom": noms[s], **({"logo": logos[s]} if logos.get(s) else {})} for s in f["maisons"]]
        dette_pe.append(f)
    dette_pe.sort(key=lambda f: f["fonds"].lower())
    compte = lambda c: sum(1 for h in data["houses"] if c in h["categories"])
    out = {"version": 1,
           "note": "Dérivé de data.json par _build/bourse_build.py. Ne pas modifier à la main.",
           "remploi": remploi, "secondaire": secondaire, "dette_pe": dette_pe,
           "membres": [{"slug": m["maison"], "nom": noms[m["maison"]], "classe": m["classe"]} for m in comp.get("membres", [])],
           "reperes": {"fonds-dette": compte("fonds-dette"), "fonds-pe": compte("fonds-pe")}}
    json.dump(out, open(os.path.join(ROOT, "bourse.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(remploi), "offres de remploi,", len(secondaire), "maisons de secondaire,", len(dette_pe), "fonds dette et PE")
    for o in remploi:
        print(f'{o["statut"]:11}{o["type"]:8}{o["cloture"] or o["ferme_le"] or "-":11}{str(o["ticket"] or "-"):>8}  {o["fonds"]}')


if __name__ == "__main__":
    main()

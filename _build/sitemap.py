#!/usr/bin/env python3
"""Reconstruit sitemap.xml à partir des pages présentes dans le dépôt. Idempotent.

Une page entre dans le plan du site si elle est publiée (hors dossiers et fichiers ignorés au déploiement),
sans balise robots « noindex », sans redirection (meta refresh), avec une URL canonique égale à sa propre
adresse, non bloquée par robots.txt et absente de la liste des retraits (_build/auto/retraits.json).
URL : index.html -> /, dossier/index.html -> /dossier/ (le site sert ces pages avec la barre finale),
sinon le chemin sans .html.
Usage : python3 _build/sitemap.py
"""
import fnmatch, json, os, re
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://www.exit.club/"


def ignores():
    pats = []
    for nom in (".assetsignore", ".vercelignore"):
        p = os.path.join(ROOT, nom)
        if os.path.exists(p):
            pats += [l.strip().rstrip("/") for l in open(p, encoding="utf-8") if l.strip() and not l.startswith("#")]
    return pats


def interdits():
    p = os.path.join(ROOT, "robots.txt")
    out = []
    if os.path.exists(p):
        for l in open(p, encoding="utf-8"):
            m = re.match(r"\s*Disallow:\s*(\S+)", l, re.I)
            if m:
                out.append(m.group(1))
    return out


def retraits():
    p = os.path.join(ROOT, "_build/auto/retraits.json")
    return {x["slug"] for x in json.load(open(p, encoding="utf-8"))} if os.path.exists(p) else set()


def adresse(rel):
    if rel == "index.html":
        return BASE
    if rel.endswith("/index.html"):
        return BASE + rel[: -len("index.html")]
    return BASE + rel[: -len(".html")]


def indexable(rel, url):
    h = open(os.path.join(ROOT, rel), encoding="utf-8", errors="replace").read()
    fin = h.find("</head>")
    tete = h[: fin if fin > 0 else 30000]
    for tag in re.findall(r"<meta\b[^>]*>", tete, re.I):
        if re.search(r"""\bname\s*=\s*["']robots["']""", tag, re.I) and "noindex" in tag.lower():
            return False
        if re.search(r"""http-equiv\s*=\s*["']refresh["']""", tag, re.I):
            return False
    for tag in re.findall(r"<link\b[^>]*>", tete, re.I):
        if re.search(r"""\brel\s*=\s*["']canonical["']""", tag, re.I):
            m = re.search(r"""\bhref\s*=\s*["']([^"']+)["']""", tag, re.I)
            if m and m.group(1).rstrip("/") != url.rstrip("/"):
                return False
    return True


def main():
    pats, bloque, retire = ignores(), interdits(), retraits()
    pages = []
    for dp, dn, fn in os.walk(ROOT):
        rd = os.path.relpath(dp, ROOT)
        rd = "" if rd == "." else rd.replace(os.sep, "/") + "/"
        dn[:] = sorted(d for d in dn if not d.startswith(".") and not any(fnmatch.fnmatch(rd + d, p) or fnmatch.fnmatch(d, p) for p in pats))
        for f in fn:
            rel = rd + f
            if not f.endswith(".html") or f == "404.html" or any(fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(f, p) for p in pats):
                continue
            url = adresse(rel)
            chemin = "/" + url[len(BASE):]
            if any(chemin.startswith(b) for b in bloque):
                continue
            if rel.count("/") == 1 and rel.split("/")[0] in ("f", "p") and f[:-5] in retire:
                continue
            if indexable(rel, url):
                pages.append(url)
    rang = lambda u: (u != BASE, u.count("/") > 3, u.startswith(BASE + "p/"), u)
    pages = sorted(set(pages), key=rang)
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    xml += ["<url><loc>%s</loc></url>" % escape(u) for u in pages]
    xml.append("</urlset>")
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(xml) + "\n")
    print("sitemap : %d URL" % len(pages))


if __name__ == "__main__":
    main()

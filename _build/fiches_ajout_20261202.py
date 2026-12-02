#!/usr/bin/env python3
"""Fiches ajoutées le 2 décembre 2026, à partir des établissements cités par
les membres dans « Mon patrimoine » (webapp). Chaque fiche est clonée d'une
fiche minimale de la même rubrique ; seuls le nom, le site, le logo et une
phrase de repères sourcée changent. Rien d'autre n'est affirmé."""
import json, re, urllib.parse
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / "f"
LOGO = "/assets/logos/dir/{}-20261202.webp"


def dims(slug):
    return Image.open(ROOT / LOGO.format(slug).lstrip("/")).size


def clone(tpl, t_name, t_slug, t_dom, slug, name, dom, url, extra=()):
    h = (F / f"{tpl}.html").read_text()
    reste = []
    for a, b in extra:  # d'abord ce qui existe dans le modèle tel quel
        if a in h:
            h = h.replace(a, b)
        else:
            reste.append((a, b))
    extra = reste
    enc_t, enc = urllib.parse.quote(t_name), urllib.parse.quote(name)
    h = h.replace(f"domaine={t_dom}", f"domaine={dom}")
    h = h.replace(f"Profil%20{t_slug}%20", f"Profil%20{slug}%20")
    if enc_t != t_name:
        h = h.replace(enc_t, enc)
    for k in ("maison", "institution", "keywords"):
        h = h.replace(f"{k}={t_name}", f"{k}={enc}")
    h = h.replace(t_name, name)
    h = re.sub(rf"\b{re.escape(t_slug)}\b(?![-.\w]*\.(webp|png))", slug, h)
    for a, b in extra:
        assert a in h, (slug, a[:60])
        h = h.replace(a, b)
    (F / f"{slug}.html").write_text(h)
    return h


def logo_swap(h, old_src, slug):
    w, hh = dims(slug)
    new = LOGO.format(slug)
    # grand logo de la section détail : garder les proportions
    h = re.sub(rf'height="\d+" loading="lazy" src="{re.escape(old_src)}" width="\d+"',
               f'height="{round(64*hh/w) if w>hh else 64}" loading="lazy" src="{new}" width="{64 if w<=hh else round(64*w/hh)}"', h)
    return h.replace(old_src, new)


NOTE = "Repères établis à partir de sources publiques consultées le 2 décembre 2026."

# Trésorerie : modèle N26
N26_DESC = ("Banque en ligne allemande, comptes courants et comptes d'épargne rémunérés en euro, pour les particuliers. "
            "Usage typique chez nos membres : garer la trésorerie personnelle entre deux opérations.")
treso = [
    ("la-banque-postale", "La Banque Postale", "labanquepostale.fr", "https://www.labanquepostale.fr/",
     "Banque française, filiale du groupe La Poste : comptes, épargne et crédits pour les particuliers."),
    ("fortuneo", "Fortuneo", "fortuneo.fr", "https://www.fortuneo.fr/",
     "Banque en ligne française du groupe Crédit Mutuel Arkéa : comptes, épargne et bourse pour les particuliers."),
]
for slug, name, dom, url, desc in treso:
    h = clone("n26", "N26", "n26", "n26.com", slug, name, dom, url,
              extra=[(N26_DESC, desc), ("https://n26.com/fr-fr", url)])
    h = logo_swap(h, "/assets/logos/dir/n26-20260913.webp", slug)
    (F / f"{slug}.html").write_text(h)

# Banque privée : modèle BCGE France
h = clone("bcge-france", "BCGE France", "bcge-france", "bcge.ch", "julius-baer", "Julius Baer", "juliusbaer.com",
          "https://www.juliusbaer.com/", extra=[
    ("Banque privée : gestion de fortune bancaire, en France, en Suisse et au Luxembourg.",
     "Banque privée suisse, siège à Zurich."),
    ("https://www.google.com/search?q=Julius%20Baer", "https://www.juliusbaer.com/"),
    ("Présence en France identifiée au registre national des entreprises ; groupe supervisé en Suisse et dans l'UE.",
     "Entité contractante pour un résident français et autorité de tutelle : à confirmer par la maison."),
    ('<span class="chip-source">✓ Registre public</span>', '<span class="chip-attente">Interview sans filtre à venir</span>'),
    ("maison=Julius%20Baer\"", "maison=Julius%20Baer&amp;domaine=juliusbaer.com\""),
    ('<a class="pv-primary" href="#dossier-complet">Consulter la fiche',
     '<a class="pv-primary" href="https://www.juliusbaer.com/" rel="noopener noreferrer" target="_blank">Découvrir la maison'),
    ("<p>Coordonnées à compléter par la maison.</p>",
     '<a class="btn" href="https://www.juliusbaer.com/" rel="noopener noreferrer" target="_blank">Consulter leur site</a>'),
])
h = h.replace('<img alt="Julius Baer" decoding="async" loading="lazy" src="/assets/logos/maisons/bcge-official.png"/>',
              f'<img alt="Julius Baer" decoding="async" height="64" loading="lazy" src="{LOGO.format("julius-baer")}" width="64"/>')
h = h.replace("/assets/logos/maisons/bcge-official.png", LOGO.format("julius-baer"))
(F / "julius-baer.html").write_text(h)

# Assurance-vie luxembourgeoise : modèle Cardif Lux Vie, sans le bloc équipe
h = clone("cardif-lux-vie", "Cardif Lux Vie", "cardif-lux-vie", "cardifluxvie.com", "onelife", "OneLife", "onelife.com",
          "https://www.onelife.com/", extra=[
    ("Assurance-vie luxembourgeoise : compagnie d'assurance-vie de droit luxembourgeois.",
     "Compagnie d'assurance-vie de droit luxembourgeois, filiale du groupe Apicil depuis janvier 2019."),
    ("https://cardifluxvie.com", "https://www.onelife.com/"),
    (">cardifluxvie.com<", ">onelife.com<"),
])
h = re.sub(r'<section class="section common-section" id="profil-equipe">.*?</section>', "", h, flags=re.S)
h = h.replace('<a href="#profil-equipe">L’équipe</a>', "")
h = logo_swap(h, "/assets/logos/dir/cardif-lux-vie.webp", "onelife")
(F / "onelife.html").write_text(h)

# Actifs numériques : modèle QCP, contenu propre réécrit
QCP = (F / "qcp.html").read_text()

AMF = "https://www.amf-france.org/fr/espace-epargnants/proteger-son-epargne/listes-blanches/psca/"
crypto = {
    "coinbase": dict(
        name="Coinbase", dom="coinbase.com", url="https://www.coinbase.com/fr-fr",
        titre="Achat, vente et conservation de crypto-actifs.",
        lead="Coinbase est une plateforme d’échange de crypto-actifs, issue d’un groupe américain coté au Nasdaq. En France, les services passent par Coinbase Luxembourg S.A., agréée au titre du règlement MiCA.",
        tags=["Luxembourg (entité européenne)", "Agrément MiCA", "Particuliers et professionnels"],
        reperes=[
            ("Entité pour la France", f"Coinbase Luxembourg S.A. figure sur la liste blanche de l’AMF comme prestataire de services sur crypto-actifs (PSCA), agréé par la CSSF au Luxembourg et actif en France par passeport européen. <a class=\"source\" href=\"{AMF}coinbase-luxembourg-sa\" rel=\"noopener\" target=\"_blank\">Liste blanche AMF ↗</a>"),
            ("Services autorisés", "Conservation, échange contre monnaie ou contre crypto-actifs, exécution et transmission d’ordres, placement et transfert de crypto-actifs."),
        ],
        sources=[(f"{AMF}coinbase-luxembourg-sa", "AMF — fiche Coinbase Luxembourg S.A., liste blanche des PSCA")],
    ),
    "kraken": dict(
        name="Kraken", dom="kraken.com", url="https://www.kraken.com/fr",
        titre="Achat, vente et conservation de crypto-actifs.",
        lead="Kraken est une plateforme d’échange de crypto-actifs. En France, les services passent par Payward Europe Solutions Limited, agréée en Irlande au titre du règlement MiCA.",
        tags=["Irlande (entité européenne)", "Agrément MiCA", "Particuliers et professionnels"],
        reperes=[
            ("Entité pour la France", "Payward Europe Solutions Limited figure sur la liste blanche de l’AMF comme prestataire de services sur crypto-actifs (PSCA), agréé par la Banque centrale d’Irlande et actif en France par passeport européen. <a class=\"source\" href=\"https://www.amf-france.org/sites/institutionnel/files/pdf/76449/fr/Payward_Europe_Solutions_Limited__Kraken_Digital_Asset_Exchange_%28Kraken%29.pdf\" rel=\"noopener\" target=\"_blank\">Fiche AMF ↗</a>"),
            ("Services autorisés", "Conservation, échange contre monnaie ou contre crypto-actifs, exécution et transmission d’ordres, placement, gestion de portefeuille et transfert de crypto-actifs."),
        ],
        sources=[("https://www.amf-france.org/sites/institutionnel/files/pdf/76449/fr/Payward_Europe_Solutions_Limited__Kraken_Digital_Asset_Exchange_%28Kraken%29.pdf", "AMF — fiche Payward Europe Solutions Limited (Kraken)")],
    ),
    "binance": dict(
        name="Binance", dom="binance.com", url="https://www.binance.com/fr",
        titre="Plateforme d’échange de crypto-actifs, sans agrément MiCA en France.",
        lead="Binance est une plateforme d’échange de crypto-actifs. Son entité française a cessé de fournir des services sur crypto-actifs en France au 1er juillet 2026, faute d’agrément MiCA à la fin de la période transitoire.",
        tags=["Sans agrément MiCA en France", "Services suspendus depuis juillet 2026"],
        reperes=[
            ("Statut en France", "Binance France SAS, enregistrée comme PSAN le 4 mai 2022, a été radiée par l’AMF le 2 juillet 2026 (caducité automatique à la fin de la période transitoire MiCA). Elle ne figure pas sur la liste blanche des PSCA. <a class=\"source\" href=\"https://www.amf-france.org/fr/espace-professionnels/fintech/mes-relations-avec-lamf/prestataire-de-services-sur-crypto-actifs-psca/liste-des-psan-radies\" rel=\"noopener\" target=\"_blank\">Liste des PSAN radiés, AMF ↗</a>"),
            ("Avoirs des clients", "Binance indique que les actifs restent accessibles. Modalités de retrait : à vérifier auprès de la plateforme. <a class=\"source\" href=\"https://fr.euronews.com/2026/06/25/binance-suspend-ses-services-crypto-dans-lue-faute-dagrement-mica\" rel=\"noopener\" target=\"_blank\">Euronews, 25 juin 2026 ↗</a>"),
        ],
        sources=[("https://www.amf-france.org/fr/espace-professionnels/fintech/mes-relations-avec-lamf/prestataire-de-services-sur-crypto-actifs-psca/liste-des-psan-radies", "AMF — liste des PSAN radiés"),
                 ("https://fr.euronews.com/2026/06/25/binance-suspend-ses-services-crypto-dans-lue-faute-dagrement-mica", "Euronews — Binance suspend ses services crypto dans l’UE faute d’agrément MiCA")],
    ),
}

RISK = ("Les actifs numériques comportent des risques de perte en capital, de liquidité et de contrepartie. "
        "Le référencement d’une maison ne vaut pas recommandation d’investissement.")


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s).replace("  ", " ").strip()


def build_crypto(slug, c):
    h = QCP
    w, hh = dims(slug)
    logo = LOGO.format(slug)
    name = c["name"]
    def sub(a, b, count=1, regex=False):
        nonlocal h
        n = len(re.findall(a, h, flags=re.S)) if regex else h.count(a)
        assert n >= 1, (slug, a[:70])
        h = re.sub(a, lambda m: b, h, count=count if count else 0, flags=re.S) if regex else h.replace(a, b) if count == 0 else h.replace(a, b, count)
    # En-tête et métadonnées
    head, body = h.split("<body", 1)
    head = re.sub(r"<title>.*?</title>", f"<title>{name} · Actifs numériques | L’Annuaire de l’Exit</title>", head, flags=re.S)
    head = re.sub(r'<meta content="[^"]*" name="description"/>',
                  f'<meta content="{name} est référencé dans la catégorie Actifs numériques de L’Annuaire de l’Exit : statut réglementaire en France, entité, services et sources publiques." name="description"/>', head)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>',
                  '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "Organization", "name": name, "url": f"https://www.exit.club/f/{slug}", "sameAs": [c["url"]], "logo": f"https://www.exit.club{logo}"}, ensure_ascii=False) + "</script>", head, flags=re.S)
    head = head.replace("/f/qcp", f"/f/{slug}").replace("QCP", name)
    h = head + "<body" + body
    # Logos
    h = h.replace("pv-brand-logo is-dark", "pv-brand-logo").replace("pv-house-logo is-dark", "pv-house-logo").replace("profile-visual logo-dark", "profile-visual")
    h = re.sub(r'height="66" loading="lazy" src="/assets/logos/dir/qcp-suite-v3-20260916.webp" width="212"',
               f'height="64" loading="lazy" src="{logo}" width="{round(64*w/hh)}"', h)
    h = h.replace("/assets/logos/dir/qcp-suite-v3-20260916.webp", logo)
    # Revendication
    h = h.replace("fiche=qcp&amp;type=maison&amp;maison=QCP&amp;domaine=qcpgroup.com",
                  f"fiche={slug}&amp;type=maison&amp;maison={urllib.parse.quote(name)}&amp;domaine={c['dom']}")
    # Hero
    h = re.sub(r'(<h2 id="pv-offre-titre">).*?(</h2><p class="pv-lead">).*?(</p>)', lambda m: m.group(1)+c["titre"]+m.group(2)+c["lead"]+m.group(3), h, count=1, flags=re.S)
    h = re.sub(r'<p class="pv-risk">.*?</p>', f'<p class="pv-risk">{RISK}</p>', h, flags=re.S)
    # Repères visuels
    dl = "".join(f"<div><dt>{t}</dt><dd>{strip_tags(d)}</dd></div>" for t, d in c["reperes"])
    h = re.sub(r'(<p class="pv-section-description">).*?(</p><dl class="pv-condition-list">).*?(</dl>)',
               lambda m: m.group(1)+NOTE+" Liens dans le détail de la fiche."+m.group(2)+dl+m.group(3), h, count=1, flags=re.S)
    # Détail
    tags = "".join(f"<span>{t}</span>" for t in c["tags"])
    h = re.sub(r'<p class="lede">.*?</p>\s*<div class="tags">.*?</div>\s*<p class="source">.*?</p>',
               lambda m: f'<p class="lede">{c["titre"]}</p>\n<div class="tags">{tags}</div>\n<p class="source">{NOTE} Réponses de {name} à compléter.</p>', h, count=1, flags=re.S)
    cards = "".join(f'<article class="card"><h3>{t}</h3><p>{d}</p></article>\n' for t, d in c["reperes"])
    h = re.sub(r'(<section class="section profile-subsection" id="offre">\s*<h2>Ce que fait la maison.</h2>\s*<p>).*?(</p>\s*<div class="grid">\s*).*?(</div>\s*</section>)',
               lambda m: m.group(1)+c["lead"]+m.group(2)+cards+m.group(3), h, count=1, flags=re.S)
    h = re.sub(r'<p class="risk">.*?</p>', f'<p class="risk">{RISK}</p>', h, flags=re.S)
    facts = "".join(f"<div><dt>{t}</dt><dd>{d}</dd></div>\n" for t, d in c["reperes"]) + \
        f"<div><dt>Résident français</dt><dd>Entité contractante, services accessibles et conditions : à confirmer par {name} pour votre situation.</dd></div>\n" + \
        f"<div><dt>Coût total</dt><dd>Grille de frais, spread et coût de sortie : à documenter.</dd></div>\n"
    h = re.sub(r'(<dl class="facts">\s*).*?(</dl>)', lambda m: m.group(1)+facts+m.group(2), h, count=1, flags=re.S)
    # Questions : les deux propres aux produits structurés sont retirées
    h = re.sub(r'<article class="question"><h3>« Protection du capital ».*?</article>\s*', "", h, flags=re.S)
    h = h.replace("Sur une opération de 1 M€, combien gagnez-vous ?</h3><p>Prix de marché, prix proposé au client, marge intégrée et coût d’une sortie anticipée : un exemple complet.",
                  "Sur un achat de 1 M€, combien gagnez-vous ?</h3><p>Prix de marché, prix proposé au client, frais et spread : un exemple complet, achat et revente.")
    srcs = "".join(f'<li><a href="{u}" rel="noopener" target="_blank">{t}</a></li>\n' for u, t in c["sources"])
    h = re.sub(r'(<ul class="sources">\s*).*?(</ul>)', lambda m: m.group(1)+srcs+m.group(2), h, count=1, flags=re.S)
    # Liens restants
    h = h.replace("https://www.qcpgroup.com/", c["url"]).replace("QCP", name)
    assert "qcpgroup" not in h and "Singapour" not in h and "FSRA" not in h, slug
    (F / f"{slug}.html").write_text(h)


for slug, c in crypto.items():
    build_crypto(slug, c)

# Index de l'annuaire
data_p = ROOT / "assets/ecosysteme/maison/data.json"
raw = data_p.read_text()
data = json.loads(raw)
have = {h["slug"] for h in data["houses"]}
add = [("la-banque-postale", "La Banque Postale", "treso"), ("fortuneo", "Fortuneo", "treso"),
       ("julius-baer", "Julius Baer", "banques-privees"), ("onelife", "OneLife", "assurance-vie-lux"),
       ("binance", "Binance", "actifs-numeriques"), ("kraken", "Kraken", "actifs-numeriques"),
       ("coinbase", "Coinbase", "actifs-numeriques")]
for slug, name, cat in add:
    if slug not in have:
        data["houses"].append({"slug": slug, "name": name, "categories": [cat], "logo": {"src": LOGO.format(slug), "dark": False}})
compact = '":"' in raw[:300]
data_p.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) if compact else json.dumps(data, ensure_ascii=False))
print("ok", len(data["houses"]))


# Listes statiques (annuaire, écosystème, ligues) et plan du site
import unicodedata
def cle(n):
    return unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().casefold()

for page in ["annuaire.html", "ecosysteme.html", "ecosysteme-ligues.html"]:
    p = ROOT / page
    t = p.read_text()
    for slug, name, cat in add:
        m = re.search(rf'(<section (?:class="cat" )?id="{cat}">.*?<ul(?: class="firms")?>)(.*?)(</ul>)', t, flags=re.S)
        assert m, (page, cat)
        if f'href="/f/{slug}"' in m.group(2):
            continue
        items = re.findall(r'<li>.*?</li>', m.group(2))
        items.append(f'<li><a href="/f/{slug}">{name}</a></li>')
        items.sort(key=lambda li: cle(re.sub(r"<[^>]+>", "", li)))
        bloc = m.group(1) + "".join(items) + m.group(3)
        t = t[:m.start()] + bloc + t[m.end():]
        # compteur de la page des ligues
        s0 = m.start()
        c = re.compile(r'<(span|div) class="count"><b>(\d+)</b> référencés?</(span|div)>')
        mc = c.search(t, s0)
        if mc and mc.start() < m.start() + len(bloc):
            n = len(items)
            tag, pl = mc.group(1), ("s" if n > 1 else "")
            t = t[:mc.start()] + f'<{tag} class="count"><b>{n}</b> référencé{pl}</{tag}>' + t[mc.end():]
    p.write_text(t)

sm = ROOT / "sitemap.xml"
t = sm.read_text()
for slug, _, _ in add:
    u = f"<ns0:url><ns0:loc>https://www.exit.club/f/{slug}</ns0:loc></ns0:url>"
    if u not in t:
        t = t.replace("</ns0:urlset>", u + "</ns0:urlset>")
sm.write_text(t)
print("listes ok")

# Julius Baer : flèche de lien externe sur le bouton principal
p = F / "julius-baer.html"
h = p.read_text()
h = re.sub(r'(<a class="pv-primary" href="https://www.juliusbaer.com/"[^>]*>Découvrir la maison <svg[^>]*><path d=")M5 12h14M13 6l6 6-6 6', r"\1M6 18 18 6M6 6h12v12", h, count=1)
p.write_text(h)

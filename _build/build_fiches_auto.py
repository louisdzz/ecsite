#!/usr/bin/env python3
"""Fiches automatiques de l'Annuaire (maisons et personnes).

Entrée : _build/auto/donnees/<siren>.json, produits par _build/auto/collecte.py
à partir de sources publiques uniquement (API Recherche d'entreprises de l'État,
registre ORIAS, base GECO de l'AMF pour les sociétés de gestion, registre REGAFI de l'ACPR pour les banques,
site officiel de la maison ; pour la rubrique banques, activités décrites par la banque, bloc activites ;
pour la rubrique experts-comptables, preuves du lien avec la cession, bloc lien_cession ; pour la rubrique notaires,
société d'exercice lue au registre, bloc office_notarial, et extrait du site de l'office, bloc lien_cedant). Chaque champ affiché porte sa source
et sa date de consultation. Un champ sans source reste « Non renseigné ».

Sorties :
  f/<slug>.html                    maison sans fiche, ou remplacement d'une fiche existante
                                   au statut « Profil référencé » (décision de Louis du
                                   16 décembre 2026 : trois statuts, « Profil référencé »,
                                   « Informations confirmées par la maison », « Profil vérifié »).
                                   L'ancienne version est archivée sous
                                   _build/auto/historique/f/ avant remplacement. Une fiche
                                   confirmée, vérifiée ou liée à une offre au CRM
                                   (PROTEGES) n'est jamais remplacée.
  p/<slug>.html                    président, gérant, directeur général ou directeur général
                                   délégué au registre ; aucun autre mandataire
  _build/auto/manifeste.json       inventaire de ce qui a été généré et des refus

Règles : aucune note, aucun rang, aucune donnée privée du CRM, aucune date de
naissance, aucune adresse personnelle, aucune coordonnée. Entité non diffusible
ou homonymie non résolue : pas de fiche.
"""
import json, os, re, glob, html, unicodedata, datetime, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch_profil_verifie as pv  # parcours « Revendiquer ce profil » et « Profil vérifié »

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUTO = os.path.join(ROOT, "_build", "auto")
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()

_MA = "Un conseil en fusions-acquisitions organise la cession ou l’acquisition : valorisation, recherche de contreparties, négociation, coordination des conseils. La taille des opérations suivies et la rémunération varient selon la maison."
_MA_Q = ["Quelles opérations comparables avez-vous conduites, et quand ?", "Quelle part de votre rémunération dépend du succès de l’opération ?", "Qui suivra le dossier au quotidien ?"]
_FONDS = "Un fonds ou une société d’investissement prend des participations, ou prête, dans des sociétés non cotées. Selon sa forme, il est géré par une société agréée par l’AMF ou investit ses fonds propres. Les tickets, la durée de détention et les frais varient selon l’investisseur."
_FONDS_Q = ["Quel est le ticket d’entrée et la durée de détention ?", "Quels frais s’appliquent, chaque année et sur la performance ?", "Quelles sorties avez-vous réalisées ?"]
CATS = {
    "mfo": {"label": "Multi-Family Offices",
            "metier": "Le métier de family office consiste à organiser le suivi du patrimoine et à coordonner les intervenants. Les services et les modes de rémunération varient selon la maison.",
            "questions": ["Quels sujets prenez-vous en charge directement ?", "Comment êtes-vous rémunérés par vos clients et les prestataires ?", "Quel suivi permet de voir l’ensemble du patrimoine ?"]},
    "cgp": {"label": "Conseillers en gestion de patrimoine (CGP)",
            "metier": "Le conseil en gestion de patrimoine part de la situation et des objectifs du client pour proposer une organisation et des placements. Le statut, les produits et la rémunération sont à comparer.",
            "questions": ["Quels statuts et habilitations couvrent votre intervention ?", "Comment êtes-vous rémunéré sur les solutions proposées ?", "Quels risques, frais et contraintes de sortie faut-il prévoir ?"]},
    "banques": {"label": "Banques et établissements de crédit",
            "metier": "Un établissement de crédit reçoit des dépôts et accorde des crédits sous agrément de l’Autorité de contrôle prudentiel et de résolution. Les services, les tarifs et la clientèle visée varient selon l’établissement.",
            "questions": ["Quels services votre agrément couvre-t-il en France ?", "Quels frais s’appliquent à la tenue de compte, au crédit et à la gestion ?", "Quel interlocuteur suivra la relation et avec quel pouvoir de décision ?"]},
    "notaires": {"label": "Notaires",
            "metier": "Le notaire est un officier public nommé par le garde des Sceaux. Il reçoit les actes authentiques et intervient notamment sur la transmission, la donation, le régime matrimonial et l’immobilier. Les émoluments des actes sont fixés par un tarif réglementé, les honoraires de conseil sont libres.",
            "questions": ["Quels actes relèvent du tarif réglementé et lesquels d’honoraires libres ?", "Qui suivra mon dossier au sein de l’office ?", "Comment travaillez-vous avec mon avocat et mon conseil patrimonial ?"]},
    "sgp": {"label": "Sociétés de gestion",
            "metier": "Une société de gestion de portefeuille gère des fonds ou des mandats pour le compte de ses clients, sous agrément de l’Autorité des marchés financiers. Les stratégies, les frais et les conditions de sortie varient selon la société et le fonds.",
            "questions": ["Quelles activités votre agrément AMF couvre-t-il ?", "Quels frais s’appliquent, à l’entrée, chaque année et sur la performance ?", "Quelle durée de blocage et quelles conditions de sortie faut-il prévoir ?"]},
    "experts-comptables": {"label": "Experts-comptables & auditeurs",
            "metier": "Un cabinet d’expertise comptable tient ou contrôle les comptes, conseille en fiscalité et en gestion. Certains interviennent aussi avant ou après une cession : évaluation, préparation de la transmission, due diligence. L’étendue de ces missions varie selon le cabinet.",
            "questions": ["Quelles missions de cession menez-vous vous-mêmes : évaluation, due diligence, accompagnement de la transmission ?", "Qui, dans le cabinet, suit ces missions et sur combien de dossiers par an ?", "Comment ces missions sont-elles facturées, au forfait, au temps passé ou au succès ?"]},
    "avocats": {"label": "Avocats d'affaires & fiscalistes",
            "metier": "Un cabinet d’avocats d’affaires conseille sur la structuration juridique et fiscale d’une opération : négociation, documentation, fiscalité de la cession. Les domaines, les équipes et les honoraires varient selon le cabinet.",
            "questions": ["Quels associés suivront le dossier ?", "Comment sont calculés les honoraires (forfait, temps passé, succès) ?", "Sur quelles opérations comparables le cabinet est-il intervenu ?"]},
    "banques-affaires": {"label": "Banques d'affaires (M&A)", "metier": _MA, "questions": _MA_Q},
    "boutiques-ma": {"label": "Boutiques M&A", "metier": _MA, "questions": _MA_Q},
    "fonds-pe": {"label": "Fonds de Private Equity & LBO", "metier": _FONDS, "questions": _FONDS_Q},
    "fonds-vc": {"label": "Fonds de Venture Capital", "metier": _FONDS, "questions": _FONDS_Q},
    "fonds-dette": {"label": "Fonds de dette", "metier": _FONDS, "questions": _FONDS_Q},
    "actifs-numeriques": {"label": "Actifs numériques",
            "metier": "Un prestataire de services sur crypto-actifs achète, vend, conserve ou gère des crypto-actifs pour ses clients. Depuis le règlement européen MiCA, il doit être agréé ; en France, l’agrément est délivré par l’Autorité des marchés financiers. Les services couverts, les frais et la conservation des actifs varient selon le prestataire.",
            "questions": ["Quels services votre agrément MiCA couvre-t-il ?", "Qui conserve mes crypto-actifs, et sont-ils séparés de vos propres actifs ?", "Quels frais s’appliquent à l’achat, à la vente, à la conservation et au retrait ?"]},
    "expatriation": {"label": "Expatriation & installation à l’étranger",
            "metier": "Un cabinet d’accompagnement à l’expatriation prépare le départ et l’installation : résidence fiscale, structures locales, démarches administratives, famille. L’étendue des services et la rémunération varient selon le cabinet.",
            "questions": ["Quels pays et quelles démarches prenez-vous en charge directement ?", "Avec quels avocats et fiscalistes travaillez-vous, en France et sur place ?", "Comment êtes-vous rémunérés ?"]},
    "immobilier-patrimonial": {"label": "Investissement immobilier",
            "metier": "Une agence ou un chasseur immobilier recherche, présente et négocie des biens pour ses clients. Les honoraires, le mandat et l’étendue de l’accompagnement varient selon la maison.",
            "questions": ["Quel type de mandat proposez-vous, et qui vous rémunère ?", "Quels biens comparables avez-vous vendus ou trouvés récemment ?", "Qui suivra la recherche au quotidien ?"]},
    "assurance-vie-lux": {"label": "Assurance-vie luxembourgeoise",
            "metier": "Un courtier ou une plateforme d’assurance-vie luxembourgeoise conseille et place des contrats auprès d’assureurs de droit luxembourgeois. Les assureurs, les frais et les supports accessibles varient selon l’intermédiaire.",
            "questions": ["Avec quels assureurs luxembourgeois travaillez-vous ?", "Quels frais s’appliquent à l’entrée, chaque année et sur les supports ?", "Comment êtes-vous rémunérés par les assureurs et par vos clients ?"]},
    "hotels": {"label": "Hôtels",
            "metier": "Un hôtel de luxe accueille ses clients pour des séjours, avec des services sur place : restauration, spa, conciergerie. La distinction Palace est attribuée par Atout France, l’agence de développement touristique de l’État, à des hôtels cinq étoiles au caractère exceptionnel. Les tarifs, les conditions et les services varient selon la maison et la saison.",
            "questions": ["Quelles conditions s’appliquent à l’annulation et à l’acompte ?", "Quels services sont compris dans le tarif, et lesquels sont facturés à part ?", "Proposez-vous des séjours longs ou des résidences privées ?"]},
    "jets": {"label": "Aviation d'affaires",
            "metier": "Un exploitant d’aviation d’affaires transporte des passagers à la demande, sous certificat de transporteur aérien délivré par l’autorité de l’aviation civile. D’autres maisons vendent des cartes d’heures, de la propriété partagée ou gèrent l’avion d’un propriétaire. Les tarifs, la flotte et les conditions varient selon la maison.",
            "questions": ["Quel certificat de transporteur aérien couvre vos vols, et qui opère l’avion ?", "Comment le prix est-il calculé : heure de vol, positionnement, taxes, attente ?", "Quelles conditions s’appliquent en cas d’annulation ou de retard ?"]},
    "yachting": {"label": "Yachting",
            "metier": "Une maison de yachting loue, vend ou gère des yachts pour leurs propriétaires. Le courtier est en général rémunéré par une commission. Les frais d’exploitation d’un yacht (équipage, carburant, port, entretien) s’ajoutent au prix de location ou d’achat.",
            "questions": ["Qui vous rémunère sur la location ou la vente, et à quel taux ?", "Quels frais s’ajoutent au prix annoncé (carburant, port, avitaillement, pourboire) ?", "Qui gère l’équipage et l’entretien au quotidien ?"]},
    "voyages": {"label": "Voyages sur mesure",
            "metier": "Une agence de voyages sur mesure organise des séjours, réserve transports, hébergements et activités. En France, elle doit être immatriculée au registre Atout France et disposer d’une garantie financière. Les frais de service et les conditions d’annulation varient selon l’agence.",
            "questions": ["Êtes-vous immatriculés au registre Atout France, et avec quelle garantie financière ?", "Comment êtes-vous rémunérés : frais de service, commissions des hôtels ?", "Qui me répond pendant le voyage en cas de problème ?"]},
    "biographies": {"label": "Biographies & mémoire familiale",
            "metier": "Un biographe ou une maison de récits de vie recueille des souvenirs par entretiens, puis écrit et édite un livre ou un film pour la famille. Le nombre d’entretiens, la forme du livre et le prix varient selon la maison.",
            "questions": ["Combien d’entretiens prévoyez-vous, et qui écrit ?", "Qui garde les droits sur le texte et les enregistrements ?", "Quel est le prix total, impression comprise ?"]},
    "formations-transitions": {"label": "Formations & nouvelles perspectives",
            "metier": "Ces organismes proposent des formations, des retraites ou des programmes collectifs pour réfléchir à un nouveau projet. Le format, la durée, le prix et le public visé varient selon l’organisme.",
            "questions": ["Quel est le format, la durée et le prix total ?", "Qui sont les autres participants, et comment sont-ils choisis ?", "Que devient-on à la fin du programme : réseau, suivi, certificat ?"]},
    "intermediaires": {"label": "Intermédiaires & distribution de fonds",
            "metier": "Un intermédiaire sélectionne des fonds et les présente à des investisseurs, ou aide une société de gestion à lever des capitaux. Il est rémunéré par les sociétés de gestion, par l’investisseur ou par les deux. Le statut réglementaire et les fonds accessibles varient selon l’intermédiaire.",
            "questions": ["Sous quel statut réglementaire proposez-vous ces fonds ?", "Qui vous rémunère, et combien, sur chaque souscription ?", "Quels frais s’ajoutent aux frais du fonds lui-même ?"]},
    "philanthropie": {"label": "Philanthropie",
            "metier": "Une fondation ou un fonds de dotation reçoit des dons et des legs pour financer une cause d’intérêt général. Certaines fondations abritent les fondations de familles ou d’entrepreneurs et gèrent leurs dons. Les frais de gestion, la gouvernance et les causes soutenues varient selon la structure.",
            "questions": ["Pouvez-vous abriter une fondation familiale, et à partir de quel montant ?", "Quels frais de gestion prélevez-vous sur les dons ?", "Qui décide de l’usage des fonds, et comment en suis-je informé ?"]},
    "art-collection": {"label": "Art & objets de collection",
            "metier": "Une maison de ventes organise des ventes aux enchères d’œuvres et d’objets. En France, elle déclare son activité auprès du Conseil des maisons de vente. Les frais acheteur et vendeur, l’expertise et les délais de paiement varient selon la maison.",
            "questions": ["Quels frais s’appliquent au vendeur et à l’acheteur ?", "Qui expertise l’objet, et avec quelle garantie ?", "Sous quel délai le vendeur est-il payé après la vente ?"]},
    "clubs-conciergeries": {"label": "Clubs & conciergeries",
            "metier": "Un club privé ou une conciergerie donne accès à des lieux, des événements ou des services sur demande, contre une cotisation ou un abonnement. Les conditions d’adhésion, le prix et l’étendue des services varient selon la maison.",
            "questions": ["Quelles sont les conditions d’adhésion et la cotisation ?", "Quels services sont compris, et lesquels sont facturés en plus ?", "Comment est-on joint, et dans quels délais ?"]},
}
# Fiches personnes retirées à la demande des intéressés (droit d'opposition, RGPD art. 21) : jamais recréées.
RETRAITS = {x["slug"] for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "auto", "retraits.json"), encoding="utf-8"))}
ORIAS_LIB = {"CIF": "Conseiller en investissements financiers", "COA": "Courtier d'assurance ou de réassurance", "COBSP": "Courtier en opérations de banque et en services de paiement", "MIOBSP": "Mandataire d'intermédiaire en opérations de banque et en services de paiement", "MOBSP": "Mandataire non exclusif en opérations de banque et en services de paiement", "MOBSPL": "Mandataire exclusif en opérations de banque et en services de paiement", "AGA": "Agent général d'assurance", "MA": "Mandataire d'assurance", "MIA": "Mandataire d'intermédiaire d'assurance", "ALPSI": "Agent lié de prestataire de services d'investissement", "CIP": "Conseiller en investissements participatifs", "IFP": "Intermédiaire en financement participatif"}
ACTIVITE_LIB = {"banque privée": "Banque privée", "financement d'acquisition": "Financement d’acquisition", "banque d'affaires": "Banque d’affaires"}
LIEN_LIB = {"a": "Registre ORIAS", "b": "Activité affichée", "c": "Opération publique", "d": "Classement public", "complement": "Classement public"}
# Mentions externes des fiches déjà publiées, par identifiant de fiche (voir _build/auto/pose_mentions.py).
_pm = os.path.join(AUTO, "mentions_externes.json")
MENTIONS = json.load(open(_pm, encoding="utf-8"))["fiches"] if os.path.exists(_pm) else {}
PARTICULES = {"de", "du", "des", "le", "la", "d", "van", "von", "den", "der"}
# Fiches existantes jamais remplacées : offre ou échange Annuaire au CRM (contrôle du 11 novembre 2026).
PROTEGES = {"myway-family-office", "norman-k", "ramify"}  # ramify : entretien publié le 8/12/2026
FONCTION_OK = re.compile(r"^(pr[ée]sident(?! du conseil de surveillance)|g[ée]rant|co-?g[ée]rant|directeur g[ée]n[ée]ral)", re.I)


def fonction_retenue(q):
    """Fiche personne seulement pour président, gérant, directeur général (délégué)."""
    return bool(FONCTION_OK.match((q or "").strip()))


def e(s):
    return html.escape(str(s), quote=True)


def fr_date(iso):
    y, m, d = (iso.split("-") + ["", ""])[:3]
    if d:
        return "%s %s %s" % ("1er" if int(d) == 1 else int(d), MOIS[int(m) - 1], y)
    return "%s %s" % (MOIS[int(m) - 1], y) if m else y


# Lettres ligaturées ou barrées que la décomposition Unicode ne ramène pas à l'ASCII : translittérées avant le passage en ASCII,
# sinon la lettre disparaît de l'adresse (« ÆTAS PATRIMOINE » donnait /f/tas-patrimoine).
TRANSLIT = str.maketrans({"Æ": "AE", "æ": "ae", "Œ": "OE", "œ": "oe", "ß": "ss", "Ø": "O", "ø": "o", "Ł": "L", "ł": "l", "Đ": "D", "đ": "d"})


def slugify(s):
    s = unicodedata.normalize("NFKD", s.translate(TRANSLIT)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s.replace("&", " ")).strip("-")


def norm(s):
    return re.sub(r"[^a-z]+", " ", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()).strip()


def nom_propre(s):
    out = []
    for i, w in enumerate(re.split(r"(\s+|-|')", (s or "").lower())):
        out.append(w if (w in PARTICULES and i) or not w.strip() or w in "-'" else w[:1].upper() + w[1:])
    return "".join(out).strip()


def nom_registre(prenom, nom):
    # Le nom d'état civil que le registre donne entre parenthèses n'est jamais affiché.
    nom = re.sub(r"\s*\(.*?\)\s*", " ", nom or "").strip()
    return nom_propre((prenom or "") + " " + nom)


def sans_prenom_double(prenom, nom):
    # Le registre range parfois le prénom dans le champ nom (« BENOIT PAILLET (PAILLET) » avec le prénom BENOIT) :
    # le prénom en tête du nom est retiré quand le nom entre parenthèses confirme le reste.
    m = re.match(r"^(.*?)\s*\((.*?)\)\s*$", nom or "")
    if m and prenom and norm(m.group(1)) == norm(prenom + " " + m.group(2)):
        return "%s (%s)" % (m.group(2).strip(), m.group(2).strip())
    # Le champ nom ne contient que le prénom (« CHRISTOPHE (LAUVERGEON) » avec le prénom CHRISTOPHE) : le seul nom de famille
    # donné par le registre est celui entre parenthèses, il est retenu pour ne pas afficher le prénom deux fois.
    if m and prenom and norm(m.group(1)) == norm(prenom) and norm(m.group(2)) and norm(m.group(2)) != norm(prenom):
        return "%s (%s)" % (m.group(2).strip(), m.group(2).strip())
    return nom


def sans_mandat_double(dirigeants):
    # Un même mandat saisi deux fois au registre (même personne, même qualité) n'est listé qu'une fois.
    vus, out = set(), []
    for p in dirigeants:
        k = (p.get("type"), norm(p.get("prenoms") or ""), norm(p.get("nom") or p.get("denomination") or ""), p.get("siren") or "", norm(p.get("qualite") or ""))
        if k in vus:
            continue
        vus.add(k)
        out.append(p)
    return out


def qualite(q):
    q = (q or "").strip()
    return "Mandataire, qualité non précisée au registre" if q in ("", "Autre") else q


def initiales(s):
    w = [x for x in re.split(r"[^A-Za-zÀ-ÿ0-9]+", s) if x and x.lower() not in PARTICULES and x != "&"]
    return "".join(x[0] for x in w[:2]).upper() or "·"


def src(label, url, date):
    """Mention de source affichée sous chaque champ."""
    lien = '<a href="%s" rel="noopener nofollow" target="_blank">%s</a>' % (e(url), e(label)) if url else e(label)
    return '<small class="fa-src">Source : %s, consulté le %s</small>' % (lien, fr_date(date))


def champ(dt, dd, source=""):
    return "<div><dt>%s</dt><dd>%s%s</dd></div>" % (e(dt), dd, source)


def categorie_classement(titre):
    """Titre du classement sans le millésime (« … - France - 2025 », « … - Classement 2026 - … »)."""
    return re.sub(r"\s+-\s+(?:Classement\s+)?20\d\d(?=\s+-\s+|$)", "", titre).strip()


def bloc_mentions(ms):
    """Mentions externes (méthode 02) : reconnaissances de tiers, datées et liées, sans rang ni texte recopié.
    Bas de fiche seulement : jamais dans le titre, le badge, la description, le JSON-LD ou le tri."""
    if not ms:
        return ""
    jma = lambda iso: "%s/%s/%s" % tuple(reversed(iso.split("-")))
    def li(m):
        return ('<li><span style="text-align:left">Cité dans les classements publics %s (%s, édition %s), consulté le %s</span> <a href="%s" rel="noopener nofollow" style="white-space:nowrap" target="_blank">Voir le classement</a></li>'
                % (e(m["source"]), e(categorie_classement(m["classement"])), e(m["edition"]), jma(m["consulte_le"]), e(m["url"])))
    liste = '<ul class="fa-people fa-mentions">%s</ul>' % "".join(li(m) for m in ms)
    if len(ms) > 3:
        eds = sorted({m["edition"] for m in ms})
        ed = ("éditions " + " et ".join(eds)) if len(eds) > 1 else ("édition " + eds[0])
        dates = sorted({m["consulte_le"] for m in ms})
        liste = '<p>Cité dans %d classements publics %s (%s), consultés le %s.</p><details><summary>Voir les classements</summary>%s</details>' % (len(ms), e(ms[0]["source"]), ed, jma(dates[-1]), liste)
    return ('<section aria-labelledby="fa-mentions" id="mentions-externes"><h2 class="pv-section-title" id="fa-mentions">Mentions externes.</h2>%s'
            '<p class="pv-source-note">Ces mentions sont des reconnaissances de tiers. Elles n’entrent pas dans le classement de l’Annuaire, fondé sur l’activité documentée.</p></section>') % liste


def head(titre, desc, canon, noindex, base_style, jsonld):
    return """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8"/>
<meta content="width=device-width, initial-scale=1.0" name="viewport"/>
<title>%s | L’Annuaire de l’Exit</title>
<meta content="%s" name="description"/>
<meta content="%s · L’Annuaire de l’Exit" property="og:title"/>
<meta content="%s" property="og:description"/>
<meta content="%s" property="og:url"/>
<link href="%s" rel="canonical"/>%s
<style>%s</style>
<script type="application/ld+json">%s</script>
<link href="/assets/annuaire-navigation.css?v=20260915" rel="stylesheet"/>
<meta content="origin" name="referrer"/>
<script defer="" src="/assets/annuaire-mesure.js?v=20261013"></script>
<link href="/assets/maison/profil-commun.css?v=20261006-common" rel="stylesheet"/><link href="/assets/site/site.css?v=20261013-2" rel="stylesheet"/><script defer="" src="/assets/site/site.js?v=20261013-2"></script><link href="/apple-touch-icon.png" rel="apple-touch-icon"/><link href="/favicon.ico" rel="icon"/><link href="/favicon.svg" rel="icon" type="image/svg+xml"/><meta content="https://www.exit.club/og-image.png" property="og:image"/><meta content="summary_large_image" name="twitter:card"/><link as="font" crossorigin="" href="/assets/mercury/font-6.woff2" rel="preload" type="font/woff2"/><link href="/assets/maison/fiche-visuelle.css?v=20261020-comparison" rel="stylesheet"/><link href="/assets/maison/fiche-auto.css?v=20261111" rel="stylesheet"/></head>
<body class="profile-page profile-visual-v2 fiche-auto" data-profile-design="auto-20261111">
<div class="wrap">
<div class="top">
<a class="mark" href="/" style="text-decoration:none;color:var(--ink)"><i>exit</i><b>.club</b></a>
<div style="display:flex;align-items:center;gap:22px">
<a href="/annuaire" style="font-size:13.5px;color:var(--muted);text-decoration:none">L’Annuaire de l’Exit</a>
<a href="https://tally.so/r/wADNZN" rel="noopener" style="font-size:13px;font-weight:600;color:var(--paper);background:var(--accent);padding:9px 16px;border-radius:999px;text-decoration:none" target="_blank">Rejoindre</a>
</div>
</div>
""" % (e(titre), e(desc), e(titre), e(desc), e(canon), e(canon), '\n<meta content="noindex, nofollow" name="robots"/>' if noindex else "", base_style, jsonld)


PIED = """</div>
<nav aria-label="Informations légales" class="ec-legal-nav"><a href="/confidentialite">Confidentialité</a><a href="/cgu">CGU et mentions légales</a><button data-cookie-preferences="" type="button">Préférences cookies</button></nav></body>
</html>
"""


def fiche_maison(r, slug, apercu, personnes, base_style):
    c = CATS[r["categorie"]]
    d = r["consulte_le"]
    nom = r["nom_usuel"]
    reg = lambda: src("Annuaire des entreprises (registres SIRENE et RNE)", r["registre_url"], d)
    ident = [champ("Dénomination", e(r["denomination"]), reg())]
    if r.get("enseigne") and norm(r["enseigne"]) != norm(r["denomination"]):
        ident.append(champ("Enseigne", e(r["enseigne"]), reg()))
    ident.append(champ("Forme juridique", e(r["forme"]) if r.get("forme") else "Non renseignée", reg() if r.get("forme") else ""))
    ident.append(champ("SIREN", e("%s %s %s" % (r["siren"][:3], r["siren"][3:6], r["siren"][6:])), reg()))
    if r["categorie"] == "experts-comptables" and r.get("naf") == "69.20Z":
        ident.append(champ("Activité principale (NAF)", "69.20Z · Activités comptables", reg()))
    ident.append(champ("Création", e(fr_date(r["creation"])) if r.get("creation") else "Non renseignée", reg() if r.get("creation") else ""))
    ident.append(champ("Ville du siège", e(nom_propre(r["ville"])) if r.get("ville") else "Non renseignée", reg() if r.get("ville") else ""))
    ident.append(champ("Statut", "Active au registre" if r["actif"] else "Cessée au registre", reg()))

    lignes, deja_pp = [], []
    for p in r["dirigeants"]:
        if p["type"] == "pp":
            # Même personne saisie deux fois au registre avec plus ou moins de prénoms (« CAMILLE » et « CAMILLE HERVE YVES »),
            # même nom et même qualité : une seule ligne affichée.
            k = (norm(p.get("prenoms") or ""), norm(re.sub(r"\(.*?\)", " ", p.get("nom") or "")), norm(p.get("qualite") or ""))
            if any(k[1:] == z[1:] and ((k[0] + " ").startswith(z[0] + " ") or (z[0] + " ").startswith(k[0] + " ")) for z in deja_pp):
                continue
            deja_pp.append(k)
        if p["type"] == "pp":
            pers = next((x for x in personnes if x["cle"] == (r["siren"], norm(p["prenoms"] or "") + "|" + norm(p["nom"] or ""))), None)
            pr0 = re.split(r"[ ,]+", (p["prenoms"] or "").strip())[0]
            n = pers["nom"] if pers else nom_registre(pr0, sans_prenom_double(pr0, p["nom"]))
            lab = '<a href="/p/%s">%s</a>' % (pers["slug"], e(n)) if pers and pers.get("slug") else e(n)
        else:
            lab = e(p.get("denomination") or "Personne morale") + " <span class=\"fa-pm\">(personne morale)</span>"
        lignes.append("<li><b>%s</b><span>%s</span></li>" % (lab, e(qualite(p["qualite"]))))
    dirig = ('<ul class="fa-people">%s</ul>%s' % ("".join(lignes), reg())) if lignes else '<p class="fa-vide">Non renseigné au registre consulté.</p>'

    o = r.get("orias") or {}
    am = r.get("amf")
    ac = r.get("acpr")
    on = r.get("office_notarial")
    if ac:
        # Banque : inscription lue au registre REGAFI de l'ACPR (établissement de crédit ou succursale), SIREN publié par l'ACPR.
        s_ac = src("ACPR, registre REGAFI", ac["url"], d)
        serv = "".join("<li><span>%s</span></li>" % e(k["libelle"]) for k in (ac.get("services_investissement") or []) + (ac.get("activites_directive_bancaire") or []) if k.get("libelle"))
        mm = ac.get("maison_mere") or {}
        regl = '<dl class="pv-condition-list">%s%s%s%s%s%s%s%s</dl>%s' % (
            champ("Registre ACPR", e(ac["famille"].replace("'", "’")), s_ac),
            champ("Dénomination au registre ACPR", e(ac["denomination"]), s_ac),
            champ("SIREN publié par l’ACPR", e("%s %s %s" % (r["siren"][:3], r["siren"][3:6], r["siren"][6:])), s_ac),
            champ("Catégorie", e(" · ".join(ac.get("sous_categorie") or [])), s_ac) if ac.get("sous_categorie") else "",
            champ("Code interbancaire (CIB)", e(", ".join(ac.get("cib") or [])), s_ac) if ac.get("cib") else "",
            champ("Autorisation depuis le", e(fr_date(ac["date_debut"])), s_ac) if ac.get("date_debut") else "",
            champ("Établissement d’origine", e("%s (%s)" % (mm.get("denomination"), nom_propre(mm.get("pays") or ""))), s_ac) if mm.get("denomination") else "",
            champ("Retrait d’agrément", "Procédure en cours selon le registre", s_ac) if ac.get("retrait_en_cours") else "",
            ('<p class="pv-source-note">Services déclarés au registre :</p><ul class="fa-people">%s</ul>%s' % (serv, s_ac)) if serv else "")
    elif on:
        # Société d'exercice notarial : fait lu au registre des entreprises. La nomination par arrêté n'est pas vérifiée,
        # et aucun titre professionnel n'est attribué à une personne.
        s_on = src("Annuaire des entreprises (registres SIRENE et RNE)", on["url"], d)
        mention = lambda x: bool(re.search(r"nota[ir]", norm(x or "")))
        if on.get("forme_code") == "6565":
            nature = "Société civile professionnelle de notaires (catégorie juridique du registre)"
        elif mention(r["denomination"]):
            nature = "Société d’activités juridiques dont la dénomination porte la mention de notaire"
        elif mention(r.get("enseigne")):
            nature = "Société d’activités juridiques dont l’enseigne au registre porte la mention de notaire"
        else:
            nature = "Société d’activités juridiques dont le sigle au registre porte la mention de notaire"
        regl = '<dl class="pv-condition-list">%s%s</dl><p class="fa-vide">Arrêté de nomination, office et chambre de rattachement : non renseignés.</p>' % (
            champ("Office notarial", e(nature), s_on),
            champ("Activité déclarée", e("Activités juridiques (NAF %s)" % on["naf"]), s_on) if on.get("naf") else "")
    elif r["categorie"] == "avocats":
        # Cabinet d'avocats : barreau affiché seulement s'il est sourcé (annuaire de l'Ordre ou mentions légales du site officiel). Pas de lecture ORIAS.
        ba = r.get("barreau")
        if ba and ba.get("sources"):
            regl = '<dl class="pv-condition-list">%s</dl>' % champ("Barreau", e(ba["texte"]), "".join(src(y["label"], y["url"], y["date"]) for y in ba["sources"]))
        else:
            regl = '<p class="fa-vide">Inscription au barreau : non renseignée.</p>'
    elif am:
        # Société de gestion de portefeuille : agrément lu dans la base GECO de l'AMF.
        s_amf = src("AMF, base GECO", am["url"], d)
        acts = "".join("<li><span>%s</span></li>" % e(k["libelle"]) for k in am.get("activites") or [])
        regl = '<dl class="pv-condition-list">%s%s%s</dl>%s' % (
            champ("Agrément AMF", "Société de gestion de portefeuille · N° %s" % e(am["numero"]), s_amf),
            champ("Date d’agrément", e(fr_date(am["date_agrement"])), s_amf) if am.get("date_agrement") else "",
            champ("Statut de l’agrément", e(am["statut"]), s_amf) if am.get("statut") else "",
            ('<ul class="fa-people">%s</ul>%s' % (acts, s_amf)) if acts else "")
    elif o.get("inscrit"):
        cats = "".join("<li><b>%s</b><span>%s · %s le %s</span></li>" % (e(k["code"]), e(ORIAS_LIB.get(k["code"], k["libelle"])), "inscrit" if k["etat"] == "Inscrit" else e(k["etat"].lower()), e(k["date"])) for k in o["categories"])
        regl = '<dl class="pv-condition-list">%s</dl>%s' % (
            champ("ORIAS", "N° %s%s" % (e(o["numero"]), " · " + e(o["etat"].lower()) if o.get("etat") else ""), src("Registre ORIAS", o["url"], d)),
            ('<ul class="fa-people">%s</ul>%s' % (cats, src("Registre ORIAS", o["url"], d))) if cats else "")
    elif r.get("orias_site"):
        # Un numéro publié sur le site peut appartenir à une autre entité (filiale, partenaire) : il n'est pas attribué à ce SIREN.
        pu = next(iter(r["orias_site"].values()))
        regl = '<p class="fa-vide">Aucune inscription retrouvée sous ce SIREN au <a href="%s" rel="noopener nofollow" target="_blank">registre ORIAS</a> le %s. Le site de la maison mentionne des inscriptions ORIAS, qui peuvent être portées par d’autres entités.%s</p>' % (e(o.get("url") or "https://www.orias.fr/"), fr_date(d), src("site officiel de la maison", pu, d))
    else:
        regl = '<p class="fa-vide">Aucune inscription retrouvée sous ce SIREN au <a href="%s" rel="noopener nofollow" target="_blank">registre ORIAS</a> le %s. %s</p>' % (e(o.get("url") or "https://www.orias.fr/"), fr_date(d), "Inscription au tableau de l’Ordre des experts-comptables : non vérifiée par cette fiche." if r["categorie"] == "experts-comptables" else "Agrément AMF, barreau ou chambre : non renseigné.")

    # Experts-comptables : lien documenté avec la cession (décision de Louis du 12 novembre 2026, 22h). Chaque preuve est datée et liée.
    lc = r.get("lien_cession")
    lien = ""
    if lc and lc.get("preuves"):
        lis = "".join(champ(LIEN_LIB.get(p.get("critere"), "Preuve"), e(p["texte"]) + ((" « %s »" % e(p["extrait"])) if p.get("extrait") else ""), src(p["label"], p["url"], p.get("date") or d)) for p in lc["preuves"])
        lien = '<section aria-labelledby="fa-cession" id="lien-cession"><h2 class="pv-section-title" id="fa-cession">Lien avec la cession.</h2><dl class="pv-condition-list">%s</dl><p class="pv-source-note">Ce cabinet figure dans l’Annuaire parce qu’un lien avec la cession est documenté par la source citée. Ce lien ne dit rien de la qualité du conseil et n’entre pas dans le classement d’activité.</p></section>' % lis
    # Banques : activités décrites par la banque (critère validé par Louis le 13 novembre 2026). Chaque extrait est daté et lié.
    ab = r.get("activites")
    if ac and ab and ab.get("preuves"):
        # Extrait repris tel quel ; un fragment de phrase est signalé par des points de suspension.
        cite = lambda x: ("… " if x[:1].islower() else "") + re.sub(r"\s+([.,])", r"\1", x) + ("" if re.search(r"[.!?…]$", x) else " …")
        lis = "".join(champ(ACTIVITE_LIB[p["categorie"]], "« %s »" % e(cite(p["extrait"])), src(p.get("label") or "site officiel de la banque", p["url"], p.get("relu_le") or p["date_lecture"])) for k in ab["categories"] for p in ab["preuves"] if p["categorie"] == k)
        lien = '<section aria-labelledby="fa-activites" id="activites-banque"><h2 class="pv-section-title" id="fa-activites">Activités décrites par la banque.</h2><dl class="pv-condition-list">%s</dl>%s<p class="pv-source-note">Cette banque figure dans l’Annuaire parce qu’une activité de banque privée, de financement d’acquisition ou de banque d’affaires est décrite par la source citée. Cette mention ne dit rien de la qualité du service et n’entre pas dans le classement d’activité.</p></section>' % (lis, ('<p class="pv-source-note">%s</p>' % e(ab["precision"])) if ab.get("precision") else "")
    # Notaires : texte propre à l'office décrivant son travail sur le droit utile au cédant (critère validé par Louis le
    # 14 novembre 2026). Chaque extrait est repris tel quel, daté et lié à sa page.
    ln = r.get("lien_cedant")
    if on and ln and ln.get("preuves"):
        lis = "".join(champ("Activité décrite par l’office", "« %s »" % e(p["extrait"].strip()), src(p.get("label") or "site officiel de l’office", p["url"], p.get("date") or d)) for p in ln["preuves"])
        lien = '<section aria-labelledby="fa-cession" id="lien-cession"><h2 class="pv-section-title" id="fa-cession">Lien avec la cession.</h2><dl class="pv-condition-list">%s</dl><p class="pv-source-note">Cet office figure dans l’Annuaire parce que son site officiel décrit, par un texte qui lui est propre, un travail utile au cédant : droit des sociétés, cession de titres ou de fonds de commerce, pacte Dutreil, donation avant cession, transmission d’entreprise ou patrimoine du dirigeant. Cette mention ne dit rien de la qualité du conseil et n’entre pas dans le classement d’activité.</p></section>' % lis
    rs = r.get("raison")
    raison = ('%s%s' % (e(rs["texte"]), src(rs["label"], rs["url"], rs.get("date") or d))) if rs else "Rubrique issue du recensement initial de l’Annuaire. Justification publique non renseignée."
    liens = []
    if r.get("site"):
        liens.append(champ("Site officiel", '<a href="%s" rel="noopener nofollow" target="_blank">%s</a>' % (e(r["site"]), e(re.sub(r"^https?://(www\.)?|/$", "", r["site"]))), src("site officiel de la maison", r.get("site_source") or (r.get("siren_source") or {}).get("url") or r["site"], r.get("site_consulte_le") or d)))
    else:
        liens.append(champ("Site officiel", "Non renseigné"))
    if r.get("linkedin"):
        liens.append(champ("LinkedIn", '<a href="%s" rel="noopener nofollow" target="_blank">Page de la maison</a>' % e(r["linkedin"]["url"]), src("lien publié sur le site officiel", r["linkedin"]["source"], r.get("site_consulte_le") or d)))
    else:
        liens.append(champ("LinkedIn", "Non renseigné"))

    url_pub = "https://www.exit.club/f/%s" % slug
    canon = url_pub
    corr = "mailto:louis@exit.club?subject=" + e("Fiche %s · correction" % slug).replace(" ", "%20")
    claim = pv.lien(slug, "maison", maison=nom, dom=pv.dom_site(r.get("site")))
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "Organization", "name": nom, "legalName": r["denomination"], "url": url_pub, **({"sameAs": [r["site"]]} if r.get("site") else {})}, ensure_ascii=False)
    desc = "%s : fiche générée à partir de sources publiques (%s). Rubrique %s de L’Annuaire de l’Exit." % (nom, "registre, AMF" if r.get("amf") else "registre, ACPR, site officiel" if r.get("acpr") else "registre, barreau, site officiel" if r["categorie"] == "avocats" else "registre, site officiel de l’office" if r.get("office_notarial") else "registre, ORIAS, site officiel", c["label"])
    h = head("%s · %s" % (nom, c["label"]), desc, canon, apercu, base_style, jsonld)
    av = '<p class="fa-apercu">Aperçu interne · cette maison a déjà une fiche publiée (<a href="/f/%s">/f/%s</a>), qui n’est pas modifiée.</p>' % (slug, slug) if apercu else ""
    lg = r.get("_logo")
    if isinstance(lg, dict) and lg.get("src") and os.path.exists(os.path.join(ROOT, lg["src"].lstrip("/"))):
        logo = '<div class="pv-brand-logo%s"><img alt="" decoding="async" src="%s"/></div>' % (" is-dark" if lg.get("dark") else "", e(lg["src"]))
    else:
        logo = '<div aria-hidden="true" class="pv-brand-logo pv-brand-initials">%s</div>' % e(initiales(nom))
    if r.get("_actus"):
        activite = '<ul class="fa-people">%s</ul><small class="fa-src">Source : articles de L’Annuaire de l’Exit, chacun avec ses sources</small>' % "".join('<li><b><a href="%s">%s</a></b><span>%s</span></li>' % (e(a["url"]), e(a["titre"]), fr_date(a["date"])) for a in r["_actus"][:8])
    else:
        activite = '<p class="fa-vide">Aucune opération ni actualité publique datée n’est rattachée à cette maison dans l’Annuaire à ce jour. Une information absente n’est pas une absence d’activité.</p>'
    liste = "".join('<li><b><a href="/p/%s">%s</a></b><span>%s</span></li>' % (x["slug"], e(x["nom"]), e(x["fonction"])) for x in personnes if x["siren"] == r["siren"] and x.get("slug"))
    body = """<div class="crumb"><a href="/annuaire">L’Annuaire de l’Exit</a> · <a href="/annuaire#{cat}">{label}</a></div>
<main class="pv-main pv-house-summary fa-main" data-category="{cat}" data-fiche-auto="maison" id="fiche-visuelle">{av}
<header class="pv-identity"><div class="pv-brand">{logo}<div><h1>{nom}</h1><a class="pv-category" href="/annuaire?metier={cat}">{label}</a></div></div><div class="ec-claim-box"><p class="pv-status">Profil référencé</p><a class="ec-claim" data-ec-claim="" href="{claim}">Revendiquer ce profil</a></div></header>
<p class="fa-bandeau">Fiche générée à partir de sources publiques · non relue par la maison · consultée le {date}</p>
<div class="pv-information"><div>
<section aria-labelledby="fa-identite" id="identite"><h2 class="pv-section-title" id="fa-identite">Identité.</h2><dl class="pv-condition-list">{ident}</dl></section>
<section aria-labelledby="fa-dirigeants" id="dirigeants"><h2 class="pv-section-title" id="fa-dirigeants">Dirigeants légaux.</h2>{dirig}</section>
<section aria-labelledby="fa-statuts" id="statuts"><h2 class="pv-section-title" id="fa-statuts">Statuts réglementaires.</h2>{regl}</section>
<section aria-labelledby="fa-rubrique" id="rubrique"><h2 class="pv-section-title" id="fa-rubrique">Rubrique et raison du classement.</h2><dl class="pv-condition-list">{rub}{rai}</dl><p class="pv-source-note">{metier} Le référencement identifie un acteur. Il ne vaut ni note ni recommandation, et aucun paiement ne modifie un rang.</p></section>
{lien}<section aria-labelledby="fa-liens" id="liens"><h2 class="pv-section-title" id="fa-liens">Site officiel et LinkedIn.</h2><dl class="pv-condition-list">{liens}</dl></section>
<section aria-labelledby="fa-activite" id="activite"><h2 class="pv-section-title" id="fa-activite">Activité documentée.</h2>{activite}</section>
{pers}{mentions}</div>
<div><aside aria-labelledby="pv-compare-title" class="pv-compare" id="questions-avant-contact"><p class="pv-compare-label">Avant de prendre contact</p><h2 id="pv-compare-title">Trois questions utiles.</h2><ol>{q}</ol><a class="pv-secondary" href="/annuaire?metier={cat}">Voir les autres acteurs</a></aside>
<aside aria-labelledby="fa-nr" class="pv-compare fa-nonrenseigne" id="non-renseigne"><p class="pv-compare-label">Non renseigné</p><h2 id="fa-nr">Ce que cette fiche ne dit pas.</h2><ul><li>Spécialités</li><li>Clientèle</li><li>Ticket d’entrée</li><li>Frais</li><li>Équipe</li><li>Entretien</li></ul><p class="fa-cta-q">Vous représentez cette maison ?</p><div class="fa-ctas"><a class="pv-primary" href="{claim}">Revendiquer ce profil</a><a class="pv-secondary" href="/tarifs">{tarif}</a></div><p class="ec-sans-effet">Revendiquer et corriger ses faits est gratuit. {note}</p></aside></div></div>
<div class="pv-bottom"><a href="/annuaire?metier={cat}">Retour à la catégorie</a><p>Le référencement ne vaut pas recommandation de l’Exit Club.</p></div>
</main>
""".format(cat=r["categorie"], label=e(c["label"]), av=av, logo=logo, activite=activite, nom=e(nom), date=fr_date(d), ident="".join(ident), dirig=dirig, regl=regl,
           rub=champ("Rubrique", e(c["label"])), rai=champ("Raison", raison), metier=e(c["metier"]), liens="".join(liens), lien=lien,
           pers=('<section aria-labelledby="fa-personnes" id="personnes"><h2 class="pv-section-title" id="fa-personnes">Personnes de la maison.</h2><ul class="fa-people">%s</ul></section>' % liste) if liste else "",
           mentions=bloc_mentions(r.get("mentions_externes") or MENTIONS.get(slug)), q="".join("<li>%s</li>" % e(x) for x in c["questions"]), claim=claim, tarif=pv.TARIF, note=pv.NOTE)
    return h + body + PIED


def fiche_personne(p, r, slug_maison, base_style):
    d = r["consulte_le"]
    url = "https://www.exit.club/p/%s" % p["slug"]
    reg = src("Annuaire des entreprises (registre RNE)", r["registre_url"], d)
    corr = "mailto:louis@exit.club?subject=" + e("Fiche personne %s · corriger ou retirer" % p["slug"]).replace(" ", "%20")
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "Person", "name": p["nom"], "jobTitle": p["fonction"], "worksFor": {"@type": "Organization", "name": r["nom_usuel"]}, "url": url}, ensure_ascii=False)
    desc = "%s, %s de %s. Fiche générée à partir de sources publiques dans L’Annuaire de l’Exit." % (p["nom"], p["fonction"], r["nom_usuel"])
    h = head("%s · %s" % (p["nom"], r["nom_usuel"]), desc, url, False, base_style, jsonld)
    c = CATS[r["categorie"]]
    body = """<div class="crumb"><a href="/annuaire">L’Annuaire de l’Exit</a> · <a href="/annuaire#{cat}">{label}</a> · <a href="/f/{sm}">{maison}</a></div>
<main class="pv-main fa-main" data-fiche-auto="personne" id="fiche-visuelle">
<header class="pv-identity"><div class="pv-brand"><div aria-hidden="true" class="pv-brand-logo pv-brand-initials">{ini}</div><div><h1>{nom}</h1><a class="pv-category" href="/f/{sm}">{maison}</a></div></div><div class="ec-claim-box"><p class="pv-status">Profil référencé</p><a class="ec-claim" data-ec-claim="" href="{claim}">Revendiquer ce profil</a></div></header>
<p class="fa-bandeau">Fiche générée à partir de sources publiques · non relue par la personne · consultée le {date}</p>
<div class="pv-information"><div>
<section aria-labelledby="fa-role"><h2 class="pv-section-title" id="fa-role">Fonction et maison.</h2><dl class="pv-condition-list">{f}{m}{a}{i}</dl></section>
<section aria-labelledby="fa-ops"><h2 class="pv-section-title" id="fa-ops">Opérations documentées.</h2><p class="fa-vide">Aucune opération nominativement documentée dans l’Annuaire à ce jour. Une information absente n’est pas une absence d’activité.</p></section>
</div>
<div><aside class="pv-compare fa-nonrenseigne"><p class="pv-compare-label">Vos droits</p><h2>Cette fiche vous concerne ?</h2><p class="fa-cta-q">Elle ne contient que des informations professionnelles publiques. Vous pouvez la faire corriger ou retirer, gratuitement.</p><div class="fa-ctas"><a class="pv-primary" href="{claim}">Revendiquer ce profil</a><a class="pv-secondary" href="{corr}">Corriger ou retirer ma fiche</a></div><p class="ec-sans-effet">Revendiquer et corriger ses faits est gratuit. {note}</p></aside></div></div>
<div class="pv-bottom"><a href="/f/{sm}">Retour à la fiche de {maison}</a><p>Le référencement ne vaut pas recommandation de l’Exit Club.</p></div>
</main>
""".format(cat=r["categorie"], label=e(c["label"]), sm=slug_maison, maison=e(r["nom_usuel"]), ini=e(initiales(p["nom"])), nom=e(p["nom"]), date=fr_date(d),
           f=champ("Fonction", e(p["fonction"]), reg), m=champ("Maison", '<a href="/f/%s">%s</a>' % (slug_maison, e(r["nom_usuel"])), reg),
           a=champ("Date d’affiliation", "Non renseignée"), i=champ("Inscription réglementaire individuelle", "Non renseignée"), corr=corr,
           claim=pv.lien(p["slug"], "personne", maison=r["nom_usuel"], nom=p["nom"], dom=pv.dom_site(r.get("site"))), note=pv.NOTE)
    return h + body + PIED


def actualites_par_maison():
    """Articles déjà publiés sur le site qui citent une maison (lien /f/<slug>)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "actualites", "*.html"))):
        h = open(f, encoding="utf-8").read()
        t = re.search(r'<meta property="og:title" content="([^"]*)"', h)
        dt = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})"', h)
        if not t or not dt:
            continue
        for sl in set(re.findall(r'href="/f/([a-z0-9-]+)"', h)):
            out.setdefault(sl, []).append({"date": dt.group(1), "titre": html.unescape(t.group(1)), "url": "/actualites/" + os.path.basename(f)[:-5]})
    for v in out.values():
        v.sort(key=lambda x: x["date"], reverse=True)
    return out


def est_auto(h):
    return 'data-fiche-auto="maison"' in h


def main():
    base_style = re.search(r"<style>(.*?)</style>", open(os.path.join(ROOT, "f", "norman-k.html"), encoding="utf-8").read(), re.S).group(1)
    profils_js = open(os.path.join(ROOT, "assets", "annuaire", "profils.js"), encoding="utf-8").read()
    usuels = json.load(open(os.path.join(AUTO, "noms_usuels.json"), encoding="utf-8")) if os.path.exists(os.path.join(AUTO, "noms_usuels.json")) else []
    usuels = {norm(x): x for x in usuels}
    recs = [json.load(open(x, encoding="utf-8")) for x in sorted(glob.glob(os.path.join(AUTO, "donnees", "[0-9]*.json")))]
    houses = {h["slug"]: h for h in json.load(open(os.path.join(ROOT, "assets", "ecosysteme", "maison", "data.json"), encoding="utf-8"))["houses"]}
    actus = actualites_par_maison()
    ancien = json.load(open(os.path.join(AUTO, "manifeste.json"), encoding="utf-8")) if os.path.exists(os.path.join(AUTO, "manifeste.json")) else {"maisons": [], "personnes": []}
    manifeste = {"maisons": [], "personnes": [], "refus": [], "retraits": []}

    # Maisons retenues : actives, slug unique, fiche existante remplaçable.
    # Le slug d'une fiche déjà publiée ne change jamais, même si le nom affiché est corrigé.
    # Exception : adresses_changees.json (ancienne adresse fautive vers nouvelle adresse) ; l'ancienne adresse est redirigée dans vercel.json.
    pc = os.path.join(AUTO, "adresses_changees.json")
    change = json.load(open(pc, encoding="utf-8")) if os.path.exists(pc) else {}
    slug_fixe = {x["siren"]: change.get(x["slug"], x["slug"]) for x in ancien.get("maisons", [])}
    slugs, retenus = {}, []
    for r in recs:
        if not r["actif"]:
            manifeste["refus"].append({"maison": r["nom_usuel"], "motif": "entité cessée au registre"})
            continue
        slug = r.get("slug_existant") or slug_fixe.get(r["siren"]) or slugify(r["nom_usuel"])
        if slug in slugs:
            manifeste["refus"].append({"maison": r["nom_usuel"], "motif": "slug en doublon avec " + slugs[slug]})
            continue
        dest = os.path.join(ROOT, "f", slug + ".html")
        remplace = False
        if os.path.exists(dest):
            old = open(dest, encoding="utf-8").read()
            if not est_auto(old):
                if slug in PROTEGES or not pv.fiche_libre(old):
                    manifeste["refus"].append({"maison": r["nom_usuel"], "motif": "fiche existante revendiquée, vérifiée ou liée à une offre au CRM : non remplacée"})
                    continue
                if not r.get("slug_existant"):
                    manifeste["refus"].append({"maison": r["nom_usuel"], "siren": r["siren"], "motif": "slug déjà pris par une autre fiche, rapprochement non établi"})
                    continue
                hist = os.path.join(AUTO, "historique", "f", slug + ".html")
                os.makedirs(os.path.dirname(hist), exist_ok=True)
                if not os.path.exists(hist):
                    open(hist, "w", encoding="utf-8").write(old)
                remplace = True
            else:
                remplace = os.path.exists(os.path.join(AUTO, "historique", "f", slug + ".html"))
        slugs[slug] = r["nom_usuel"]
        r["_slug"], r["_remplace"] = slug, remplace
        r["_logo"] = (houses.get(slug) or {}).get("logo") or None
        r["_actus"] = actus.get(slug, [])
        retenus.append(r)

    # Personnes : président, gérant, directeur général (délégué) du registre. Homonymie entre maisons : pas de fiche.
    personnes, vus, memes = [], {}, {}
    for r in retenus:
        r["dirigeants"] = sans_mandat_double(r["dirigeants"])
        # Experts-comptables (lot du 12 novembre 2026) : fiches cabinets seulement. Les dirigeants du registre sont listés sur la fiche
        # du cabinet avec leur qualité exacte, sans fiche personne et sans titre professionnel non vérifié à l'Ordre.
        # Notaires (lot du 14 novembre 2026) : même règle, le titre de notaire n'étant vérifié pour aucune personne.
        sans_pers = r["categorie"] in ("experts-comptables", "notaires") or bool(r.get("sans_fiche_personne"))
        for p in r["dirigeants"]:
            if p["type"] != "pp" or not p.get("nom") or not p.get("prenoms"):
                continue
            toks = re.split(r"[ ,]+", p["prenoms"].strip())
            prenom = toks[0]
            # Prénom composé saisi avec une espace au registre (« JEAN- LOUIS ») : les deux parties sont réunies sur la fiche maison,
            # et aucune fiche personne n'est créée, le nom exact n'étant pas établi.
            coupe = prenom.endswith("-") and len(toks) > 1
            if coupe:
                prenom = prenom + toks[1]
            cle = (r["siren"], norm(p["prenoms"]) + "|" + norm(p["nom"]))
            fonction = qualite(p["qualite"])
            m = re.match(r"^(.*?)\s*\((.*?)\)\s*$", sans_prenom_double(prenom, p["nom"]))
            if m:
                # Deux noms au registre : le nom professionnel corroboré par une source publique est retenu,
                # sinon le nom hors parenthèse. Le nom entre parenthèses n'est jamais affiché.
                ok = [usuels[norm(prenom + " " + part)] for part in m.groups() if norm(prenom + " " + part) in usuels]
                nom = ok[0] if len(ok) == 1 else nom_propre(prenom + " " + m.group(1))
            else:
                brut = nom_propre(prenom + " " + p["nom"])
                nom = usuels.get(norm(brut), brut)
            incertain = (bool(m) and len(ok) != 1) or coupe
            x = {"cle": cle, "siren": r["siren"], "nom": nom, "fonction": fonction, "slug": slugify(nom) if fonction_retenue(p["qualite"]) and not incertain and not sans_pers else None}
            if x["slug"] in RETRAITS:  # fiche retirée à la demande de la personne : jamais recréée
                x["slug"] = None
            if sans_pers:
                pass
            elif coupe and fonction_retenue(p["qualite"]):
                manifeste["refus"].append({"personne": nom, "motif": "prénom composé mal saisi au registre : listée sur la fiche maison, pas de fiche personne"})
            elif incertain and fonction_retenue(p["qualite"]):
                manifeste["refus"].append({"personne": nom, "motif": "deux noms au registre, nom professionnel non corroboré par le site de la maison : listée sur la fiche maison, pas de fiche personne"})
            personnes.append(x)
            memes.setdefault((r["siren"], slugify(nom)), set()).add(cle)
            if x["slug"]:
                vus.setdefault(x["slug"], []).append(x)
    for s, lst in vus.items():
        refus = None
        if len({x["siren"] for x in lst}) > 1 or len(lst) > 1:
            refus = "homonymie ou mandats multiples non résolus"
        elif len(memes[(lst[0]["siren"], s)]) > 1:
            # Deux mandataires de la même maison portent le même prénom usuel et le même nom avec des prénoms différents au registre
            # (« NICOLAS » et « NICOLAS TREVETT ») : même personne ou homonyme, non établi.
            refus = "deux mandataires de même nom dans la maison, identité non résolue"
        elif re.search(r'"%s"|\b%s\b' % (re.escape(s), re.escape(lst[0]["nom"])), profils_js):
            refus = "personne déjà présente dans les profils publiés : pas de doublon"
        if refus:
            for x in lst:
                x["slug"] = None
            manifeste["refus"].append({"personne": lst[0]["nom"], "motif": refus})

    os.makedirs(os.path.join(ROOT, "p"), exist_ok=True)
    # Mode lot (ANNUAIRE_SIRENS=fichier d'entrées JSON ou liste de SIREN séparés par des virgules) : seules les maisons
    # de ce lot et leurs personnes sont écrites ; les autres fiches publiées et le reste du manifeste ne bougent pas.
    lot = os.environ.get("ANNUAIRE_SIRENS")
    if lot:
        lot = {e["siren"] for e in json.load(open(lot, encoding="utf-8"))} if os.path.exists(lot) else set(lot.split(","))
        retenus = [r for r in retenus if r["siren"] in lot]
    for r in retenus:
        slug = r["_slug"]
        dest = os.path.join(ROOT, "f", slug + ".html")
        open(dest, "w", encoding="utf-8").write(fiche_maison(r, slug, False, personnes, base_style))
        manifeste["maisons"].append({"slug": slug, "nom": r["nom_usuel"], "categorie": r["categorie"], "siren": r["siren"], "apercu": False, "remplace": r["_remplace"], "chemin": "f/%s.html" % slug, "crm": r.get("crm"), "orias": (r.get("orias") or {}).get("numero"), "amf": (r.get("amf") or {}).get("numero"), **({"acpr": ((r["acpr"].get("cib") or [None])[0])} if r.get("acpr") else {}), **({"office_notarial": True} if r.get("office_notarial") else {}), "opposition_prospection": r.get("opposition_prospection"), "consulte_le": r["consulte_le"]})
        for p in personnes:
            if p["siren"] == r["siren"] and p.get("slug"):
                open(os.path.join(ROOT, "p", p["slug"] + ".html"), "w", encoding="utf-8").write(fiche_personne(p, r, slug, base_style))
                manifeste["personnes"].append({"slug": p["slug"], "nom": p["nom"], "fonction": p["fonction"], "maison": slug, "siren": r["siren"], "chemin": "p/%s.html" % p["slug"]})

    if lot:
        manifeste["maisons"] = [x for x in ancien["maisons"] if x["siren"] not in lot] + manifeste["maisons"]
        manifeste["personnes"] = [x for x in ancien["personnes"] if x["siren"] not in lot] + manifeste["personnes"]
        manifeste["refus"] = ancien.get("refus", []) + [x for x in manifeste["refus"] if x.get("siren") in lot]
        manifeste["retraits"] = ancien.get("retraits", [])
        json.dump(manifeste, open(os.path.join(AUTO, "manifeste.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("mode lot :", len(retenus), "maisons écrites")
        pv.main()
        return
    # Fiches personnes qui ne sont plus produites (autres mandataires, retraits) : supprimées. Aperçus : supprimés.
    garde = {p["slug"] for p in manifeste["personnes"]}
    for f in glob.glob(os.path.join(ROOT, "p", "*.html")):
        sl = os.path.basename(f)[:-5]
        if sl not in garde and 'data-fiche-auto="personne"' in open(f, encoding="utf-8").read():
            os.remove(f)
            manifeste["retraits"].append({"personne": sl, "motif": "fonction hors président, gérant, directeur général, ou fiche non reconduite"})
    for f in glob.glob(os.path.join(ROOT, "annuaire-apercu", "f", "*.html")):
        os.remove(f)
    for d in (os.path.join(ROOT, "annuaire-apercu", "f"), os.path.join(ROOT, "annuaire-apercu")):
        if os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d)
    json.dump(manifeste, open(os.path.join(AUTO, "manifeste.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("maisons", len(manifeste["maisons"]), "dont remplacements", sum(m["remplace"] for m in manifeste["maisons"]), "· personnes", len(manifeste["personnes"]), "· refus", len(manifeste["refus"]), "· retraits", len(manifeste["retraits"]))
    pv.main()  # bouton « Revendiquer ce profil », liens méthodologie et tarifs sur toutes les fiches


if __name__ == "__main__":
    main()

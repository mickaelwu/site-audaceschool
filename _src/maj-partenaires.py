#!/usr/bin/env python3
"""Met à jour data/partenaires.json (tableau de bord des partenaires stratégiques).

SOURCE UNIQUE : iClosed (décision de Mickaël, 12 déc. 2026 : « compte sur iClosed sur tout »).
Plus de Close Operator.

RÈGLE (validée par Mickaël le 30 nov. 2026) :
  Le partenaire touche 500 € pour 3 600 € encaissés, au prorata de l'argent encaissé.
  Exemple : l'élève a payé 3 340 € -> 500 x 3 340 / 3 600 = 463,89 €.
  Argent encaissé = les paiements (transactions) notés dans iClosed par le closer.
  Une vente sans paiement noté = 0 € gagné (le reste est « en attente »).
  Jamais plus de 500 € par élève.

Entrée : un fichier JSON (ex. /tmp/iclosed.json), liste des leads des partenaires lus dans iClosed.
Seulement les personnes qui ont réservé un appel. Format de chaque élément :
  {"code": "AMAURY26",               # code du partenaire (utm_campaign, agenda du partenaire ou réponse « Source »)
   "email": "client@mail.com",        # pour dédoublonner (jamais publié)
   "telephone": "+33600000000",       # pour écarter les tests (jamais publié)
   "nom": "Prénom Nom",               # pour écarter les tests (jamais publié)
   "reserve_le": "2026-11-25T22:44",  # date de la réservation (heure de Paris)
   "vente": true,                     # résultat « Vente réalisée » dans iClosed
   "date_vente": "2026-11-28T17:00",  # date de l'appel de closing gagné
   "paiements": [{"date": "2026-11-28", "montant": 3340}]}   # transactions iClosed, en euros
Ce fichier contient des données de clients : il ne doit JAMAIS être mis dans ce dépôt (public).
Usage : python3 _src/maj-partenaires.py /tmp/iclosed.json
"""
import json, sys, re, datetime
from zoneinfo import ZoneInfo

PRIX = 3600.0                             # prix TTC de l'accompagnement
PRIME = 500.0                             # prime du partenaire pour PRIX encaissés
EXCLUS = {"THOMAS7", "ARTHUR63"}          # codes de test
TEL_TEST = {"+33695739669"}               # numéro de Mickaël (tests)
EMAIL_TEST = {"wu.micka@icloud.com", "micka@mickaelwu.com", "mickawuscale@gmail.com"}
NOM_TEST = re.compile(r"mick\w*[\s.]*(wu|business)", re.I)   # réservations de test de l'équipe
ALIAS = {"AMAURY": "AMAURY26"}            # un seul code par partenaire


def prime(montant):  # prime pour un montant encaissé, jamais plus de 500 € par élève
    return round(PRIME * min(max(montant, 0.0), PRIX) / PRIX, 2)


def prenom(code):
    p = re.sub(r"\d+$", "", code).capitalize()
    return p or code


def vide(code, pr=None):
    return {"code": code, "prenom": pr or prenom(code), "resa": 0, "resa_mois": 0, "ventes": 0, "ventes_mois": 0,
            "gagne": 0.0, "gagne_mois": 0.0, "en_attente": 0.0, "activite": []}


def tel(t):
    return re.sub(r"[^\d+]", "", t or "")


tz = ZoneInfo("Europe/Paris")
now = datetime.datetime.now(tz)
mois = now.strftime("%Y-%m")
fiches = json.load(open(sys.argv[1], encoding="utf8"))

# Un client = un e-mail (sinon un téléphone, sinon un nom) par partenaire, même s'il a réservé plusieurs fois.
leads = {}
for f in fiches:
    code = (f.get("code") or "").strip().upper()
    code = ALIAS.get(code, code)
    email = (f.get("email") or "").strip().lower()
    t = tel(f.get("telephone"))
    nom = (f.get("nom") or "").strip()
    if not code or code in EXCLUS or t in TEL_TEST or email in EMAIL_TEST or NOM_TEST.search(nom):
        continue
    cle = (code, email or t or nom.lower())
    l = leads.setdefault(cle, {"code": code, "reserve_le": "", "vente": False, "date_vente": "", "paiements": []})
    r = str(f.get("reserve_le") or "")[:16]
    if r and (not l["reserve_le"] or r < l["reserve_le"]):
        l["reserve_le"] = r
    if f.get("vente"):
        l["vente"] = True
        d = str(f.get("date_vente") or "")[:16]
        if d > l["date_vente"]:
            l["date_vente"] = d
    for pay in f.get("paiements") or []:
        x = {"date": str(pay["date"])[:10], "montant": float(pay["montant"])}
        if x["montant"] > 0 and x not in l["paiements"]:
            l["paiements"].append(x)

P = {}
for l in leads.values():
    p = P.setdefault(l["code"], vide(l["code"]))
    p["resa"] += 1
    if l["reserve_le"][:7] == mois:
        p["resa_mois"] += 1
    p["activite"].append({"d": l["reserve_le"], "t": "resa"})
    pays = sorted(l["paiements"], key=lambda x: x["date"])
    if not (l["vente"] or pays):
        continue
    # date de la vente = date de l'appel de closing gagné (sinon le 1er paiement)
    d = l["date_vente"] or (pays[0]["date"] + "T12:00" if pays else l["reserve_le"])
    p["ventes"] += 1
    if d[:7] == mois:
        p["ventes_mois"] += 1
    p["activite"].append({"d": d, "t": "vente"})
    # prime = seulement sur les paiements notés dans iClosed pour ce client
    paye = 0.0
    for pay in pays:
        avant = prime(paye)
        paye += pay["montant"]
        m = round(prime(paye) - avant, 2)
        if m <= 0:
            continue
        p["gagne"] += m
        if pay["date"][:7] == mois:
            p["gagne_mois"] += m
        p["activite"].append({"d": pay["date"] + "T12:00", "t": "paiement", "m": m})
    p["en_attente"] += round(PRIME - prime(paye), 2)

# ventes faites avant le suivi automatique (data/ventes-manuelles.json), validées à la main par Mickaël
try:
    man = json.load(open("data/ventes-manuelles.json", encoding="utf8")).get("partenaires", [])
except FileNotFoundError:
    man = []
for m in man:
    code = ALIAS.get(m["code"].upper(), m["code"].upper())
    p = P.setdefault(code, vide(code, m.get("prenom")))
    if m.get("prenom"):
        p["prenom"] = m["prenom"]
    n = m.get("ventes", 0)
    g = float(m["gagne_valide"])  # montant validé par Mickaël, obligatoire
    p["ventes"] += n
    p["resa"] += n
    p["gagne"] += g
    if m.get("mois") == mois:
        p["ventes_mois"] += n
        p["resa_mois"] += n
        p["gagne_mois"] += g
    if m.get("date"):
        for _ in range(n):
            p["activite"].append({"d": m["date"], "t": "vente"})

# les partenaires inscrits sans activité restent au classement (à 0)
try:
    for q in json.load(open("data/partenaires.json", encoding="utf8")).get("partenaires", []):
        c = ALIAS.get(q["code"].upper(), q["code"].upper())
        if c not in P and c not in EXCLUS:
            P[c] = vide(c, q.get("prenom"))
except FileNotFoundError:
    pass

for p in P.values():
    for k in ("gagne", "gagne_mois", "en_attente"):
        p[k] = round(p[k], 2)
    # garde-fous : impossible de gagner plus de 500 € par vente, ou d'avoir un montant négatif
    assert 0 <= p["gagne"] <= PRIME * p["ventes"] + 0.01, (p["code"], p["gagne"], p["ventes"])
    assert p["en_attente"] >= 0, (p["code"], p["en_attente"])
    p["activite"] = sorted(p["activite"], key=lambda e: e["d"], reverse=True)[:30]
out = {"maj": now.isoformat(timespec="minutes"), "mois": mois,
       "regle": "500 € pour 3 600 € encaissés, au prorata des paiements notés dans iClosed",
       "partenaires": sorted(P.values(), key=lambda p: (-p["ventes"], -p["resa"], p["code"]))}
json.dump(out, open("data/partenaires.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print(f"{len(P)} partenaires, {sum(p['resa'] for p in P.values())} réservations, "
      f"{sum(p['ventes'] for p in P.values())} ventes, {round(sum(p['gagne'] for p in P.values()), 2)} € gagnés, "
      f"{round(sum(p['en_attente'] for p in P.values()), 2)} € en attente de paiement")

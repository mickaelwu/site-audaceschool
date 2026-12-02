#!/usr/bin/env python3
"""Met à jour data/partenaires.json (tableau de bord des partenaires stratégiques).

RÈGLE (validée par Mickaël le 30 nov. 2026) :
  Le partenaire touche 500 € pour 3 600 € encaissés, au prorata de l'argent VRAIMENT encaissé.
  Exemple : l'élève a payé 3 340 € -> 500 x 3 340 / 3 600 = 463,89 €.
  Une vente « Gagné » dans le CRM sans paiement vérifié = 0 € gagné (le reste est « en attente »).
  Jamais plus de 500 € par élève.

Entrées :
  1. leads.json : liste des fiches du CRM (Close Operator, get_lead), pour tous les leads avec
     utmSource = "ambassadeur". Chaque élément peut être le résultat complet de get_lead
     ({"lead": ..., "calls": [...]}) ou seulement l'objet "lead".
  2. encaissements.json (facultatif mais nécessaire pour payer) : paiements VÉRIFIÉS par client,
     trouvés dans Whop, Stripe ou sur la banque (Pennylane). Format :
       {"email@client.com": [{"date": "2026-11-28", "montant": 3340, "source": "virement LegalPlace"}]}
     Ce fichier contient des données de clients : il ne doit JAMAIS être mis dans ce dépôt (public).
Usage : python3 _src/maj-partenaires.py /tmp/leads.json /tmp/encaissements.json
"""
import json, sys, re, datetime
from zoneinfo import ZoneInfo

PRIX = 3600.0                             # prix TTC de l'accompagnement
PRIME = 500.0                             # prime du partenaire pour PRIX encaissés
EXCLUS = {"THOMAS7", "ARTHUR63"}          # codes de test
TEL_TEST = {"+33695739669"}               # numéro de Mickaël (tests)
ALIAS = {"AMAURY": "AMAURY26"}            # un seul code par partenaire
VENTE = {"WON", "PLAN_IN_PROGRESS", "PLAN_PAID", "PLAN_DEPOSIT_PAID", "PLAN_OVERDUE"}

def prime(montant):  # prime pour un montant encaissé, jamais plus de 500 € par élève
    return round(PRIME * min(max(montant, 0.0), PRIX) / PRIX, 2)

def prenom(code):
    p = re.sub(r"\d+$", "", code).capitalize()
    return p or code

def vide(code, pr=None):
    return {"code": code, "prenom": pr or prenom(code), "resa": 0, "resa_mois": 0, "ventes": 0, "ventes_mois": 0,
            "gagne": 0.0, "gagne_mois": 0.0, "en_attente": 0.0, "activite": []}

tz = ZoneInfo("Europe/Paris")
now = datetime.datetime.now(tz)
mois = now.strftime("%Y-%m")
leads = json.load(open(sys.argv[1], encoding="utf8"))
enc = {}
if len(sys.argv) > 2:
    enc = {k.strip().lower(): v for k, v in json.load(open(sys.argv[2], encoding="utf8")).items()}

P = {}
for item in leads:
    l = item.get("lead", item)
    calls = item.get("calls") or []
    code = (l.get("utmCampaign") or "").strip().upper()
    code = ALIAS.get(code, code)
    if not code or code in EXCLUS or l.get("phone") in TEL_TEST:
        continue
    if (l.get("utmSource") or "").lower() != "ambassadeur":
        continue
    p = P.setdefault(code, vide(code))
    st = l.get("effectiveStatus") or l.get("status")
    booked = (l.get("callCount") or 0) > 0 or st not in ("POTENTIAL", "QUALIFIED", "DISQUALIFIED")
    if booked:
        p["resa"] += 1
        if (l.get("createdAt") or "")[:7] == mois:
            p["resa_mois"] += 1
        p["activite"].append({"d": (l.get("createdAt") or "")[:16], "t": "resa"})
    if st in VENTE or (l.get("dealCount") or 0) > 0:
        # date de la vente = date de l'appel de closing gagné (pas la date de réservation)
        won = [c.get("scheduledAt") or "" for c in calls if c.get("status") == "WON"]
        d = (sorted(won)[-1] if won else "") or l.get("closeDate") or l.get("iclosedUpdatedAt") or ""
        p["ventes"] += 1
        if d[:7] == mois:
            p["ventes_mois"] += 1
        p["activite"].append({"d": d[:16], "t": "vente"})
        # prime = seulement sur les paiements vérifiés de ce client
        paye = 0.0
        for pay in sorted(enc.get((l.get("email") or "").strip().lower(), []), key=lambda x: x["date"]):
            avant = prime(paye)
            paye += float(pay["montant"])
            m = round(prime(paye) - avant, 2)
            if m <= 0:
                continue
            p["gagne"] += m
            if pay["date"][:7] == mois:
                p["gagne_mois"] += m
            p["activite"].append({"d": pay["date"][:10] + "T12:00", "t": "paiement", "m": m})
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

for p in P.values():
    for k in ("gagne", "gagne_mois", "en_attente"):
        p[k] = round(p[k], 2)
    # garde-fous : impossible de gagner plus de 500 € par vente, ou d'avoir un montant négatif
    assert 0 <= p["gagne"] <= PRIME * p["ventes"] + 0.01, (p["code"], p["gagne"], p["ventes"])
    assert p["en_attente"] >= 0, (p["code"], p["en_attente"])
    p["activite"] = sorted(p["activite"], key=lambda e: e["d"], reverse=True)[:30]
out = {"maj": now.isoformat(timespec="minutes"), "mois": mois,
       "regle": "500 € pour 3 600 € encaissés, au prorata des paiements vérifiés",
       "partenaires": sorted(P.values(), key=lambda p: (-p["ventes"], -p["resa"], p["code"]))}
json.dump(out, open("data/partenaires.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print(f"{len(P)} partenaires, {sum(p['resa'] for p in P.values())} réservations, "
      f"{sum(p['ventes'] for p in P.values())} ventes, {round(sum(p['gagne'] for p in P.values()), 2)} € gagnés, "
      f"{round(sum(p['en_attente'] for p in P.values()), 2)} € en attente de paiement")

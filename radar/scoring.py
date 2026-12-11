# -*- coding: utf-8 -*-
"""Scoring multicritère : transforme des signaux publics en priorité commerciale lisible.

Chaque point attribué est accompagné du signal qui l'explique : un commercial doit pouvoir
lire POURQUOI une entreprise sort en tête, pas seulement son score.
"""
from datetime import date

EFFECTIFS_PME = {"03", "11", "12"}       # 6 à 49 salariés (codes Insee)
EFFECTIFS_TPE = {"01", "02"}             # 1 à 5 salariés


def mois_depuis(iso, aujourd_hui=None):
    aujourd_hui = aujourd_hui or date.today()
    a, m, j = (int(x) for x in iso.split("-"))
    return (aujourd_hui.year - a) * 12 + aujourd_hui.month - m - (1 if aujourd_hui.day < j else 0)


def scorer(e, aujourd_hui=None):
    """Renvoie (score, signaux). e : dict normalisé (voir collecte.normaliser)."""
    score, signaux = 0, []

    offres = int(e.get("offres_actives") or 0)
    if offres >= 10:
        score += 4; signaux.append(f"recrute fortement ({offres} offres actives)")
    elif offres >= 3:
        score += 3; signaux.append(f"recrute ({offres} offres actives)")
    elif offres >= 1:
        score += 2; signaux.append(f"{offres} offre(s) active(s)")

    try:
        mois = mois_depuis(e["date_creation"], aujourd_hui)
        if mois <= 12:
            score += 3; signaux.append(f"créée il y a {mois} mois")
        elif mois <= 24:
            score += 2; signaux.append(f"créée il y a {mois} mois")
        elif mois <= 36:
            score += 1; signaux.append(f"créée il y a {mois} mois")
    except (KeyError, ValueError, AttributeError):
        signaux.append("date de création inconnue")

    eff = e.get("tranche_effectif") or ""
    if eff in EFFECTIFS_PME:
        score += 2; signaux.append("6 à 49 salariés")
    elif eff in EFFECTIFS_TPE:
        score += 1; signaux.append("1 à 5 salariés")

    if not e.get("dirigeant_identifie"):
        score -= 1; signaux.append("dirigeant non identifié (contact plus difficile)")

    if offres and eff in EFFECTIFS_TPE | {"00", "NN", ""}:
        score += 1; signaux.append("recrute sans service RH probable")

    return score, signaux


def phrase_commerciale(e, signaux):
    """Une phrase d'accroche exploitable par un humain, à partir des signaux."""
    if not signaux:
        return ""
    cles = [s for s in signaux if not s.startswith(("dirigeant", "date"))][:3]
    return f"{e['nom']} : " + ", ".join(cles) + "." if cles else ""


def classer(entreprises, score_min=0, aujourd_hui=None):
    out = []
    for e in entreprises:
        s, sig = scorer(e, aujourd_hui)
        if s >= score_min:
            out.append(dict(e, score=s, signaux=sig, accroche=phrase_commerciale(e, sig)))
    return sorted(out, key=lambda x: (-x["score"], x["nom"]))

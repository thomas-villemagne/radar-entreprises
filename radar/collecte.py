# -*- coding: utf-8 -*-
"""Collecte sur API publiques françaises.

- API Recherche d'entreprises (data.gouv) : sans clé, entreprises actives par code NAF et département.
- API Offres d'emploi de France Travail (facultative) : OAuth2 client credentials, identifiants
  lus dans les variables d'environnement FT_CLIENT_ID / FT_CLIENT_SECRET, jamais dans le code.

Choix de confidentialité : on ne conserve pas le nom des dirigeants, seulement le fait qu'il soit
identifié. Le radar qualifie des entreprises, il ne constitue pas de fichier de personnes.
"""
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta

API_ENTREPRISES = "https://recherche-entreprises.api.gouv.fr/search"
FT_TOKEN = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=/partenaire"
FT_OFFRES = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"


def _get_json(url, params=None, headers=None, data=None, timeout=12):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=data, headers={"Accept": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        corps = r.read()
        return json.loads(corps) if corps else {}


def normaliser(brut):
    siege = brut.get("siege") or {}
    return {
        "siren": brut.get("siren", ""),
        "nom": brut.get("nom_complet", ""),
        "naf": brut.get("activite_principale", ""),
        "ville": siege.get("libelle_commune", ""),
        "departement": siege.get("departement", ""),
        "date_creation": brut.get("date_creation", ""),
        "tranche_effectif": brut.get("tranche_effectif_salarie") or "",
        "dirigeant_identifie": bool(brut.get("dirigeants")),
        "offres_actives": 0,
    }


def entreprises(codes_naf, departement, anciennete_max_mois=36, max_par_naf=100, pause=1.2):
    """Entreprises actives créées depuis moins de N mois, par code NAF."""
    limite = (date.today() - timedelta(days=anciennete_max_mois * 30)).isoformat()
    vus, out = set(), []
    for naf in codes_naf:
        page, n = 1, 0
        while n < max_par_naf:
            data = _get_json(API_ENTREPRISES, {"activite_principale": naf, "departement": departement,
                                                "date_creation_min": limite, "etat_administratif": "A",
                                                "per_page": 25, "page": page})
            res = data.get("results") or []
            for b in res:
                e = normaliser(b)
                if e["siren"] and e["siren"] not in vus:
                    vus.add(e["siren"]); out.append(e); n += 1
            if not res or page * 25 >= data.get("total_results", 0):
                break
            page += 1
            time.sleep(pause)
        time.sleep(pause)
    return out


def jeton_france_travail():
    cid, sec = os.environ.get("FT_CLIENT_ID"), os.environ.get("FT_CLIENT_SECRET")
    if not (cid and sec):
        return None
    corps = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": cid,
                                    "client_secret": sec, "scope": "api_offresdemploiv2 o2dsoffre"}).encode()
    return _get_json(FT_TOKEN, headers={"Content-Type": "application/x-www-form-urlencoded"},
                     data=corps).get("access_token")


def offres_actives(siren, jeton):
    """Nombre d'offres actives publiées par l'entreprise (0 si pas de jeton)."""
    if not jeton:
        return 0
    try:
        data = _get_json(FT_OFFRES, {"entreprise": siren, "range": "0-49"},
                         headers={"Authorization": f"Bearer {jeton}"}, timeout=8)
        return len(data.get("resultats") or [])
    except Exception:
        return 0

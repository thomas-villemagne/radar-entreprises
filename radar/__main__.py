# -*- coding: utf-8 -*-
"""Radar d'entreprises - repérer les PME qui ont un besoin maintenant.

  python -m radar --demo                         # données fictives, hors ligne
  python -m radar --departement 13 --naf 49.41A 52.10B
"""
import argparse
import csv
import json
import time
from pathlib import Path

from . import collecte, scoring

ICI = Path(__file__).resolve().parent


def exporter(cibles, dossier):
    dossier.mkdir(parents=True, exist_ok=True)
    champs = ["score", "nom", "siren", "naf", "ville", "offres_actives", "accroche", "signaux"]
    with open(dossier / "cibles.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter=";", extrasaction="ignore")
        w.writeheader()
        for c in cibles:
            w.writerow(dict(c, signaux=" | ".join(c["signaux"])))
    lignes = ["# Radar - cibles prioritaires", "", "| Score | Entreprise | Ville | Pourquoi |", "|---|---|---|---|"]
    lignes += [f"| {c['score']} | {c['nom']} | {c['ville']} | {', '.join(c['signaux'][:3])} |" for c in cibles]
    (dossier / "rapport.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--demo", action="store_true", help="données fictives, sans réseau")
    p.add_argument("--departement", default="13")
    p.add_argument("--naf", nargs="+", default=["49.41A", "52.10B", "52.29A"])
    p.add_argument("--score-min", type=int, default=4)
    p.add_argument("--sortie", default="sortie")
    a = p.parse_args(argv)

    t0 = time.time()
    if a.demo:
        ents = json.loads((ICI.parent / "donnees-demo" / "entreprises_fictives.json").read_text(encoding="utf-8"))["entreprises"]
    else:
        ents = collecte.entreprises(a.naf, a.departement)
        jeton = collecte.jeton_france_travail()
        for e in ents:
            e["offres_actives"] = collecte.offres_actives(e["siren"], jeton)
    cibles = scoring.classer(ents, a.score_min)
    exporter(cibles, Path(a.sortie))
    print(f"{len(ents)} entreprises analysées, {len(cibles)} cibles (score >= {a.score_min}) "
          f"en {time.time() - t0:.1f} s -> {a.sortie}/cibles.csv, {a.sortie}/rapport.md")
    for c in cibles[:5]:
        print(f"  {c['score']:>2}  {c['nom']:<32} {c['accroche']}")
    return cibles


if __name__ == "__main__":
    main()

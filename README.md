# Radar d'entreprises

**Repérer les PME qui ont un besoin maintenant, plutôt que prospecter à l'aveugle.**

Pipeline Python qui interroge des API publiques françaises, détecte des signaux d'achat (offres d'emploi actives, entreprise récente, taille) et produit une liste de cibles classées, chaque score étant expliqué en clair.

> Statut : **prototype**. Une première version (2026) a servi à cibler 209 entreprises des Bouches-du-Rhône et à livrer gratuitement un lot de 20 cibles qualifiées à un cabinet de conseil ; l'usage qu'il en a fait n'a pas été mesuré. Ce dépôt est une réécriture propre de cette version : données de démonstration **entièrement fictives**.

## Le problème

Une équipe commerciale de PME perd son temps sur des fichiers froids. Or une entreprise qui publie dix offres d'emploi ce mois-ci a un besoin visible : recrutement, organisation, outillage. Le signal est public ; personne ne le lit systématiquement.

## Fonctionnement

```
API Recherche d'entreprises ──► normalisation ──► + offres France Travail ──► scoring ──► cibles.csv
 (data.gouv, sans clé)            (sans nom de      (OAuth2, facultatif)       expliqué     rapport.md
                                   dirigeant)                                 point par point
```

| Signal | Points |
|---|---|
| Offres d'emploi actives : 1-2 / 3-9 / 10 et plus | +2 / +3 / +4 |
| Créée depuis moins de 12 / 24 / 36 mois | +3 / +2 / +1 |
| 6 à 49 salariés / 1 à 5 salariés | +2 / +1 |
| Recrute sans service RH probable | +1 |
| Dirigeant non identifié | -1 |

Chaque point produit une phrase : le commercial lit *pourquoi* une entreprise sort en tête.

## Essayer

```bash
python -m radar --demo                 # hors ligne, 20 entreprises fictives
python -m unittest discover -s tests   # 11 tests
python -m radar --departement 13 --naf 49.41A 52.10B   # données réelles (API publique)
```

Offres d'emploi réelles : créer un accès sur francetravail.io, puis définir `FT_CLIENT_ID` et `FT_CLIENT_SECRET` dans l'environnement. Aucun identifiant n'est stocké dans le code.

## Choix de conception

- **Python standard**, aucune dépendance : s'installe partout.
- **Pas de fichier de personnes** : le nom des dirigeants n'est jamais conservé, seulement le fait qu'il soit identifié.
- **Score explicable** plutôt qu'un modèle opaque : la règle se discute et s'ajuste avec l'équipe commerciale.

## Mon rôle

Cadrage du besoin commercial, choix des sources et des signaux, conception du scoring, pilotage de Claude qui a écrit le code, tests et livraison du premier lot.

## Limites et suites

- Les pondérations sont empiriques : à calibrer sur des rendez-vous réellement obtenus.
- Suites possibles : historisation hebdomadaire (nouvelles entrées), export vers un CRM, version no-code (Make).

Portfolio : [tom-multiservices.com/realisations](https://tom-multiservices.com/realisations/)

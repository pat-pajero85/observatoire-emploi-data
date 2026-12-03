# Le marché de l'emploi data en Pays de la Loire

Quelles compétences les entreprises de la région demandent-elles vraiment à un profil data, pour quels
métiers, à quel salaire et avec quelle expérience ? Et quelle part de ces offres un data analyst junior
couvre-t-il déjà ?

Projet personnel de **Patrick MWANIA MAZEMBE**, data analyst formé à la Wild Code School (IA et Big Data).

> **État du projet (décembre 2026) :** l'accès à l'API Offres d'emploi de France Travail est suspendu pour
> les nouveaux utilisateurs. Le projet s'appuie donc sur les statistiques officielles de l'API
> **Marché du travail** (offres, demandeurs d'emploi, tension par métier et territoire) et sur le référentiel
> **ROME 4.0** (compétences par métier) : [`src/collecte_marche.py`](src/collecte_marche.py). La chaîne
> d'analyse des annonces (`collecte.py`, `transformation.py`, `analyse.py`) est conservée, testée sur des
> offres fictives, pour le jour où cet accès sera rouvert.

## Questions

1. Combien d'offres data sont publiées en Pays de la Loire, pour quels métiers et dans quels départements ?
2. Quelles compétences techniques sont les plus demandées ?
3. Quels salaires sont annoncés, pour quels contrats et quelle expérience exigée ?
4. Quelle part des offres mon profil couvre-t-il, et quelles compétences dois-je apprendre en priorité ?

## Démarche

| Étape | Script | Ce qu'il fait |
|---|---|---|
| 1. Collecte | [`src/collecte.py`](src/collecte.py) | Interroge l'API Offres d'emploi v2 de France Travail : 5 départements × 10 mots-clés, pagination, gestion des limites de débit. Stocke chaque offre brute dans SQLite avec sa première et sa dernière date de collecte. |
| 2. Transformation | [`src/transformation.py`](src/transformation.py) | Classe les offres par famille de métier, convertit les salaires en brut annuel, repère 50 compétences dans le texte (expressions régulières testées), détecte le télétravail. |
| 3. Analyse | [`src/analyse.py`](src/analyse.py) | Indicateurs clés (`reports/resultats.json`), graphiques, exports CSV pour Power BI, couverture de mon profil et compétences à acquérir. |

Choix à noter :
- **Collecte quotidienne.** L'API ne renvoie que les offres actives. En la relançant chaque jour, on garde
  les offres retirées et on mesure leur durée en ligne.
- **Pièges du repérage de compétences.** « Tableau » (le logiciel) est distingué de « tableau de bord »,
  et « R » (une seule lettre) n'est retenu que dans un contexte de langage (« Python / R », « RStudio »).
  Ces cas sont couverts par les tests.
- **Salaires.** Les libellés mensuels et horaires sont convertis en annuel brut ; les valeurs aberrantes
  (salaire annuel saisi comme mensuel, par exemple) sont écartées.

**Outils :** Python (requests, pandas, matplotlib), SQLite, API REST avec OAuth2, expressions régulières,
pytest, Power BI.

## Lancer le projet

```bash
python -m venv mon_env
mon_env\Scripts\activate                 # Windows (macOS / Linux : source mon_env/bin/activate)
pip install -r requirements.txt

# Démonstration sans connexion, sur 80 offres fictives
python src/collecte.py --exemple
python src/transformation.py
python src/analyse.py
pytest -q

# Collecte réelle : identifiants francetravail.io dans un fichier .env (voir .env.example)
python src/collecte.py
```

L'inscription à l'API et la collecte automatique chaque jour sont expliquées dans le
[guide de démarrage](docs/01_demarrage.md).

## Structure

```text
src/        collecte (API), transformation, analyse, dictionnaire de compétences
tests/      tests unitaires et chaîne complète sur offres fictives (tests/fixtures)
reports/    résultats JSON, graphiques, exports Power BI
docs/       guide de démarrage
data/       base SQLite locale (non versionnée)
```

## Limites

- Seules les offres diffusées par France Travail et ses partenaires sont couvertes : une partie des
  recrutements passe par LinkedIn, les cabinets ou les sites des entreprises.
- Le repérage par mots-clés ne comprend pas le contexte (« SQL apprécié » compte comme « SQL exigé »).
  Une étape d'extraction par modèle de langage est prévue pour le comparer.
- Les salaires ne sont indiqués que sur une partie des offres.

## Données

[API Offres d'emploi](https://www.data.gouv.fr/dataservices/api-offres-demploi) de France Travail,
accessible gratuitement après inscription sur [francetravail.io](https://francetravail.io).

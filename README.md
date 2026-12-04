# Le marché de l'emploi data en Pays de la Loire

Combien d'offres pour les métiers de la data dans la région, pour quels métiers, où, avec quelle
concurrence ? Et vers quels postes un data analyst junior a-t-il intérêt à se tourner ?

Projet personnel de **Patrick MWANIA MAZEMBE**, data analyst formé à la Wild Code School (IA et Big Data),
construit sur les **statistiques officielles de France Travail** (API Marché du travail) et le référentiel
des métiers **ROME 4.0**.

## Résultats clés

*Offres publiées sur les 12 mois jusqu'au 2e trimestre 2026 ; demandeurs d'emploi (catégories A, B, C)
au 2e trimestre 2026 ; 9 métiers data du ROME 4.0.*

- **1 590 offres data en Pays de la Loire**, soit 2,25 offres pour 1 000 (France métropolitaine : 2,65).
- **Le marché data régional résiste mieux qu'ailleurs.** Depuis fin 2021, les offres data baissent de
  **5 %** dans la région, contre **21 %** en France métropolitaine et **14 %** pour l'ensemble des métiers
  de la région. Elles reculent toutefois de 18 % depuis leur pic de mi-2024.
- **Data engineer domine (550 offres)**, devant Chargé d'études (350), Data analyst (210) et Analyste
  décisionnel BI (200).
- **La concurrence varie fortement selon le métier.** Data analyst est le métier data le plus disputé :
  0,76 demandeur d'emploi par offre dans la région (1,42 en France). L'Analyste décisionnel BI ne compte que
  10 demandeurs pour 200 offres.
- **68 % des offres sont en Loire-Atlantique**, 13 % en Maine-et-Loire, 4 % en Mayenne.
- **86 % de CDI**, et un Bac+5 demandé dans 53 % des offres.
- **Recrutement jugé tendu** (4 à 5 sur 5) pour tous les métiers data de la région, davantage qu'au niveau
  national (2 à 4 sur 5).

| Évolution des offres | Où postuler ? |
|---|---|
| ![Évolution des offres data](reports/marche/evolution_offres_data.png) | ![Volume d'offres et adéquation avec mon profil](reports/marche/metiers_cibles.png) |

| Offres et demandeurs par métier | Offres par département |
|---|---|
| ![Offres et demandeurs par métier](reports/marche/offres_demandeurs_metiers.png) | ![Offres par département](reports/marche/offres_departements.png) |

**Conclusion pour un profil junior Python / SQL / Power BI :** le poste de Data analyst correspond le mieux
au profil (87 % des savoirs du ROME couverts) mais c'est le plus concurrencé. L'**Analyste décisionnel BI**
offre presque autant de postes, très peu de candidats et une bonne adéquation (64 %) : c'est la cible la
plus prometteuse. Data engineer recrute le plus, mais demande des compétences encore à acquérir (cloud,
Linux, Kafka, Java).

## Tableau de bord Power BI

Deux pages : le marché data en Pays de la Loire (chiffres clés, évolution, départements) et « Où postuler ? »
(volume d'offres × adéquation avec mon profil ; un clic sur un métier affiche ses savoirs ROME, couverts ou non).

| Le marché data en Pays de la Loire | Où postuler ? |
|---|---|
| ![Tableau de bord, page 1](reports/marche/dashboard_page1.png) | ![Tableau de bord, page 2](reports/marche/dashboard_page2.png) |

Fichier : [reports/marche/DASHBOARD_MARCHE.pbix](reports/marche/DASHBOARD_MARCHE.pbix)
([guide de construction](docs/02_guide_power_bi.md)).

## Démarche

| Étape | Script | Ce qu'il fait |
|---|---|---|
| 1. Exploration | [`src/decouverte.py`](src/decouverte.py) | Teste l'accès aux API et enregistre leurs réponses brutes pour comprendre leur structure. |
| 2. Collecte | [`src/collecte_marche.py`](src/collecte_marche.py) | 169 appels : offres (OFF_1), demandeurs (DE_1), tension (PERSP_2) pour 9 métiers data et « tous métiers », sur la région, ses 5 départements et la France métropolitaine ; compétences ROME de chaque métier. Réponses brutes en SQLite, puis tables d'analyse. |
| 3. Analyse | [`src/analyse_marche.py`](src/analyse_marche.py) | Séries trimestrielles, comparaisons, profil des offres, tension, comparaison profil / ROME ; graphiques, `resultats.json` et CSV pour Power BI. |

Choix à noter :
- **Les métiers data sont identifiés par leur code ROME 4.0** (M1419 Data analyst, M1851 Analyste
  décisionnel BI, M1811 Data engineer, M1405 Data scientist…), vérifiés avec l'API ROME.
- **Les cumuls sur 12 mois ne sont gardés qu'à partir du 4e trimestre publié** (2021T4) : avant, ils ne
  couvrent pas une année complète.
- **Profil des offres pondéré** : les pourcentages par métier sont convertis en nombres d'offres avant
  d'être additionnés.
- **Comparaison profil / ROME** : les diplômes cités par le ROME sont écartés ; chaque savoir est rapproché
  d'une compétence du profil par expressions régulières (`PROFIL_ROME`).

**Outils :** Python (requests, pandas, matplotlib), SQLite, API REST avec OAuth2, Power BI
([guide du tableau de bord](docs/02_guide_power_bi.md)).

## Lancer le projet

```bash
python -m venv mon_env
source mon_env/Scripts/activate          # Git Bash sous Windows (PowerShell : mon_env\Scripts\activate)
pip install -r requirements.txt

# Identifiants francetravail.io dans un fichier .env (voir .env.example et docs/01_demarrage.md),
# avec les API « Marché du travail », « ROME 4.0 - Métiers » et « ROME 4.0 - Compétences ».
python src/collecte_marche.py            # collecte (reprend les appels manquants ; --tout pour tout refaire)
python src/analyse_marche.py             # résultats dans reports/marche/
```

## Limites

- **Effectifs arrondis à la dizaine** par France Travail (secret statistique) : les petits métiers et les
  petits départements sont à lire avec prudence.
- **Demandeurs d'emploi comptés selon le métier recherché**, pas selon leurs compétences réelles.
- **Tension publiée par grande famille professionnelle** : plusieurs métiers data partagent la même valeur.
- **Le ROME décrit les métiers, pas les annonces** : la comparaison avec le profil indique une proximité, pas
  la demande réelle de chaque compétence.
- Les offres comptées sont celles diffusées par France Travail et ses partenaires.

## Pour aller plus loin

L'API Offres d'emploi de France Travail (texte des annonces) est fermée aux nouveaux utilisateurs depuis
octobre 2026. Une chaîne d'analyse des annonces est prête (`src/collecte.py`, `src/transformation.py`,
`src/analyse.py`, testée sur des offres fictives avec `pytest`) : elle mesurera les compétences réellement
demandées dans les annonces si l'accès est rouvert.

## Données

API [Marché du travail](https://www.data.gouv.fr/dataservices/api-marche-du-travail) et
[ROME 4.0](https://www.data.gouv.fr/fr/dataservices/672cf64aa47b8d4c15d13d58) de France Travail,
via [francetravail.io](https://francetravail.io). Données publiées le 23 septembre 2026.

"""Paramètres du projet : périmètre géographique, mots-clés, chemins et profil à comparer."""
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
BASE = RACINE / "data" / "offres.db"
RAPPORTS = RACINE / "reports"
POWERBI = RAPPORTS / "powerbi"
FIXTURE = RACINE / "tests" / "fixtures" / "offres_exemple.json"

# Pays de la Loire : Loire-Atlantique, Maine-et-Loire, Mayenne, Sarthe, Vendée
DEPARTEMENTS = {"44": "Loire-Atlantique", "49": "Maine-et-Loire", "53": "Mayenne",
                "72": "Sarthe", "85": "Vendée"}

# Une requête par mot-clé et par département ; les doublons sont fusionnés sur l'identifiant de l'offre.
MOTS_CLES = ["data", "données", "power bi", "business intelligence", "décisionnel",
             "sql", "python", "reporting", "statisticien", "big data"]

# Offres publiées depuis N jours (valeurs acceptées par l'API : 1, 3, 7, 14, 31)
PUBLIEE_DEPUIS = 31

# Compétences de Patrick (noms identiques à ceux de src/competences.py) :
# sert à calculer la part des offres qu'il couvre et les compétences à acquérir en priorité.
MON_PROFIL = {"Python", "SQL", "Power BI", "DAX", "Excel", "pandas", "scikit-learn", "Machine learning",
              "Statistiques", "Data visualisation", "ETL", "Modélisation de données", "Git", "API",
              "Airflow", "BigQuery", "Spark", "Hadoop", "Docker", "Qualité des données", "Anglais",
              "PostgreSQL", "MySQL", "IA générative", "Agile"}

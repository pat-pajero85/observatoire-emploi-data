"""Génère 80 offres FICTIVES au format de l'API France Travail, pour les tests et la démonstration.

Les entreprises, textes et salaires sont inventés : ces données ne doivent pas être
présentées comme des résultats. Les vrais résultats viennent de `python src/collecte.py`.
"""
import json
import random
from pathlib import Path

random.seed(42)

POSTES = [
    ("Data Analyst H/F", "M1403", ["Python", "SQL", "Power BI", "statistiques"]),
    ("Analyste de données junior (H/F)", "M1403", ["SQL", "Excel", "Power BI"]),
    ("Consultant BI / Power BI H/F", "M1806", ["Power BI", "DAX", "SQL Server", "modélisation de données"]),
    ("Développeur décisionnel H/F", "M1805", ["SQL", "Talend", "entrepôt de données", "Qlik Sense"]),
    ("Data Engineer (F/H)", "M1805", ["Python", "Spark", "Airflow", "AWS", "dbt"]),
    ("Data Scientist H/F", "M1403", ["Python", "machine learning", "scikit-learn", "anglais"]),
    ("Chargé de reporting H/F", "M1205", ["Excel", "VBA", "Power BI"]),
    ("Contrôleur de gestion H/F", "M1204", ["Excel", "SAP", "Power BI"]),
    ("Data Steward H/F", "M1801", ["gouvernance", "qualité des données", "RGPD"]),
    ("Business Analyst H/F", "M1806", ["SQL", "Jira", "méthode agile", "anglais"]),
    ("Chargé de projet supply chain H/F", "N1301", ["SQL", "Python", "Power BI", "ETL"]),
    ("Technicien de maintenance H/F", "I1304", ["électricité", "habilitations"]),
    ("Assistant commercial H/F", "D1401", ["Excel", "CRM"]),
]
VILLES = [("44 - NANTES", "44000", 47.218, -1.553), ("44 - ST NAZAIRE", "44600", 47.273, -2.213),
          ("49 - ANGERS", "49000", 47.478, -0.563), ("49 - CHOLET", "49300", 47.06, -0.879),
          ("53 - LAVAL", "53000", 48.073, -0.770), ("53 - CHATEAU GONTIER", "53200", 47.828, -0.703),
          ("72 - LE MANS", "72000", 48.006, 0.199), ("85 - LA ROCHE SUR YON", "85000", 46.670, -1.426)]
SALAIRES = [None, None, "Annuel de 32000.0 Euros à 38000.0 Euros sur 12.0 mois", "Mensuel de 2400.0 Euros sur 13.0 mois",
            "Annuel de 40000.0 Euros à 48000.0 Euros sur 12 mois", "Horaire de 13.5 Euros sur 12 mois",
            "Mensuel de 2800.0 Euros à 3200.0 Euros sur 12.0 mois", "Annuel de 28000 Euros"]
CONTRATS = [("CDI", "Contrat à durée indéterminée"), ("CDD", "Contrat à durée déterminée - 12 Mois"),
            ("MIS", "Mission intérimaire - 6 Mois")]
EXPERIENCES = [("D", "Débutant accepté"), ("S", "2 An(s) - expérience souhaitée"), ("E", "3 An(s) - expérience exigée")]


def offre(i):
    titre, rome, outils = random.choice(POSTES)
    ville, cp, lat, lon = random.choice(VILLES)
    contrat = random.choices(CONTRATS, weights=[6, 3, 1])[0]
    exp = random.choices(EXPERIENCES, weights=[3, 4, 3])[0]
    jour = random.randint(1, 30)
    desc = (f"Entreprise fictive n° {i % 17} recherche un(e) {titre.split(' H/F')[0].lower()}. "
            f"Vous maîtrisez {', '.join(outils[:-1])} et {outils[-1]}. "
            + random.choice(["Télétravail possible 2 jours par semaine. ", "", "Poste en présentiel. "])
            + random.choice(["Vous construisez des tableaux de bord pour les équipes métier. ", "Rigueur et autonomie. "]))
    sal = random.choice(SALAIRES)
    return {
        "id": f"FICT{i:04d}", "intitule": titre, "description": desc,
        "dateCreation": f"2026-11-{jour:02d}T09:00:00.000Z", "dateActualisation": f"2026-11-{jour:02d}T09:00:00.000Z",
        "lieuTravail": {"libelle": ville, "codePostal": cp, "latitude": lat, "longitude": lon},
        "romeCode": rome, "romeLibelle": "Libellé ROME fictif",
        "entreprise": {"nom": f"ENTREPRISE FICTIVE {i % 17}"},
        "typeContrat": contrat[0], "typeContratLibelle": contrat[1],
        "experienceExige": exp[0], "experienceLibelle": exp[1],
        "qualificationLibelle": "Cadre" if "Data" in titre else "Employé qualifié",
        "secteurActiviteLibelle": random.choice(["Industrie agroalimentaire", "Banque", "Conseil informatique", "Commerce de gros"]),
        "salaire": {"libelle": sal} if sal else {"commentaire": "Selon profil"},
        "alternance": False,
        "origineOffre": {"origine": "1", "urlOrigine": f"https://candidat.francetravail.fr/offres/recherche/detail/FICT{i:04d}"},
    }


if __name__ == "__main__":
    chemin = Path(__file__).with_name("offres_exemple.json")
    chemin.write_text(json.dumps([offre(i) for i in range(80)], ensure_ascii=False, indent=1), encoding="utf-8")
    print("écrit :", chemin)

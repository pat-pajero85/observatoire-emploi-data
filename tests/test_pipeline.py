import json
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import analyse
import collecte
import config
from competences import extraire
from ft_api import total_annonce
from transformation import departement, famille_metier, salaire_annuel, transformer


# ------------------------------------------------------------ compétences
@pytest.mark.parametrize("texte, attendu, absent", [
    ("Maîtrise de Python, SQL et Power BI", {"Python", "SQL", "Power BI"}, set()),
    ("Vous créez des tableaux de bord sous Excel", {"Excel"}, {"Tableau"}),
    ("Outils : Power BI ou Tableau", {"Power BI", "Tableau"}, set()),
    ("Tableau Software apprécié", {"Tableau"}, set()),
    ("Langages Python / R", {"Python", "R"}, set()),
    ("Rigueur et autonomie", set(), {"R"}),
    ("Connaissance de JavaScript", set(), {"Java"}),
    ("Modélisation des données, entrepôt de données", {"Modélisation de données"}, set()),
    ("Données SAP BO et SAP", {"SAP", "Business Objects"}, set()),
])
def test_extraire(texte, attendu, absent):
    trouve = set(extraire(texte))
    assert attendu <= trouve
    assert not (absent & trouve)


# ------------------------------------------------------------ familles de métier
@pytest.mark.parametrize("intitule, famille", [
    ("Data Analyst H/F", "Data Analyst"),
    ("Analyste de données junior", "Data Analyst"),
    ("Consultant Power BI", "BI / Décisionnel"),
    ("Ingénieur Data (F/H)", "Data Engineer"),
    ("Data Scientist", "Data Scientist"),
    ("Data Steward", "Gestion des données"),
    ("Contrôleur de gestion", "Analyse métier"),
    ("Technicien de maintenance", "Hors data"),
])
def test_famille(intitule, famille):
    assert famille_metier(intitule) == famille


def test_famille_par_competences():
    assert famille_metier("Chargé de projet", ["SQL", "Python", "Power BI"]) == "Autre poste data"
    assert famille_metier("Chargé de projet", ["Excel"]) == "Hors data"


# ------------------------------------------------------------ salaires
@pytest.mark.parametrize("libelle, attendu", [
    ("Annuel de 30000.0 Euros à 35000.0 Euros sur 12.0 mois", (30000, 35000)),
    ("Mensuel de 2200.0 Euros sur 13 mois", (28600, 28600)),
    ("Mensuel de 2500.0 Euros à 3000.0 Euros sur 12.0 mois", (30000, 36000)),
    ("Horaire de 12.5 Euros", (22750, 22750)),
    ("Annuel de 40000 Euros", (40000, 40000)),
    ("Mensuel de 35000.0 Euros sur 12 mois", (None, None)),   # annuel saisi en mensuel : écarté
    ("Selon profil", (None, None)),
    (None, (None, None)),
])
def test_salaire(libelle, attendu):
    assert salaire_annuel(libelle) == attendu


def test_departement():
    assert departement({"libelle": "53 - LAVAL"}) == "53"
    assert departement({"libelle": "Pays de la Loire", "codePostal": "72000"}) == "72"
    assert departement({}) is None


def test_total_annonce():
    assert total_annonce("offres 0-149/2345", 150) == 2345
    assert total_annonce(None, 42) == 42


# ------------------------------------------------------------ chaîne complète sur les offres fictives
def test_chaine_complete(tmp_path):
    base = tmp_path / "offres.db"
    con = collecte.connexion(base)
    offres = json.loads(config.FIXTURE.read_text(encoding="utf-8"))
    assert collecte.enregistrer(con, offres, "2026-12-01") == len(offres)
    # deuxième collecte : aucune nouvelle offre, la date de dernière vue avance
    assert collecte.enregistrer(con, offres[:10], "2026-12-03") == 0
    assert con.execute("SELECT COUNT(*) FROM offres_brutes WHERE derniere_vue = '2026-12-03'").fetchone()[0] == 10

    tab, comp = transformer(con)
    assert len(tab) == len(offres)
    assert (tab["famille"] == "Hors data").any() and (tab["famille"] == "Data Analyst").any()
    assert tab["salaire_moyen"].dropna().between(15_000, 200_000).all()

    offres_df, comp_df = analyse.charger(con)
    offres_df = analyse.couverture_profil(offres_df, comp_df)
    res = analyse.indicateurs(offres_df, comp_df)
    assert res["offres_data"] <= res["offres_total"]
    assert set(res["par_departement"]) <= set(config.DEPARTEMENTS.values())
    analyse.figures(offres_df, comp_df, tmp_path)
    analyse.exports_powerbi(offres_df, comp_df, tmp_path / "powerbi")
    assert (tmp_path / "competences.png").exists() and (tmp_path / "powerbi" / "offres.csv").exists()

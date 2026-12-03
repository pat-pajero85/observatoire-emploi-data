"""Étape 2 : transformation des offres brutes en tables d'analyse.

- famille de métier (Data Analyst, BI, Data Engineer…) d'après l'intitulé ;
- salaire annuel brut estimé à partir du libellé de l'API ;
- compétences repérées dans l'intitulé et la description ;
- mention du télétravail, département, durée en ligne.

Écrit les tables `offres` et `offre_competences` dans la base SQLite.

    python src/transformation.py
"""
import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import config
from competences import categorie, extraire, normaliser

# ---------------------------------------------------------------- familles de métier
# Règles appliquées dans l'ordre sur l'intitulé normalisé : la première qui correspond l'emporte.
FAMILLES = [
    ("Data Engineer", r"data engineer|ingenieur (de |des )?(data|donnees|big data)|analytics engineer|architecte (data|donnees)|developpeur (data|etl|big data)"),
    ("Data Scientist", r"data scien|machine learning|\bml\b|deep learning|\bia\b|intelligence artificielle"),
    ("Data Analyst", r"data analyst|analyste (de |des )?(data|donnees)|analyste data|charge d.etudes (statistiques|data|donnees)|statisticien|analyste (statistique|quantitatif)"),
    ("BI / Décisionnel", r"business intelligence|\bbi\b|decisionnel|power ?bi|reporting"),
    ("Gestion des données", r"data manager|data steward|gouvernance|master data|referentiel|gestionnaire (de |des )?donnees|administrateur (de |des )?donnees|qualite (des )?donnees"),
    ("Analyse métier", r"business analyst|controleur de gestion|analyste (financier|credit|performance|marketing|supply)|charge d.etudes"),
]
_FAMILLES = [(nom, re.compile(m)) for nom, m in FAMILLES]
TECHNIQUES_DATA = {"Python", "SQL", "Power BI", "Tableau", "Qlik", "DAX", "ETL", "Spark", "Machine learning",
                   "Modélisation de données", "Statistiques", "R", "BigQuery", "Snowflake", "Databricks"}


def famille_metier(intitule, competences=()):
    t = normaliser(intitule)
    for nom, rx in _FAMILLES:
        if rx.search(t):
            return nom
    # intitulé non explicite mais offre très orientée data (ex. « Chargé de projet » avec SQL, Python, Power BI)
    if len(TECHNIQUES_DATA.intersection(competences)) >= 3:
        return "Autre poste data"
    return "Hors data"


# ---------------------------------------------------------------- salaires
HEURES_MOIS = 151.67


def salaire_annuel(libelle):
    """Libellé de l'API -> (min, max) en euros bruts annuels, ou (None, None).

    Exemples : « Annuel de 30000.0 Euros à 35000.0 Euros sur 12.0 mois »,
               « Mensuel de 2200.0 Euros sur 13 mois », « Horaire de 12.5 Euros ».
    """
    if not libelle:
        return None, None
    t = normaliser(libelle)
    montants = [float(x) for x in re.findall(r"(\d+(?:[.,]\d+)?)\s*euros", t.replace(",", "."))]
    if not montants:
        return None, None
    mois = re.search(r"sur (\d+(?:\.\d+)?) mois", t)
    nb_mois = float(mois.group(1)) if mois else 12.0
    if t.startswith("annuel"):
        facteur = 1
    elif t.startswith("mensuel"):
        facteur = nb_mois
    elif t.startswith("horaire"):
        facteur = HEURES_MOIS * 12
    else:
        return None, None
    bas, haut = montants[0] * facteur, montants[-1] * facteur
    if not (15_000 <= bas <= 150_000 and 15_000 <= haut <= 200_000):   # valeurs aberrantes ou mal saisies
        return None, None
    return round(bas), round(haut)


# ---------------------------------------------------------------- offres
TELETRAVAIL = re.compile(r"teletravail|tele-travail|remote|hybride|full remote")


def departement(lieu):
    libelle = (lieu or {}).get("libelle", "")
    m = re.match(r"\s*(\d{2})\s*-", libelle)
    if m:
        return m.group(1)
    cp = (lieu or {}).get("codePostal") or ""
    return cp[:2] if cp else None


def aplatir(o, premiere_vue, derniere_vue):
    lieu = o.get("lieuTravail") or {}
    salaire = o.get("salaire") or {}
    texte = f"{o.get('intitule', '')}\n{o.get('description', '')}"
    comp = extraire(texte)
    s_min, s_max = salaire_annuel(salaire.get("libelle"))
    dep = departement(lieu)
    return {
        "id": o["id"],
        "intitule": o.get("intitule"),
        "famille": famille_metier(o.get("intitule", ""), comp),
        "date_creation": (o.get("dateCreation") or "")[:10] or None,
        "premiere_vue": premiere_vue,
        "derniere_vue": derniere_vue,
        "departement": dep,
        "nom_departement": config.DEPARTEMENTS.get(dep, "Hors région"),
        "commune": re.sub(r"^\s*\d{2}\s*-\s*", "", lieu.get("libelle", "")) or None,
        "latitude": lieu.get("latitude"),
        "longitude": lieu.get("longitude"),
        "entreprise": (o.get("entreprise") or {}).get("nom"),
        "secteur": o.get("secteurActiviteLibelle"),
        "type_contrat": o.get("typeContrat"),
        "contrat": o.get("typeContratLibelle"),
        "alternance": bool(o.get("alternance")),
        "experience_code": o.get("experienceExige"),           # D = débutant accepté, S = souhaitée, E = exigée
        "experience": o.get("experienceLibelle"),
        "qualification": o.get("qualificationLibelle"),
        "rome_code": o.get("romeCode"),
        "rome_libelle": o.get("romeLibelle"),
        "salaire_libelle": salaire.get("libelle"),
        "salaire_min": s_min,
        "salaire_max": s_max,
        "salaire_moyen": round((s_min + s_max) / 2) if s_min else None,
        "teletravail": bool(TELETRAVAIL.search(normaliser(o.get("description", "")))),
        "nb_competences": len(comp),
        "competences": "|".join(comp),
        "url": (o.get("origineOffre") or {}).get("urlOrigine"),
    }


def transformer(con):
    lignes = con.execute("SELECT json, premiere_vue, derniere_vue FROM offres_brutes").fetchall()
    offres = pd.DataFrame([aplatir(json.loads(j), p, d) for j, p, d in lignes])
    if offres.empty:
        raise SystemExit("Aucune offre en base : lance d'abord src/collecte.py")
    offres = offres[offres["nom_departement"] != "Hors région"]
    offres["jours_en_ligne"] = (pd.to_datetime(offres["derniere_vue"]) -
                                pd.to_datetime(offres["date_creation"])).dt.days
    comp = (offres[["id", "competences"]].assign(competence=offres["competences"].str.split("|"))
            .explode("competence").dropna(subset=["competence"]))
    comp = comp[comp["competence"] != ""][["id", "competence"]]
    comp["categorie"] = comp["competence"].map(categorie)
    comp["dans_mon_profil"] = comp["competence"].isin(config.MON_PROFIL)

    offres.to_sql("offres", con, if_exists="replace", index=False)
    comp.to_sql("offre_competences", con, if_exists="replace", index=False)
    return offres, comp


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default=str(config.BASE))
    args = parser.parse_args()
    con = sqlite3.connect(args.base)
    offres, comp = transformer(con)
    data = offres[offres["famille"] != "Hors data"]
    print(f"{len(offres)} offres en Pays de la Loire, dont {len(data)} offres data.")
    print(data["famille"].value_counts().to_string())


if __name__ == "__main__":
    main()

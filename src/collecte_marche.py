"""Collecte des statistiques officielles du marché du travail pour les métiers de la data en Pays de la Loire.

Sources (francetravail.io) :
- API Marché du travail : offres d'emploi (OFF_1), demandeurs d'emploi (DE_1), tension (PERSP_2) ;
- API ROME 4.0 – Métiers : compétences associées à chaque métier.

Les réponses brutes sont stockées dans SQLite (table `reponses`), puis aplaties en tables d'analyse.

    python src/collecte_marche.py          # ne refait que les appels manquants
    python src/collecte_marche.py --tout   # recollecte tout (nouvelle publication trimestrielle)
"""
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent))
import config
from ft_client import ClientFT, ErreurAPI

BASE = config.RACINE / "data" / "marche.db"

# Métiers de la data dans le ROME 4.0 (vérifiés avec l'API ROME, version 62)
METIERS_DATA = {
    "M1419": "Data analyst",
    "M1851": "Analyste décisionnel - BI",
    "M1824": "Développeur décisionnel - BI",
    "M1872": "Consultant décisionnel - BI",
    "M1811": "Data engineer",
    "M1405": "Data scientist",
    "M1414": "Ingénieur statisticien",
    "M1403": "Chargé d'études socio-économiques",
    "M1423": "Chief Data Officer",
}
# Région Pays de la Loire, ses départements et la France entière pour comparer
TERRITOIRES = [("REG", "52"), ("NAT", "FR")] + [("DEP", d) for d in config.DEPARTEMENTS]

SCHEMA = """
CREATE TABLE IF NOT EXISTS reponses (
    source TEXT, indicateur TEXT, type_territoire TEXT, territoire TEXT, activite TEXT,
    date_collecte TEXT, json TEXT,
    PRIMARY KEY (source, indicateur, type_territoire, territoire, activite)
);
"""


def enregistrer(con, source, indicateur, tt, t, activite, contenu):
    con.execute("INSERT OR REPLACE INTO reponses VALUES (?, ?, ?, ?, ?, ?, ?)",
                (source, indicateur, tt, t, activite, datetime.now().isoformat(timespec="seconds"),
                 json.dumps(contenu, ensure_ascii=False)))
    con.commit()


def code_referentiel(client, chemin, cle, code, libelle, preferes):
    """Lit un code dans un référentiel de l'API (territoire national, activité « tous métiers »).

    Le référentiel peut contenir plusieurs entrées (ex. niveau national : France entière, métropole, DOM) :
    on choisit la première dont le libellé contient un des mots préférés, dans l'ordre.
    """
    entrees = client.get(chemin)[cle]
    print("Référentiel", chemin, ":", [(e[code], e[libelle]) for e in entrees])
    for mot in preferes:
        for e in entrees:
            if mot in e[libelle].upper():
                return e[code]
    return entrees[0][code]


def collecter(con):
    load_dotenv(config.RACINE / ".env")
    marche = ClientFT("marche", pause=0.2)
    nat = code_referentiel(marche, "/v1/referentiel/territoires/NAT", "territoires", "codeTerritoire",
                           "libelleTerritoire", ["ENTI", "FRANCE", "METROPOL", "MÉTROPOL"])
    cumul = code_referentiel(marche, "/v1/referentiel/activites/CUMUL", "activites", "codeActivite",
                             "libelleActivite", ["TOUTES", "TOUS", "CUMUL"])
    territoires = [(tt, nat if tt == "NAT" else t) for tt, t in TERRITOIRES]
    activites = [("ROME", code) for code in METIERS_DATA] + [("CUMUL", cumul)]   # CUMUL = tous métiers
    # on retire les réponses d'un ancien périmètre (ex. mauvais code national)
    garder = {t for _, t in territoires}
    con.execute(f"DELETE FROM reponses WHERE source = 'marche' AND territoire NOT IN ({','.join('?' * len(garder))})",
                tuple(garder))
    deja = set(con.execute("SELECT indicateur, type_territoire, territoire, activite FROM reponses").fetchall())
    tout = "--tout" in sys.argv

    requetes = []
    for tt, t in territoires:
        for ta, a in activites:
            base = {"codeTypeTerritoire": tt, "codeTerritoire": t, "codeTypeActivite": ta, "codeActivite": a}
            requetes.append(("OFF_1", "/v1/indicateur/stat-offres", tt, t, a,
                             {**base, "codeTypePeriode": "TRIMESTRE", "codeTypeNomenclature": "ORIGINEOFF"}))
            requetes.append(("DE_1", "/v1/indicateur/stat-demandeurs", tt, t, a,
                             {**base, "codeTypePeriode": "TRIMESTRE", "codeTypeNomenclature": "CATCAND"}))
            if tt in ("REG", "NAT"):
                requetes.append(("PERSP_2", "/v1/indicateur/stat-perspective-employeur", tt, t, a,
                                 {**base, "codeTypePeriode": "ANNEE", "codeTypeNomenclature": "TYPE_TENSION"}))

    erreurs = 0
    for i, (ind, chemin, tt, t, a, corps) in enumerate(requetes, 1):
        if not tout and (ind, tt, t, a) in deja:      # déjà collecté : on ne refait pas l'appel
            continue
        try:
            rep = marche.post(chemin, corps)
            enregistrer(con, "marche", ind, tt, t, a, rep or {})
            etat = "ok" if rep else "vide"
        except ErreurAPI as e:
            erreurs += 1
            etat = f"ERREUR {str(e)[:120]}"
        print(f"[{i:3}/{len(requetes)}] {ind:7} {tt}-{t:3} {a:6} {etat}")

    metiers = ClientFT("metiers", pause=1.1)       # limite : 1 appel par seconde
    for code in METIERS_DATA:
        if not tout and ("METIER", "", "", code) in deja:
            continue
        try:
            enregistrer(con, "rome", "METIER", "", "", code, metiers.get(f"/v1/metiers/metier/{code}"))
            print(f"ROME {code} ok")
        except ErreurAPI as e:
            erreurs += 1
            print(f"ROME {code} ERREUR {str(e)[:120]}")
    return erreurs


# ------------------------------------------------------------------ aplatissement
def valeurs(con, indicateur):
    for tt, t, a, js in con.execute(
            "SELECT type_territoire, territoire, activite, json FROM reponses WHERE indicateur = ?", (indicateur,)):
        for v in json.loads(js).get("listeValeursParPeriode", []) or []:
            yield tt, t, a, v


def aplatir(con):
    lignes, caract = [], []
    for ind in ("OFF_1", "DE_1", "PERSP_2"):
        for tt, t, a, v in valeurs(con, ind):
            cle = {"indicateur": ind, "type_territoire": tt, "territoire": t,
                   "libelle_territoire": v.get("libTerritoire"), "activite": a,
                   "libelle_activite": v.get("libActivite"), "periode": v.get("codePeriode"),
                   "nomenclature": v.get("codeNomenclature"), "libelle_nomenclature": v.get("libNomenclature")}
            lignes.append({**cle, "nombre": v.get("valeurPrincipaleNombre"),
                           "decimale": v.get("valeurPrincipaleDecimale"),
                           "taux": v.get("valeurPrincipaleTaux"),
                           "pct_activite": v.get("valeurSecondairePourcentage")})
            for c in v.get("listeValeurParCaract") or []:
                caract.append({**cle, "type_caract": c.get("codeTypeCaract"), "caract": c.get("libCaract"),
                               "nombre": c.get("nombre"), "pourcentage": c.get("pourcentage")})
    pd.DataFrame(lignes).to_sql("valeurs", con, if_exists="replace", index=False)
    pd.DataFrame(caract).to_sql("caracteristiques", con, if_exists="replace", index=False)

    comp = []
    for a, js in con.execute("SELECT activite, json FROM reponses WHERE indicateur = 'METIER'"):
        m = json.loads(js)
        for cle in ("competencesMobiliseesPrincipales", "competencesMobiliseesEmergentes", "competencesMobilisees"):
            for c in parcourir(m.get(cle)):
                comp.append({"activite": a, "groupe": cle.replace("competencesMobilisees", "") or "Toutes",
                             "type": c.get("type"), "code": c.get("code"), "libelle": c.get("libelle")})
    pd.DataFrame(comp).drop_duplicates().to_sql("rome_competences", con, if_exists="replace", index=False)
    return len(lignes), len(caract), len(comp)


def parcourir(objet):
    """Renvoie toutes les compétences (dictionnaires avec « libelle » et « type ») d'une structure imbriquée."""
    if isinstance(objet, dict):
        if "libelle" in objet and "type" in objet:
            yield objet
        for v in objet.values():
            yield from parcourir(v)
    elif isinstance(objet, list):
        for v in objet:
            yield from parcourir(v)


def main():
    BASE.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(BASE)
    con.executescript(SCHEMA)
    if "--sans-api" not in sys.argv:
        erreurs = collecter(con)
        print(f"\nCollecte terminée ({erreurs} erreur(s)).")
    n, c, r = aplatir(con)
    print(f"Tables : valeurs ({n} lignes), caracteristiques ({c}), rome_competences ({r}). Base : {BASE}")


if __name__ == "__main__":
    main()

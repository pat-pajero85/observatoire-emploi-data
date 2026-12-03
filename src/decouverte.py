"""Exploration des API Marché du travail et ROME 4.0 : vérifie les identifiants et enregistre
les réponses brutes dans data/exploration/ pour construire la collecte sur des bases réelles.

    python src/decouverte.py
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent))
import config
from ft_client import ClientFT, ErreurAPI

SORTIE = config.RACINE / "data" / "exploration"
MOTS = r"donnee|data|statisti|decisionnel|business intelligence|etudes? .*socio|informatique|systemes? d.information"


def sans_accent(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def sauver(nom, contenu):
    (SORTIE / f"{nom}.json").write_text(json.dumps(contenu, ensure_ascii=False, indent=1), encoding="utf-8")


def essai(nom, fonction):
    try:
        res = fonction()
        sauver(nom, res)
        taille = len(res) if isinstance(res, (list, dict)) else 0
        print(f"  OK     {nom} ({taille} éléments)")
        return res
    except ErreurAPI as e:
        print(f"  ERREUR {nom} : {e}")
        sauver(nom, {"erreur": str(e)})
        return None


def main():
    load_dotenv(config.RACINE / ".env")
    SORTIE.mkdir(parents=True, exist_ok=True)

    clients = {}
    for api in ("marche", "metiers", "competences"):
        try:
            c = ClientFT(api, pause=1.1)
            c.jeton()
            clients[api] = c
            print(f"Jeton {api:12} : OK")
        except ErreurAPI as e:
            print(f"Jeton {api:12} : {e}")
    if not clients:
        sys.exit("\nAucun jeton obtenu : vérifie le fichier .env (identifiant PAR_…, clé sans guillemets ni espaces).")

    if "marche" in clients:
        m = clients["marche"]
        print("\nMarché du travail")
        essai("marche_types_territoire", lambda: m.get("/v1/referentiel/type-territoires"))
        essai("marche_types_activite", lambda: m.get("/v1/referentiel/type-activites"))
        essai("marche_types_periode", lambda: m.get("/v1/referentiel/type-periodes"))
        essai("marche_indicateurs", lambda: m.get("/v1/referentiel/details-indicateurs"))
        essai("marche_territoires_dep", lambda: m.get("/v1/referentiel/territoires/DEP"))
        romes = essai("marche_activites_rome", lambda: m.get("/v1/referentiel/activites/ROME"))
        if isinstance(romes, list):
            data = [a for a in romes if re.search(MOTS, sans_accent(json.dumps(a, ensure_ascii=False)))]
            sauver("marche_activites_rome_data", data)
            print(f"  -> {len(data)} codes ROME liés à la data ou à l'informatique")
        base = {"codeTypeTerritoire": "REG", "codeTerritoire": "52", "codeTypeActivite": "ROME", "codeActivite": "M1403"}
        essai("marche_offres_M1403_pdl", lambda: m.post("/v1/indicateur/stat-offres", {
            **base, "codeTypePeriode": "TRIMESTRE", "codeTypeNomenclature": "ORIGINEOFF"}))
        essai("marche_demandeurs_M1403_pdl", lambda: m.post("/v1/indicateur/stat-demandeurs", {
            **base, "codeTypePeriode": "TRIMESTRE", "codeTypeNomenclature": "CATCAND", "dernierePeriode": True}))
        essai("marche_tension_M1403_pdl", lambda: m.post("/v1/indicateur/stat-perspective-employeur", {
            **base, "codeTypePeriode": "ANNEE", "codeTypeNomenclature": "TYPE_TENSION"}))
        essai("marche_salaires_M1403_pdl", lambda: m.get("/v1/indicateur/salaire-rome-fap/REG/52", codeRome="M1403"))

    if "metiers" in clients:
        r = clients["metiers"]
        print("\nROME 4.0 – Métiers")
        essai("rome_recherche_data", lambda: r.get("/v1/metiers/metier/requete", q="data"))
        essai("rome_recherche_donnees", lambda: r.get("/v1/metiers/appellation/requete", q="analyste données"))
        essai("rome_metier_M1403", lambda: r.get("/v1/metiers/metier/M1403"))

    if "competences" in clients:
        c = clients["competences"]
        print("\nROME 4.0 – Compétences")
        essai("rome_version", lambda: c.get("/v1/competences/version"))
        essai("rome_savoirs", lambda: c.get("/v1/competences/savoir"))

    print(f"\nRéponses enregistrées dans {SORTIE}")


if __name__ == "__main__":
    main()

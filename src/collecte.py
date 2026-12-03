"""Étape 1 : collecte des offres d'emploi data en Pays de la Loire.

Une requête par département et par mot-clé, puis fusion sur l'identifiant de l'offre.
Chaque offre est stockée telle que reçue (JSON) avec sa première et sa dernière date de collecte :
en relançant le script chaque jour, on mesure combien de temps une offre reste en ligne.

    python src/collecte.py            # API France Travail (fichier .env requis)
    python src/collecte.py --exemple  # offres fictives de démonstration, sans connexion
"""
import argparse
import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS offres_brutes (
    id TEXT PRIMARY KEY,
    json TEXT NOT NULL,
    premiere_vue TEXT NOT NULL,
    derniere_vue TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS collectes (
    date_collecte TEXT NOT NULL,
    departement TEXT NOT NULL,
    mot_cle TEXT NOT NULL,
    nb_recus INTEGER NOT NULL,
    total_annonce INTEGER NOT NULL,
    PRIMARY KEY (date_collecte, departement, mot_cle)
);
"""


def connexion(chemin=config.BASE):
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(chemin)
    con.executescript(SCHEMA)
    return con


def enregistrer(con, offres, jour):
    """Insère les nouvelles offres et met à jour la date de dernière vue des autres. Renvoie le nombre de nouvelles."""
    avant = con.execute("SELECT COUNT(*) FROM offres_brutes").fetchone()[0]
    con.executemany(
        """INSERT INTO offres_brutes (id, json, premiere_vue, derniere_vue) VALUES (?, ?, ?, ?)
           ON CONFLICT(id) DO UPDATE SET json = excluded.json, derniere_vue = excluded.derniere_vue""",
        [(o["id"], json.dumps(o, ensure_ascii=False), jour, jour) for o in offres])
    con.commit()
    return con.execute("SELECT COUNT(*) FROM offres_brutes").fetchone()[0] - avant


def collecter_api(con, jour):
    from dotenv import load_dotenv
    from ft_api import ClientFranceTravail
    load_dotenv(config.RACINE / ".env")
    client = ClientFranceTravail()
    vues = {}
    for dep, nom in config.DEPARTEMENTS.items():
        for mot in config.MOTS_CLES:
            offres, total = client.rechercher(motsCles=mot, departement=dep, publieeDepuis=config.PUBLIEE_DEPUIS)
            con.execute("INSERT OR REPLACE INTO collectes VALUES (?, ?, ?, ?, ?)", (jour, dep, mot, len(offres), total))
            alerte = "  ⚠ plafond de 1 150 atteint" if total > len(offres) else ""
            print(f"{nom:17} {mot:22} {len(offres):5} offres{alerte}")
            for o in offres:
                vues[o["id"]] = o
    return list(vues.values())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exemple", action="store_true", help="utilise les offres fictives de tests/fixtures")
    parser.add_argument("--base", default=str(config.BASE))
    parser.add_argument("--date", default=date.today().isoformat(), help="date de collecte (AAAA-MM-JJ)")
    args = parser.parse_args()

    con = connexion(args.base)
    if args.exemple:
        offres = json.loads(config.FIXTURE.read_text(encoding="utf-8"))
    else:
        offres = collecter_api(con, args.date)
    nouvelles = enregistrer(con, offres, args.date)
    total = con.execute("SELECT COUNT(*) FROM offres_brutes").fetchone()[0]
    print(f"\n{len(offres)} offres distinctes reçues, dont {nouvelles} nouvelles. Base : {total} offres.")


if __name__ == "__main__":
    main()

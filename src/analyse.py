"""Étape 3 : indicateurs, graphiques et exports pour Power BI.

Répond aux questions du projet :
1. Combien d'offres data, pour quels métiers, où ?
2. Quelles compétences sont les plus demandées ?
3. Quels salaires, quels contrats, quelle expérience exigée ?
4. Quelle part des offres mon profil couvre-t-il, et que dois-je apprendre en priorité ?

    python src/analyse.py
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import config

BLEU, GRIS, ORANGE = "#1f4e79", "#b0b7c3", "#e07b39"
EXPERIENCE = {"D": "Débutant accepté", "S": "Expérience souhaitée", "E": "Expérience exigée"}
# métiers visés par un data analyst junior (les autres familles sont gardées pour la vue d'ensemble)
CIBLES = ["Data Analyst", "BI / Décisionnel", "Analyse métier", "Gestion des données", "Autre poste data"]
SEUIL_COUVERTURE = 0.7
# boîtes à moustaches horizontales : « orientation » depuis Matplotlib 3.10, « vert » avant
HORIZONTAL = ({"orientation": "horizontal"} if tuple(int(x) for x in matplotlib.__version__.split(".")[:2]) >= (3, 10)
              else {"vert": False})


def charger(con):
    offres = pd.read_sql("SELECT * FROM offres", con)
    comp = pd.read_sql("SELECT * FROM offre_competences", con)
    # SQLite stocke les booléens en 0/1 : on les reconvertit
    comp["dans_mon_profil"] = comp["dans_mon_profil"].astype(bool)
    for col in ("teletravail", "alternance"):
        offres[col] = offres[col].astype(bool)
    return offres, comp


def couverture_profil(offres, comp):
    """Part des compétences détectées dans chaque offre que le profil possède déjà."""
    par_offre = comp.groupby("id")["dans_mon_profil"].mean().rename("couverture")
    offres = offres.merge(par_offre, left_on="id", right_index=True, how="left")
    offres["me_correspond"] = (offres["famille"].isin(CIBLES) & (offres["couverture"] >= SEUIL_COUVERTURE)
                               & (offres["experience_code"] != "E"))
    return offres


def indicateurs(offres, comp):
    data = offres[offres["famille"] != "Hors data"]
    cibles = data[data["famille"].isin(CIBLES)]
    comp_data = comp[comp["id"].isin(data["id"])]
    freq = (comp_data.groupby("competence")["id"].nunique() / len(data) * 100).sort_values(ascending=False)
    comp_cibles = comp[comp["id"].isin(cibles["id"])]
    manquantes = (comp_cibles[~comp_cibles["dans_mon_profil"]].groupby("competence")["id"].nunique()
                  / max(len(cibles), 1) * 100).sort_values(ascending=False)
    salaires = data.dropna(subset=["salaire_moyen"])
    return {
        "periode": {"premiere_publication": data["date_creation"].min(), "derniere_collecte": data["derniere_vue"].max()},
        "offres_total": int(len(offres)),
        "offres_data": int(len(data)),
        "offres_cibles_junior": int(len(cibles)),
        "par_famille": data["famille"].value_counts().to_dict(),
        "par_departement": data["nom_departement"].value_counts().to_dict(),
        "part_cdi_pct": round((data["type_contrat"] == "CDI").mean() * 100, 1),
        "part_teletravail_pct": round(data["teletravail"].mean() * 100, 1),
        "experience_pct": (data["experience_code"].map(EXPERIENCE).value_counts(normalize=True) * 100).round(1).to_dict(),
        "salaire_renseigne_pct": round(data["salaire_moyen"].notna().mean() * 100, 1),
        "salaire_median_par_famille": {f: {"median": int(g.median()), "n": int(len(g))}
                                       for f, g in salaires.groupby("famille")["salaire_moyen"]},
        "top_competences_pct": freq.head(15).round(1).to_dict(),
        "competences_a_acquerir_pct": manquantes.head(8).round(1).to_dict(),
        "offres_qui_me_correspondent": int(offres["me_correspond"].sum()),
        "couverture_mediane_cibles_pct": round(cibles["couverture"].median() * 100, 1) if cibles["couverture"].notna().any() else None,
    }


def figures(offres, comp, dossier):
    data = offres[offres["famille"] != "Hors data"]
    comp_data = comp[comp["id"].isin(data["id"])]

    # 1. compétences les plus demandées, en bleu celles du profil
    freq = (comp_data.groupby("competence")["id"].nunique() / len(data) * 100).sort_values().tail(15)
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(freq.index, freq.values, color=[BLEU if c in config.MON_PROFIL else ORANGE for c in freq.index])
    ax.set_xlabel("% des offres data qui la citent")
    ax.set_title("Compétences les plus demandées\n(bleu : déjà dans mon profil · orange : à acquérir)", loc="left")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(dossier / "competences.png", dpi=150); plt.close(fig)

    # 2. offres par département et famille
    tab = pd.crosstab(data["nom_departement"], data["famille"])
    tab = tab.loc[tab.sum(axis=1).sort_values().index]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    tab.plot.barh(stacked=True, ax=ax, colormap="tab20c", width=0.7)
    ax.set_xlabel("Nombre d'offres"); ax.set_ylabel("")
    ax.set_title("Offres data par département et par métier", loc="left")
    ax.legend(fontsize=8, frameon=False, bbox_to_anchor=(1, 1))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(dossier / "departements.png", dpi=150); plt.close(fig)

    # 3. salaires annuels bruts par famille (offres où le salaire est indiqué)
    sal = data.dropna(subset=["salaire_moyen"])
    if not sal.empty:
        ordre = sal.groupby("famille")["salaire_moyen"].median().sort_values().index
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.boxplot([sal.loc[sal["famille"] == f, "salaire_moyen"] / 1000 for f in ordre], **HORIZONTAL,
                   tick_labels=[f"{f} (n={int((sal['famille'] == f).sum())})" for f in ordre],
                   medianprops={"color": ORANGE, "linewidth": 2})
        ax.set_xlabel("Salaire annuel brut (k€)")
        ax.set_title("Salaires annoncés par métier", loc="left")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        fig.tight_layout(); fig.savefig(dossier / "salaires.png", dpi=150); plt.close(fig)


def exports_powerbi(offres, comp, dossier):
    dossier.mkdir(parents=True, exist_ok=True)
    colonnes = ["id", "intitule", "famille", "date_creation", "premiere_vue", "derniere_vue", "jours_en_ligne",
                "nom_departement", "commune", "latitude", "longitude", "entreprise", "secteur", "contrat",
                "type_contrat", "experience_code", "experience", "salaire_min", "salaire_max", "salaire_moyen",
                "teletravail", "nb_competences", "couverture", "me_correspond", "url"]
    offres[colonnes].to_csv(dossier / "offres.csv", index=False, encoding="utf-8-sig", sep=";", decimal=",")
    comp.to_csv(dossier / "competences.csv", index=False, encoding="utf-8-sig", sep=";")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default=str(config.BASE))
    parser.add_argument("--sortie", default=str(config.RAPPORTS))
    args = parser.parse_args()
    sortie = Path(args.sortie); sortie.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(args.base)
    offres, comp = charger(con)
    offres = couverture_profil(offres, comp)
    res = indicateurs(offres, comp)
    (sortie / "resultats.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    figures(offres, comp, sortie)
    exports_powerbi(offres, comp, sortie / "powerbi")
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

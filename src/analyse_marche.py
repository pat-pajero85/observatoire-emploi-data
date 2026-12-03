"""Analyse du marché du travail des métiers de la data en Pays de la Loire.

Lit la base produite par `collecte_marche.py` et répond à cinq questions :
1. Combien d'offres data, et comment ont-elles évolué depuis 2021 (région / France métropolitaine) ?
2. Quels métiers recrutent le plus, et combien de demandeurs d'emploi pour chaque offre ?
3. Où sont les offres dans la région (départements) ?
4. Quels contrats et quels niveaux de formation sont demandés ?
5. Le recrutement est-il tendu, et quelles compétences du référentiel ROME mon profil couvre-t-il ?

Produit reports/marche/resultats.json, des graphiques PNG et des CSV pour Power BI.

    python src/analyse_marche.py
"""
import argparse
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import config
from collecte_marche import BASE, METIERS_DATA

REGION, FRANCE = "52", "FMO"                  # FMO : France métropolitaine
DEPS = list(config.DEPARTEMENTS)
OFFRES_12M = "TOFF-CUMUL12MOIS"               # toutes offres (France Travail et partenaires), cumul 12 mois
DEMANDEURS = "ABC"                            # catégories A, B, C : tenus de chercher un emploi
BLEU, ORANGE, GRIS = "#1f4e79", "#e07b39", "#9aa5b1"

# Correspondance entre le profil (formation Wild Code School + projets) et les « savoirs » du ROME.
# Chaque entrée : compétence du profil -> motif cherché dans le libellé ROME normalisé (sans accents).
PROFIL_ROME = {
    "Python": r"python|langages? de programmation",
    "SQL / bases de données": r"\bsql\b|mysql|postgre|base de donnees|bases de donnees|\bsgbd\b",
    "Power BI / BI / tableaux de bord": r"business intelligence|tableaux? de bord|reporting|decisionnel",
    "Data visualisation": r"visualisation",
    "Statistiques": r"statisti|econometr|regression|variance|probabilit",
    "Machine learning / IA": r"machine learning|intelligence artificielle|analyse predictive|data mining|exploration de donnees",
    "Big data (Spark, Hadoop, BigQuery)": r"big data|hadoop",
    "Préparation et intégration de données (ETL, Airflow)": r"integration de donnees|pipelines? de donnees|nettoyage de donnees|data ?warehouse|automatisation",
    "Analyse de données": r"analyse (de |des )?donnees",
    "Méthode agile": r"agile",
    "Anglais": r"anglais",
}
# Les diplômes cités par le ROME ne sont pas des compétences : on les écarte de la comparaison.
DIPLOME = r"^(master|mastere|licence|ingenieur diplome|titre d.ingenieur|drt|expert en sciences)"


def normaliser(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def charger(base):
    con = sqlite3.connect(base)
    v = pd.read_sql("SELECT * FROM valeurs", con)
    k = pd.read_sql("SELECT * FROM caracteristiques WHERE indicateur = 'OFF_1' AND nomenclature = ? "
                    "AND type_caract IN ('TYPECTR', 'NIVFORM')", con, params=(OFFRES_12M,))
    r = pd.read_sql("SELECT * FROM rome_competences", con)
    return v, k, r


def trimestre_courant(v, indicateur, nomenclature):
    sel = v[(v.indicateur == indicateur) & (v.nomenclature == nomenclature)]
    return sel["periode"].max()


def series_offres(v):
    """Offres sur 12 mois glissants, par trimestre : famille data et tous métiers, région et France."""
    o = v[(v.indicateur == "OFF_1") & (v.nomenclature == OFFRES_12M) & v.territoire.isin([REGION, FRANCE])]
    data = (o[o.activite.isin(METIERS_DATA)].groupby(["territoire", "periode"])["nombre"].sum()
            .rename("offres_data"))
    tous = o[o.activite == "CUMUL"].set_index(["territoire", "periode"])["nombre"].rename("offres_tous_metiers")
    s = pd.concat([data, tous], axis=1).reset_index().sort_values(["territoire", "periode"])
    # le cumul sur 12 mois n'est complet qu'à partir du 4e trimestre publié (la série commence en 2021T1)
    premiers = sorted(s["periode"].unique())[:3]
    s = s[~s["periode"].isin(premiers)]
    s["part_data_pour_mille"] = s["offres_data"] / s["offres_tous_metiers"] * 1000
    return s


def par_metier(v):
    p_off = trimestre_courant(v, "OFF_1", OFFRES_12M)
    p_de = trimestre_courant(v, "DE_1", DEMANDEURS)
    off = v[(v.indicateur == "OFF_1") & (v.nomenclature == OFFRES_12M) & (v.periode == p_off)]
    de = v[(v.indicateur == "DE_1") & (v.nomenclature == DEMANDEURS) & (v.periode == p_de)]
    lignes = []
    for code, nom in METIERS_DATA.items():
        ligne = {"code_rome": code, "metier": nom}
        for t, suffixe in ((REGION, "pdl"), (FRANCE, "france")):
            n_off = off[(off.activite == code) & (off.territoire == t)]["nombre"].sum()
            n_de = de[(de.activite == code) & (de.territoire == t)]["nombre"].sum()
            ligne[f"offres_12m_{suffixe}"] = n_off
            ligne[f"demandeurs_{suffixe}"] = n_de
            ligne[f"demandeurs_par_offre_{suffixe}"] = round(n_de / n_off, 2) if n_off else None
        lignes.append(ligne)
    m = pd.DataFrame(lignes).sort_values("offres_12m_pdl", ascending=False)
    return m, p_off, p_de


def par_departement(v, p_off):
    o = v[(v.indicateur == "OFF_1") & (v.nomenclature == OFFRES_12M) & (v.periode == p_off)
          & v.territoire.isin(DEPS)]
    data = o[o.activite.isin(METIERS_DATA)].groupby("territoire")["nombre"].sum()
    tous = o[o.activite == "CUMUL"].set_index("territoire")["nombre"]
    d = pd.DataFrame({"offres_data": data, "offres_tous_metiers": tous}).reset_index(names="code_dep")
    d["departement"] = d["code_dep"].map(config.DEPARTEMENTS)
    d["part_data_pour_mille"] = (d["offres_data"] / d["offres_tous_metiers"] * 1000).round(2)
    d["part_des_offres_data_regionales_pct"] = (d["offres_data"] / d["offres_data"].sum() * 100).round(1)
    return d.sort_values("offres_data", ascending=False)


def profil_offres(v, k, p_off):
    """Contrats et niveaux de formation des offres data de la région, pondérés par le nombre d'offres."""
    off = v[(v.indicateur == "OFF_1") & (v.nomenclature == OFFRES_12M) & (v.periode == p_off)
            & (v.territoire == REGION) & v.activite.isin(METIERS_DATA)].set_index("activite")["nombre"]
    kk = k[(k.periode == p_off) & (k.territoire == REGION) & k.activite.isin(METIERS_DATA)].copy()
    kk["offres_estimees"] = kk["pourcentage"] / 100 * kk["activite"].map(off)
    res = {}
    for typ, nom in (("TYPECTR", "contrat"), ("NIVFORM", "formation")):
        s = kk[kk.type_caract == typ].groupby("caract")["offres_estimees"].sum()
        res[nom] = (s / s.sum() * 100).round(1).sort_values(ascending=False).to_dict()
    return res


def tension(v):
    t = v[(v.indicateur == "PERSP_2")]
    annee = t["periode"].max()
    t = t[t.periode == annee]
    pv = t.pivot_table(index="activite", columns=["territoire", "nomenclature"], values="nombre", aggfunc="first")
    lignes = []
    for code, nom in list(METIERS_DATA.items()) + [("CUMUL", "Tous métiers")]:
        if code not in pv.index:
            continue
        lignes.append({"code_rome": code, "metier": nom,
                       "tension_pdl": pv.loc[code].get((REGION, "PERSPECTIVE")),
                       "tension_france": pv.loc[code].get((FRANCE, "PERSPECTIVE")),
                       "manque_main_oeuvre_pdl": pv.loc[code].get((REGION, "MAIN_OEUVRE"))})
    return pd.DataFrame(lignes), annee


def competences(r):
    """Savoirs du ROME pour chaque métier data, et ceux qui correspondent au profil."""
    s = r[r.type == "SAVOIR"].drop_duplicates(["activite", "libelle"]).copy()
    s["metier"] = s["activite"].map(METIERS_DATA)
    s["libelle_norm"] = s["libelle"].map(normaliser)
    s = s[~s["libelle_norm"].str.match(DIPLOME)]
    s["dans_mon_profil"] = s["libelle_norm"].map(
        lambda t: next((nom for nom, m in PROFIL_ROME.items() if re.search(m, t)), None))
    couverture = {}
    for metier, g in s.groupby("metier"):
        couverture[metier] = {"couverture_pct": round(g["dans_mon_profil"].notna().mean() * 100),
                              "nb_savoirs": int(len(g)),
                              "a_acquerir": sorted(g.loc[g["dans_mon_profil"].isna(), "libelle"])}
    couverture = dict(sorted(couverture.items(), key=lambda kv: -kv[1]["couverture_pct"]))
    return s.drop(columns="libelle_norm"), couverture


# ------------------------------------------------------------------ graphiques
def style(ax):
    for c in ("top", "right"):
        ax.spines[c].set_visible(False)


def graphique_cibles(metiers, couverture, dossier, p_off):
    """Où postuler ? Volume d'offres dans la région en fonction de la couverture de mon profil."""
    m = metiers.copy()
    m["couverture"] = m["metier"].map(lambda x: couverture.get(x, {}).get("couverture_pct"))
    m = m.dropna(subset=["couverture"])
    fig, ax = plt.subplots(figsize=(8, 5))
    concurrence = m["demandeurs_par_offre_pdl"].fillna(0)
    points = ax.scatter(m["couverture"], m["offres_12m_pdl"], s=80 + concurrence * 400, c=concurrence,
                        cmap="Oranges", vmin=0, vmax=1, edgecolor=BLEU, linewidth=1)
    decalages = {"Consultant décisionnel - BI": (-20, 10), "Développeur décisionnel - BI": (8, -14),
                 "Ingénieur statisticien": (10, 6), "Chief Data Officer": (8, -10)}
    for _, l in m.iterrows():
        ax.annotate(l["metier"], (l["couverture"], l["offres_12m_pdl"]), xytext=decalages.get(l["metier"], (8, 4)),
                    textcoords="offset points", fontsize=8.5)
    ax.set_xlabel("Part des savoirs du ROME couverts par mon profil (%)")
    ax.set_ylabel(f"Offres en Pays de la Loire (12 mois à {p_off})")
    ax.set_xlim(20, 100)
    ax.set_title("Où postuler ? Volume d'offres et adéquation avec mon profil", loc="left")
    fig.colorbar(points, ax=ax, label="Demandeurs d'emploi par offre")
    style(ax)
    fig.tight_layout(); fig.savefig(dossier / "metiers_cibles.png", dpi=150); plt.close(fig)


def graphiques(series, metiers, deps, dossier, p_off, p_de):
    # 1. évolution des offres data (base 100 au premier trimestre complet)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    courbes = ((REGION, "offres_data", "Métiers data – Pays de la Loire", BLEU, "-"),
               (FRANCE, "offres_data", "Métiers data – France métropolitaine", BLEU, "--"),
               (REGION, "offres_tous_metiers", "Tous métiers – Pays de la Loire", GRIS, "-"))
    for t, col, nom, couleur, trait in courbes:
        s = series[series.territoire == t]
        ax.plot(s.periode, s[col] / s[col].iloc[0] * 100, color=couleur, ls=trait, lw=2, label=nom)
    ax.axhline(100, color="#cccccc", lw=0.8)
    ax.set_ylabel(f"Indice (base 100 = {series.periode.min()})")
    ax.set_title("Offres d'emploi data sur 12 mois glissants", loc="left")
    ax.tick_params(axis="x", rotation=45)
    ax.legend(frameon=False)
    style(ax)
    fig.tight_layout(); fig.savefig(dossier / "evolution_offres_data.png", dpi=150); plt.close(fig)

    # 2. offres et demandeurs par métier (région)
    m = metiers[metiers.offres_12m_pdl > 0].sort_values("offres_12m_pdl")
    fig, ax = plt.subplots(figsize=(8, 5))
    y = range(len(m))
    ax.barh([i + 0.2 for i in y], m.offres_12m_pdl, height=0.4, color=BLEU, label=f"Offres (12 mois à {p_off})")
    ax.barh([i - 0.2 for i in y], m.demandeurs_pdl, height=0.4, color=ORANGE, label=f"Demandeurs d'emploi ABC ({p_de})")
    ax.set_yticks(list(y), m.metier)
    ax.set_title("Pays de la Loire : offres et demandeurs par métier data", loc="left")
    ax.legend(frameon=False, loc="lower right")
    style(ax)
    fig.tight_layout(); fig.savefig(dossier / "offres_demandeurs_metiers.png", dpi=150); plt.close(fig)

    # 3. départements
    d = deps.sort_values("offres_data")
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.barh(d.departement, d.offres_data, color=BLEU)
    for i, (n, p) in enumerate(zip(d.offres_data, d.part_des_offres_data_regionales_pct)):
        ax.text(n, i, f"  {n:.0f} ({p:.0f} %)", va="center", fontsize=9)
    ax.set_xlabel(f"Offres data sur 12 mois (à {p_off})")
    ax.set_title("Où sont les offres data dans la région ?", loc="left")
    style(ax)
    fig.tight_layout(); fig.savefig(dossier / "offres_departements.png", dpi=150); plt.close(fig)


def exports_powerbi(pb, series, metiers, deps, tens, savoirs, couverture, profil, res):
    """Tables prêtes pour Power BI : séparateur « ; », décimales « , » (paramètres régionaux français)."""
    opts = dict(index=False, sep=";", decimal=",", encoding="utf-8-sig")

    # évolution : libellé du territoire et indices base 100 au premier trimestre
    s = series.copy()
    s["territoire_libelle"] = s["territoire"].map({REGION: "Pays de la Loire", FRANCE: "France métropolitaine"})
    for col, nom in (("offres_data", "indice_offres_data"), ("offres_tous_metiers", "indice_tous_metiers")):
        s[nom] = (s[col] / s.groupby("territoire")[col].transform("first") * 100).round(1)
    s["part_data_pour_mille"] = s["part_data_pour_mille"].round(2)
    s.to_csv(pb / "evolution_offres.csv", **opts)

    # métiers : offres, demandeurs, tension et adéquation avec le profil dans une seule table
    m = metiers.merge(tens[["code_rome", "tension_pdl", "tension_france"]], on="code_rome", how="left")
    m["couverture_profil_pct"] = m["metier"].map(lambda x: couverture.get(x, {}).get("couverture_pct"))
    m["competences_a_acquerir"] = m["metier"].map(lambda x: " · ".join(couverture.get(x, {}).get("a_acquerir", [])))
    m.to_csv(pb / "metiers.csv", **opts)

    deps.to_csv(pb / "departements.csv", **opts)

    sv = savoirs.copy()
    sv["couvert"] = sv["dans_mon_profil"].notna().map({True: "Oui", False: "Non"})
    sv[["activite", "metier", "libelle", "couvert", "dans_mon_profil"]].to_csv(pb / "savoirs_rome.csv", **opts)

    # indicateurs clés pour les cartes du tableau de bord
    analyste = metiers.set_index("code_rome").loc["M1419"]
    ev = res["evolution_pct"]
    lignes = [
        ("offres_data_pdl", f"Offres data en Pays de la Loire (12 mois à {res['periode_offres']})", res["offres_data_12m_pdl"]),
        ("part_pdl", "Offres data pour 1 000 offres – Pays de la Loire", res["part_offres_data_pour_mille_pdl"]),
        ("part_france", "Offres data pour 1 000 offres – France métropolitaine", res["part_offres_data_pour_mille_france"]),
        ("evol_data_pdl", f"Évolution des offres data depuis {ev['data_pdl']['depuis']} – Pays de la Loire (%)", ev["data_pdl"]["depuis_pct"]),
        ("evol_data_france", f"Évolution des offres data depuis {ev['data_france']['depuis']} – France (%)", ev["data_france"]["depuis_pct"]),
        ("evol_tous_pdl", f"Évolution de toutes les offres depuis {ev['tous_metiers_pdl']['depuis']} – Pays de la Loire (%)", ev["tous_metiers_pdl"]["depuis_pct"]),
        ("concurrence_analyst", "Demandeurs d'emploi par offre de Data analyst – Pays de la Loire", analyste["demandeurs_par_offre_pdl"]),
        ("part_cdi", "Part de CDI dans les offres data (%)", profil["contrat"].get("CDI")),
        ("part_bac5", "Part des offres data demandant Bac+5 (%)", profil["formation"].get(">= Bac + 5")),
        ("part_44", "Part des offres data en Loire-Atlantique (%)", deps.set_index("code_dep").loc["44", "part_des_offres_data_regionales_pct"]),
    ]
    pd.DataFrame(lignes, columns=["cle", "libelle", "valeur"]).to_csv(pb / "indicateurs.csv", **opts)

    # tension.csv est désormais incluse dans metiers.csv
    ancien = pb / "tension.csv"
    if ancien.exists():
        ancien.unlink()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default=str(BASE))
    parser.add_argument("--sortie", default=str(config.RAPPORTS / "marche"))
    args = parser.parse_args()
    sortie = Path(args.sortie)
    (sortie / "powerbi").mkdir(parents=True, exist_ok=True)

    v, k, r = charger(args.base)
    series = series_offres(v)
    metiers, p_off, p_de = par_metier(v)
    deps = par_departement(v, p_off)
    profil = profil_offres(v, k, p_off)
    tens, annee_tension = tension(v)
    savoirs, couverture = competences(r)

    reg = series[(series.territoire == REGION) & (series.periode == p_off)].iloc[0]
    fr = series[(series.territoire == FRANCE) & (series.periode == p_off)].iloc[0]
    def evolution(t, col):
        x = series[series.territoire == t].set_index("periode")[col]
        return {"depuis": x.index[0], "depuis_pct": round((x.iloc[-1] / x.iloc[0] - 1) * 100, 1),
                "pic": x.idxmax(), "depuis_pic_pct": round((x.iloc[-1] / x.max() - 1) * 100, 1)}
    resultats = {
        "periode_offres": p_off, "periode_demandeurs": p_de, "annee_tension": annee_tension,
        "offres_data_12m_pdl": int(reg.offres_data),
        "part_offres_data_pour_mille_pdl": round(reg.part_data_pour_mille, 2),
        "part_offres_data_pour_mille_france": round(fr.part_data_pour_mille, 2),
        "evolution_pct": {"data_pdl": evolution(REGION, "offres_data"),
                          "tous_metiers_pdl": evolution(REGION, "offres_tous_metiers"),
                          "data_france": evolution(FRANCE, "offres_data"),
                          "tous_metiers_france": evolution(FRANCE, "offres_tous_metiers")},
        "par_metier": metiers.to_dict(orient="records"),
        "par_departement": deps.to_dict(orient="records"),
        "profil_offres_data_pdl": profil,
        "tension": tens.to_dict(orient="records"),
        "profil_vs_rome": couverture,
        "note": "Effectifs arrondis à la dizaine par France Travail (secret statistique). "
                "La tension est publiée par grande famille professionnelle : plusieurs métiers partagent la même valeur.",
    }
    (sortie / "resultats.json").write_text(json.dumps(resultats, ensure_ascii=False, indent=2, default=float),
                                           encoding="utf-8")
    graphiques(series, metiers, deps, sortie, p_off, p_de)
    graphique_cibles(metiers, couverture, sortie, p_off)

    exports_powerbi(sortie / "powerbi", series, metiers, deps, tens, savoirs, couverture, profil, resultats)
    print(json.dumps(resultats, ensure_ascii=False, indent=2, default=float))


if __name__ == "__main__":
    main()

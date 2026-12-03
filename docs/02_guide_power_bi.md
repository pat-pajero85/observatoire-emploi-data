# Guide Power BI : tableau de bord du marché data

Fichiers à charger : `reports/marche/powerbi/` (séparateur « ; », décimales « , », encodage UTF-8).
Fichier à enregistrer : `reports/marche/DASHBOARD_MARCHE.pbix`.

## 1. Charger les données

1. **Accueil → Obtenir les données → Texte/CSV**, puis choisir `indicateurs.csv`.
2. Dans l'aperçu : **Origine du fichier** = *65001 : Unicode (UTF-8)*, **Délimiteur** = *Point-virgule*.
   Cliquer sur **Transformer les données** (pas « Charger »).
3. Recommencer pour `evolution_offres.csv`, `metiers.csv`, `departements.csv` et `savoirs_rome.csv`
   (dans Power Query : **Accueil → Nouvelle source → Texte/CSV**).
4. Vérifier les types dans Power Query (icône à gauche du nom de colonne) :

   | Table | Colonnes en **Texte** | Colonnes en **Nombre décimal** |
   |---|---|---|
   | indicateurs | cle, libelle | valeur |
   | evolution_offres | territoire, periode, territoire_libelle | part_data_pour_mille, indice_offres_data, indice_tous_metiers |
   | metiers | code_rome, metier, competences_a_acquerir | demandeurs_par_offre_pdl, demandeurs_par_offre_france |
   | departements | code_dep, departement | part_data_pour_mille, part_des_offres_data_regionales_pct |
   | savoirs_rome | tout | — |

   Les autres colonnes numériques restent en *Nombre entier*. Si une colonne comme `territoire` affiche
   des erreurs (« FMO » n'est pas un nombre), la passer en Texte.
5. **Accueil → Fermer et appliquer**.

## 2. Relation

Vue **Modèle** (icône à gauche) : faire glisser `metiers[code_rome]` sur `savoirs_rome[activite]`
(cardinalité *Un à plusieurs*, filtrage *Unique*). Supprimer toute autre relation créée automatiquement.

## 3. Thème

**Affichage → Thèmes → Personnaliser le thème actuel → Texte** : police **Georgia** pour le texte général,
les titres et les cartes. Couleurs conseillées : bleu `#1F4E79`, orange `#E07B39`, gris `#9AA5B1`.

## 4. Page 1 – « Le marché data en Pays de la Loire »

1. **Zone de texte** en haut : *Le marché de l'emploi data en Pays de la Loire* ; en dessous, en petit :
   *Offres sur 12 mois à fin juin 2026 – source : France Travail, API Marché du travail.*
2. **Quatre cartes** (visuel *Carte*), chacune avec le champ `indicateurs[valeur]` et un filtre sur
   `cle` (volet **Filtres → Filtres sur ce visuel → cle → Filtrage de base**, cocher une seule valeur) :

   | Carte | cle | Titre de la carte | Format |
   |---|---|---|---|
   | 1 | offres_data_pdl | Offres data (12 mois) | 0 décimale, séparateur de milliers |
   | 2 | evol_data_pdl | Évolution depuis fin 2021 (%) | 1 décimale |
   | 3 | evol_data_france | Évolution en France (%) | 1 décimale |
   | 4 | part_44 | Part en Loire-Atlantique (%) | 0 décimale |

   Pour chaque carte : **Format → Valeur de légende → désactivée**, **Titre → activé** avec le texte du tableau.
3. **Graphique en courbes** – table `evolution_offres` :
   - Axe X : `periode` ; Axe Y : `indice_offres_data` ; Légende : `territoire_libelle`.
   - Trier l'axe par `periode` croissant (bouton **…** du visuel → **Trier l'axe**).
   - Titre : *Offres data sur 12 mois glissants (base 100 = fin 2021)*.
4. **Graphique à barres groupées** (barres horizontales) – table `departements` :
   - Axe Y : `departement` ; Axe X : `offres_data` ; tri décroissant sur `offres_data`.
   - **Étiquettes de données** activées. Titre : *Offres data par département*.

## 5. Page 2 – « Où postuler ? »

1. **Nuage de points** – table `metiers` :
   - Valeurs : `metier` ; Axe X : `couverture_profil_pct` ; Axe Y : `offres_12m_pdl` ;
     Taille : `demandeurs_par_offre_pdl`.
   - **Format → Étiquettes de catégorie → activées**.
   - Titre : *Volume d'offres et adéquation avec mon profil* ; titres d'axes : *Savoirs du ROME couverts
     par mon profil (%)* et *Offres en Pays de la Loire (12 mois)*.
2. **Tableau** – table `metiers` : `metier`, `offres_12m_pdl`, `demandeurs_par_offre_pdl`, `tension_pdl`,
   `couverture_profil_pct`.
   - Renommer les colonnes (double-clic dans le volet Champs du visuel) : *Métier*, *Offres*,
     *Demandeurs par offre*, *Tension (1-5)*, *Profil couvert (%)*.
   - **Mise en forme conditionnelle → Barres de données** sur *Profil couvert (%)*.
3. **Tableau** – table `savoirs_rome` : `libelle`, `couvert`. Titre : *Savoirs du métier sélectionné*.
   Grâce à la relation, cliquer sur un métier dans le nuage ou le premier tableau filtre cette liste.
   **Mise en forme conditionnelle → Couleur d'arrière-plan** sur `couvert` (règle : *Oui* en vert clair,
   *Non* en orange clair).

## 6. Enregistrer et publier

- **Fichier → Enregistrer sous** : `reports/marche/DASHBOARD_MARCHE.pbix`.
- Pour le README : capture de chaque page (outil Capture d'écran de Windows, `Win + Maj + S`) enregistrée
  dans `reports/marche/dashboard_page1.png` et `dashboard_page2.png`.

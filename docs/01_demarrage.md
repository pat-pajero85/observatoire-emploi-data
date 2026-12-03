# Guide de démarrage

## 1. Obtenir l'accès à l'API France Travail (une seule fois)

1. Va sur [francetravail.io](https://francetravail.io) et crée un compte développeur (gratuit).
2. Dans ton espace, crée une **application**. Nom : « Observatoire emploi data » ; description :
   « Projet personnel d'analyse des offres d'emploi data en Pays de la Loire ».
3. Dans le catalogue des API, ajoute l'API **Offres d'emploi** (v2) à cette application et accepte ses
   conditions d'utilisation.
4. Récupère l'**identifiant client** et la **clé secrète** de l'application.
5. Dans le dossier du projet, copie `.env.example` en `.env` et colle-les à la place des valeurs d'exemple.

Les libellés du site peuvent changer légèrement. Le fichier `.env` est exclu de Git : ne le publie jamais
et ne le partage avec personne.

## 2. Premier lancement

```bash
mon_env\Scripts\activate
python src/collecte.py
python src/transformation.py
python src/analyse.py
```

La première collecte récupère les offres publiées sur les 31 derniers jours (environ 50 requêtes,
une à deux minutes). Si un message « plafond de 1 150 atteint » s'affiche, une requête renvoie plus
d'offres que l'API n'en donne en une fois : il faudra la découper.

## 3. Collecter chaque jour

Relance `python src/collecte.py` une fois par jour pendant au moins 4 semaines. Pour l'automatiser sous
Windows, crée une tâche dans le **Planificateur de tâches** :

- Programme : `C:\chemin\vers\le\projet\mon_env\Scripts\python.exe`
- Arguments : `src\collecte.py`
- Démarrer dans : `C:\chemin\vers\le\projet`
- Déclencheur : tous les jours à 8 h

## 4. Power BI

Les fichiers `reports/powerbi/offres.csv` et `competences.csv` (séparateur « ; », décimales « , »)
se chargent avec **Obtenir les données → Texte/CSV**. Relation : `offres[id]` 1 → * `competences[id]`.

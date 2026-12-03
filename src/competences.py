"""Repérage des compétences techniques dans le texte des offres.

Chaque compétence est cherchée par une expression régulière sur le texte normalisé
(minuscules, sans accents). Les pièges connus sont traités à part : « R » (une seule lettre)
et « Tableau » (confondu avec « tableau de bord »).
"""
import re
import unicodedata


def normaliser(texte):
    texte = unicodedata.normalize("NFKD", texte or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", texte.lower())


# nom affiché -> (catégorie, expression régulière sur le texte normalisé)
COMPETENCES = {
    # Langages
    "Python": ("Langages", r"\bpython\b"),
    "SQL": ("Langages", r"\bsql\b|\bt-sql\b|\bpl/sql\b"),
    "R": ("Langages", r"\brstudio\b|\blangage r\b|\b(python|sql)\s*(/|,|ou|et)\s*r\b|\br\s*(/|,|ou|et)\s*(python|sql)\b"),
    "VBA": ("Langages", r"\bvba\b|\bmacros? excel\b"),
    "DAX": ("Langages", r"\bdax\b"),
    "SAS": ("Langages", r"\bsas (base|guide|enterprise|viya)\b|\blogiciel sas\b|\b(python|sql|r)\s*(/|,|ou|et)\s*sas\b|\bsas\s*(/|,|ou|et)\s*(python|sql|r)\b"),
    "Scala": ("Langages", r"\bscala\b"),
    "Java": ("Langages", r"\bjava\b(?!script)"),
    # BI et visualisation
    "Power BI": ("BI & dataviz", r"\bpower ?bi\b|\bpowerbi\b"),
    "Power Query": ("BI & dataviz", r"\bpower ?query\b"),
    "Tableau": ("BI & dataviz", r"\btableau (software|desktop|server|cloud|prep)\b|\b(power ?bi|qlik\w*|looker)\s*(/|,|ou|et)\s*tableau\b(?! de)|\btableau\s*(/|,|ou)\s*(power ?bi|qlik|looker)\b"),
    "Qlik": ("BI & dataviz", r"\bqlik ?(sense|view)?\b"),
    "Looker Studio": ("BI & dataviz", r"\blooker( studio)?\b|\bdata studio\b"),
    "Business Objects": ("BI & dataviz", r"\bbusiness ?objects\b|\bwebi\b|\bsap bo\b"),
    "Excel": ("BI & dataviz", r"\bexcel\b"),
    "Data visualisation": ("BI & dataviz", r"\bdata ?vi[sz]\w*|\bdatavi[sz]\w*|\bvisuali[sz]ation de(s)? donnees\b"),
    # Bases de données
    "PostgreSQL": ("Bases de données", r"\bpostgre(s|sql)?\b"),
    "MySQL": ("Bases de données", r"\bmysql\b|\bmariadb\b"),
    "SQL Server": ("Bases de données", r"\bsql server\b|\bmssql\b|\bssis\b|\bssrs\b|\bssas\b"),
    "Oracle": ("Bases de données", r"\boracle\b"),
    "MongoDB": ("Bases de données", r"\bmongo ?db\b|\bnosql\b"),
    "Snowflake": ("Bases de données", r"\bsnowflake\b"),
    "BigQuery": ("Bases de données", r"\bbig ?query\b"),
    # Cloud, big data, ingénierie
    "Spark": ("Cloud & big data", r"\b(py)?spark\b"),
    "Hadoop": ("Cloud & big data", r"\bhadoop\b|\bhive\b"),
    "Kafka": ("Cloud & big data", r"\bkafka\b"),
    "Airflow": ("Cloud & big data", r"\bairflow\b"),
    "dbt": ("Cloud & big data", r"\bdbt\b"),
    "Databricks": ("Cloud & big data", r"\bdatabricks\b"),
    "Azure": ("Cloud & big data", r"\bazure\b|\bfabric\b"),
    "AWS": ("Cloud & big data", r"\baws\b|\bamazon web services\b|\bredshift\b"),
    "GCP": ("Cloud & big data", r"\bgcp\b|\bgoogle cloud\b"),
    "Docker": ("Cloud & big data", r"\bdocker\b|\bkubernetes\b"),
    "Git": ("Cloud & big data", r"\bgit(hub|lab)?\b"),
    "Talend": ("Cloud & big data", r"\btalend\b"),
    "Alteryx / Dataiku": ("Cloud & big data", r"\balteryx\b|\bdataiku\b|\bknime\b"),
    "API": ("Cloud & big data", r"\bapi\b|\bapis\b|\brest\b"),
    # Analyse, statistiques, IA
    "Statistiques": ("Analyse & IA", r"\bstatistique\w*|\beconometr\w*"),
    "Machine learning": ("Analyse & IA", r"\bmachine learning\b|\bapprentissage automatique\b|\bmodeles? predictifs?\b"),
    "IA générative": ("Analyse & IA", r"\bia generative\b|\bllms?\b|\bgenai\b|\bchatgpt\b|\bcopilot\b|\bintelligence artificielle generative\b"),
    "pandas": ("Analyse & IA", r"\bpandas\b"),
    "scikit-learn": ("Analyse & IA", r"\bscikit|\bsklearn\b"),
    # Méthodes et gestion des données
    "ETL": ("Méthodes", r"\betl\b|\belt\b|\bflux de donnees\b"),
    "Modélisation de données": ("Méthodes", r"\bmodelisation (des |de )?donnees\b|\bmodele de donnees\b|\bdata ?model\w*|\bentrepot de donnees\b|\bdata ?warehouse\b|\bschema en etoile\b"),
    "Qualité des données": ("Méthodes", r"\bqualite (des |de la )?donnees?\b|\bdata quality\b|\bfiabilis\w+ (des |les )?donnees\b"),
    "Gouvernance / RGPD": ("Méthodes", r"\bgouvernance\b|\brgpd\b|\bgdpr\b|\bdata steward\w*|\bmaster data\b|\bmdm\b"),
    "Agile": ("Méthodes", r"\bagile\b|\bscrum\b|\bkanban\b|\bjira\b"),
    # Outils métier
    "SAP": ("Outils métier", r"\bsap\b(?! bo)"),
    "CRM / Salesforce": ("Outils métier", r"\bcrm\b|\bsalesforce\b|\bhubspot\b"),
    "Google Analytics": ("Outils métier", r"\bgoogle analytics\b|\bga4\b|\bmatomo\b"),
    # Langues
    "Anglais": ("Langues", r"\banglais\b|\benglish\b"),
}

_REGEX = {nom: re.compile(motif) for nom, (_, motif) in COMPETENCES.items()}


def extraire(texte):
    """Renvoie la liste triée des compétences trouvées dans un texte."""
    t = normaliser(texte)
    return sorted(nom for nom, rx in _REGEX.items() if rx.search(t))


def categorie(nom):
    return COMPETENCES[nom][0]

"""Client minimal de l'API « Offres d'emploi v2 » de France Travail (francetravail.io).

Authentification OAuth2 (client credentials), pagination par tranches de 150 offres,
pause entre les appels et nouvel essai en cas de limite de débit (HTTP 429).
"""
import os
import time

import requests

URL_JETON = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire"
URL_RECHERCHE = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"
SCOPE = os.getenv("FT_SCOPE", "api_offresdemploiv2 o2dsoffre")

TAILLE_PAGE = 150      # maximum autorisé par appel
DEBUT_MAX = 1000       # l'API refuse un début de plage au-delà de 1000 (soit 1 150 offres par requête)
PAUSE = 0.15           # l'API accepte environ 10 appels par seconde


class ClientFranceTravail:
    def __init__(self, client_id=None, client_secret=None, session=None):
        self.client_id = client_id or os.getenv("FT_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("FT_CLIENT_SECRET")
        if not self.client_id or not self.client_secret:
            raise RuntimeError("Identifiants manquants : renseigne FT_CLIENT_ID et FT_CLIENT_SECRET dans le fichier .env")
        self.session = session or requests.Session()
        self._jeton, self._expiration = None, 0.0

    def jeton(self):
        if self._jeton and time.time() < self._expiration - 60:
            return self._jeton
        r = self.session.post(URL_JETON, data={
            "grant_type": "client_credentials", "client_id": self.client_id,
            "client_secret": self.client_secret, "scope": SCOPE}, timeout=30)
        r.raise_for_status()
        donnees = r.json()
        self._jeton = donnees["access_token"]
        self._expiration = time.time() + int(donnees.get("expires_in", 1499))
        return self._jeton

    def _appel(self, params, essais=5):
        for essai in range(essais):
            r = self.session.get(URL_RECHERCHE, params=params, timeout=30,
                                 headers={"Authorization": f"Bearer {self.jeton()}", "Accept": "application/json"})
            if r.status_code == 429:                       # trop d'appels : on attend et on réessaie
                time.sleep(float(r.headers.get("Retry-After", 2 ** essai)))
                continue
            if r.status_code == 401:                       # jeton expiré
                self._jeton = None
                continue
            time.sleep(PAUSE)
            return r
        r.raise_for_status()
        return r

    def rechercher(self, **criteres):
        """Renvoie (offres, total annoncé par l'API). Parcourt les pages jusqu'à 1 150 offres."""
        offres, debut, total = [], 0, None
        while debut <= DEBUT_MAX:
            fin = debut + TAILLE_PAGE - 1
            r = self._appel({**criteres, "range": f"{debut}-{fin}"})
            if r.status_code == 204:                       # aucune offre
                break
            if r.status_code not in (200, 206):
                raise RuntimeError(f"Erreur API {r.status_code} : {r.text[:300]}")
            offres += r.json().get("resultats", [])
            total = total_annonce(r.headers.get("Content-Range"), len(offres))
            debut += TAILLE_PAGE
            if debut >= total:
                break
        return offres, total or 0


def total_annonce(content_range, defaut):
    """'offres 0-149/2345' -> 2345."""
    if content_range and "/" in content_range:
        try:
            return int(content_range.rsplit("/", 1)[1])
        except ValueError:
            pass
    return defaut

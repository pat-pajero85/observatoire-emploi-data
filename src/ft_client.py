"""Client générique pour les API de francetravail.io (authentification OAuth2 « client credentials »).

Chaque API a ses propres « scopes » : on demande un jeton par API, ce qui permet de savoir
précisément laquelle n'est pas encore autorisée sur l'application.
"""
import os
import time

import requests

URLS_JETON = [
    "https://authentification-partenaire.francetravail.io/connexion/oauth2/access_token?realm=/partenaire",
    "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=%2Fpartenaire",
]

API = {
    "marche": {"base": "https://api.francetravail.io/partenaire/stats-offres-demandes-emploi",
               "scope": "api_stats-offres-demandes-emploiv1 offresetdemandesemploi"},
    "metiers": {"base": "https://api.francetravail.io/partenaire/rome-metiers",
                "scope": "api_rome-metiersv1 nomenclatureRome"},
    "competences": {"base": "https://api.francetravail.io/partenaire/rome-competences",
                    "scope": "api_rome-competencesv1 nomenclatureRome"},
}


class ErreurAPI(RuntimeError):
    pass


class ClientFT:
    def __init__(self, api, pause=1.0, session=None):
        self.base, self.scope = API[api]["base"], API[api]["scope"]
        self.nom, self.pause = api, pause
        self.id = os.getenv("FT_CLIENT_ID", "").strip()
        self.secret = os.getenv("FT_CLIENT_SECRET", "").strip()
        if not self.id.startswith("PAR_") or not self.secret:
            raise ErreurAPI("Fichier .env incomplet : FT_CLIENT_ID doit commencer par PAR_ et FT_CLIENT_SECRET doit être rempli.")
        self.session = session or requests.Session()
        self._jeton, self._expiration = None, 0.0

    def jeton(self):
        if self._jeton and time.time() < self._expiration - 60:
            return self._jeton
        erreurs = []
        for url in URLS_JETON:
            try:
                r = self.session.post(url, timeout=30, data={
                    "grant_type": "client_credentials", "client_id": self.id,
                    "client_secret": self.secret, "scope": self.scope})
            except requests.RequestException as e:
                erreurs.append(f"{url.split('/')[2]} : {e.__class__.__name__}")
                continue
            if r.ok:
                d = r.json()
                self._jeton = d["access_token"]
                self._expiration = time.time() + int(d.get("expires_in", 1499))
                return self._jeton
            erreurs.append(f"{url.split('/')[2]} : HTTP {r.status_code} {r.text[:200]}")
        raise ErreurAPI(f"Jeton refusé pour l'API « {self.nom} » :\n  " + "\n  ".join(erreurs))

    def appel(self, methode, chemin, essais=5, **kwargs):
        for essai in range(essais):
            r = self.session.request(methode, self.base + chemin, timeout=60, headers={
                "Authorization": f"Bearer {self.jeton()}", "Accept": "application/json"}, **kwargs)
            if r.status_code == 429:
                time.sleep(float(r.headers.get("Retry-After", 2 ** essai)))
                continue
            if r.status_code == 401 and essai == 0:
                self._jeton = None
                continue
            time.sleep(self.pause)
            if r.status_code == 204:
                return None
            if not r.ok:
                raise ErreurAPI(f"{methode} {chemin} -> HTTP {r.status_code} : {r.text[:400]}")
            return r.json()
        raise ErreurAPI(f"{methode} {chemin} : trop de refus (429)")

    def get(self, chemin, **params):
        return self.appel("GET", chemin, params=params or None)

    def post(self, chemin, corps):
        return self.appel("POST", chemin, json=corps)

"""Client du serveur GPU (notebook Kaggle exposé par ngrok) : yoruba parlé et écrit."""

import logging

import requests

from app.config import KAGGLE_API_KEY, KAGGLE_API_URL
from app.moteur.modeles import ErreurMoteur

log = logging.getLogger(__name__)

_DELAI_STT_S = 60
_DELAI_TTS_S = 120
# Limite de la route /tts du serveur ; mieux vaut refuser ici qu'attendre une erreur 422.
TAILLE_MAX_TEXTE = 500
_SIGNATURE_OGG = b"OggS"


def _verifier_configuration() -> None:
    """Refuse d'appeler le serveur tant que son adresse et sa clé manquent."""
    if not KAGGLE_API_URL or not KAGGLE_API_KEY:
        raise ErreurMoteur("serveur GPU non configuré")


def _entetes() -> dict[str, str]:
    """Clé partagée, et contournement de la page d'avertissement de ngrok."""
    return {"X-API-Key": KAGGLE_API_KEY, "ngrok-skip-browser-warning": "1"}


def _appeler(route: str, delai_s: int, **options: object) -> requests.Response:
    """Appelle une route du serveur GPU ; toute erreur devient ErreurMoteur."""
    _verifier_configuration()
    try:
        r = requests.post(
            f"{KAGGLE_API_URL}/{route}",
            headers=_entetes(),
            timeout=delai_s,
            **options,  # type: ignore[arg-type]
        )
    except requests.RequestException as e:
        raise ErreurMoteur(f"serveur GPU injoignable ({route})") from e
    if r.status_code != 200:
        log.error("serveur GPU : %s refusé (%s)", route, r.status_code)
        raise ErreurMoteur(f"serveur GPU : {route} refusé ({r.status_code})")
    return r


def transcrire(audio: bytes) -> str:
    """Transcrit une note vocale yoruba (route /stt). Lève ErreurMoteur en cas d'échec."""
    r = _appeler("stt", _DELAI_STT_S, files={"audio": ("note.ogg", audio)})
    try:
        texte = str(r.json()["texte"]).strip()
    except (ValueError, KeyError, TypeError) as e:
        raise ErreurMoteur("serveur GPU : réponse stt illisible") from e
    if not texte:
        raise ErreurMoteur("serveur GPU : transcription vide")
    return texte


def synthetiser(texte: str) -> bytes:
    """Synthétise une phrase yoruba en ogg/opus (route /tts). Lève ErreurMoteur en cas d'échec."""
    texte = texte.strip()
    if not texte or len(texte) > TAILLE_MAX_TEXTE:
        raise ErreurMoteur("texte à synthétiser vide ou trop long")
    r = _appeler("tts", _DELAI_TTS_S, json={"texte": texte, "format": "ogg"})
    if not r.content.startswith(_SIGNATURE_OGG):
        raise ErreurMoteur("serveur GPU : audio tts invalide")
    return bytes(r.content)

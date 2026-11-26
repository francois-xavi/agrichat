"""Voix française (étape 7a) : Gemini TTS par son interface REST, sortie en ogg/opus."""

import base64
import logging
from typing import Any

import requests

from app.config import GEMINI_API_KEY, GEMINI_MODELES_TTS, GEMINI_VOIX_TTS
from app.moteur import audio
from app.moteur.modeles import ErreurMoteur

log = logging.getLogger(__name__)

_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/{modele}:generateContent"
)
_DELAI_S = 60


def _corps(modele: str, texte: str) -> dict[str, Any]:
    """Requête de synthèse ; la série 3.x et la 2.5 ne décrivent pas la voix de la même façon."""
    if modele.startswith("gemini-3"):
        voix: dict[str, Any] = {"voice": GEMINI_VOIX_TTS}
    else:
        voix = {"prebuiltVoiceConfig": {"voiceName": GEMINI_VOIX_TTS}}
    return {
        "contents": [{"role": "user", "parts": [{"text": texte}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": voix},
        },
    }


def _audio_de(reponse: requests.Response) -> bytes:
    """Extrait l'audio (base64) de la réponse de Gemini."""
    try:
        partie = reponse.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
        donnees = base64.b64decode(partie["data"])
    except (ValueError, KeyError, IndexError, TypeError) as e:
        raise ErreurMoteur("synthèse française : réponse illisible") from e
    if not donnees:
        raise ErreurMoteur("synthèse française : audio vide")
    return donnees


def synthetiser(texte: str) -> bytes:
    """Lit une phrase française et la renvoie en ogg/opus. Lève ErreurMoteur en cas d'échec."""
    if not GEMINI_API_KEY:
        raise ErreurMoteur("clé Gemini manquante")
    for modele in GEMINI_MODELES_TTS:
        try:
            r = requests.post(
                _URL.format(modele=modele),
                headers={"x-goog-api-key": GEMINI_API_KEY},
                json=_corps(modele, texte),
                timeout=_DELAI_S,
            )
            if r.status_code != 200:
                log.warning("synthèse %s refusée (%s)", modele, r.status_code)
                continue
            brut = _audio_de(r)
        except (requests.RequestException, ErreurMoteur) as e:
            log.warning("synthèse %s écartée (%s)", modele, type(e).__name__)
            continue
        # Selon le modèle : un fichier wav complet, ou des échantillons bruts sans en-tête.
        return audio.vers_ogg_opus(brut, brut_pcm_16_bits=not brut.startswith(b"RIFF"))
    raise ErreurMoteur("synthèse vocale française indisponible")

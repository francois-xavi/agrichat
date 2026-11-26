"""Client Gemini par la bibliothèque openai : un seul point d'appel pour tout le moteur."""

import base64
import json
import logging
from typing import Any

import openai

from app.config import GEMINI_API_KEY, GEMINI_BASE_URL, GEMINI_MODELES_LLM
from app.moteur.modeles import ErreurMoteur

log = logging.getLogger(__name__)

_DELAI_S = 30.0


def partie_audio_mp3(mp3: bytes) -> dict[str, Any]:
    """Bloc de message qui transmet un audio mp3 à Gemini."""
    donnees = base64.b64encode(mp3).decode("ascii")
    return {"type": "input_audio", "input_audio": {"data": donnees, "format": "mp3"}}


def _extraire_json(texte: str) -> dict[str, Any]:
    """Isole l'objet JSON d'une réponse, même entourée de texte ou de ```."""
    debut, fin = texte.find("{"), texte.rfind("}")
    if debut < 0 or fin <= debut:
        raise ValueError("pas de JSON")
    # Entre la première « { » et la dernière « } », le JSON valide est forcément un objet.
    donnees: dict[str, Any] = json.loads(texte[debut : fin + 1])
    return donnees


def _client() -> openai.OpenAI:
    """Client configuré pour le point d'accès compatible de Gemini."""
    return openai.OpenAI(
        api_key=GEMINI_API_KEY,
        base_url=GEMINI_BASE_URL,
        timeout=_DELAI_S,
        max_retries=1,
    )


def interroger_json(messages: list[Any]) -> dict[str, Any]:
    """Pose la question au premier modèle de la chaîne qui répond et renvoie son JSON.

    Un modèle saturé (503), trop lent ou qui ne renvoie pas de JSON est écarté au
    profit du suivant. Lève ErreurMoteur si aucun ne répond.
    """
    if not GEMINI_API_KEY:
        raise ErreurMoteur("clé Gemini manquante")
    client = _client()
    for modele in GEMINI_MODELES_LLM:
        try:
            reponse = client.chat.completions.create(
                model=modele, messages=messages, temperature=0
            )
            return _extraire_json(reponse.choices[0].message.content or "")
        except (openai.OpenAIError, ValueError, IndexError) as e:
            log.warning("modèle %s écarté (%s)", modele, type(e).__name__)
    raise ErreurMoteur("aucun modèle Gemini n'a répondu")

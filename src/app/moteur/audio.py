"""Conversions audio avec ffmpeg (étapes 1 et 8 du moteur vocal)."""

import logging
import subprocess

from app.moteur.modeles import ErreurMoteur

log = logging.getLogger(__name__)

_DELAI_FFMPEG_S = 60
# Fréquence des échantillons bruts renvoyés par la synthèse vocale de Gemini.
FREQUENCE_PCM_GEMINI = 24000


def _ffmpeg(arguments: list[str], entree: bytes) -> bytes:
    """Lance ffmpeg (entrée et sortie par tuyau) et renvoie la sortie."""
    try:
        r = subprocess.run(
            ["ffmpeg", "-v", "error", *arguments],
            input=entree,
            capture_output=True,
            timeout=_DELAI_FFMPEG_S,
            check=False,
        )
    except FileNotFoundError as e:
        raise ErreurMoteur("ffmpeg n'est pas installé") from e
    except subprocess.TimeoutExpired as e:
        raise ErreurMoteur("ffmpeg a dépassé le délai") from e
    if r.returncode != 0 or not r.stdout:
        log.warning("ffmpeg a échoué : %s", r.stderr[:200].decode(errors="replace"))
        raise ErreurMoteur("conversion audio impossible")
    return bytes(r.stdout)


def vers_ogg(donnees: bytes) -> bytes:
    """Convertit un audio quelconque (webm du navigateur…) en ogg/opus, comme une note WhatsApp."""
    return _ffmpeg(
        [
            "-i",
            "pipe:0",
            "-ac",
            "1",
            "-c:a",
            "libopus",
            "-b:a",
            "32k",
            "-f",
            "ogg",
            "pipe:1",
        ],
        donnees,
    )


def vers_mp3_16k(donnees: bytes) -> bytes:
    """Convertit un audio quelconque (note vocale ogg, wav…) en mp3 mono 16 kHz.

    Format accepté par Gemini et sûr à produire dans un tuyau (pas d'en-tête de taille).
    """
    return _ffmpeg(
        [
            "-i",
            "pipe:0",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-b:a",
            "32k",
            "-f",
            "mp3",
            "pipe:1",
        ],
        donnees,
    )


def vers_ogg_opus(donnees: bytes, brut_pcm_16_bits: bool = False) -> bytes:
    """Encode en ogg/opus, le format des notes vocales WhatsApp.

    Avec ``brut_pcm_16_bits``, ``donnees`` sont des échantillons bruts mono sans
    en-tête à 24 kHz (sortie de la synthèse de Gemini) ; sinon ffmpeg reconnaît
    le conteneur (wav, ogg…).
    """
    entree = ["-i", "pipe:0"]
    if brut_pcm_16_bits:
        entree = ["-f", "s16le", "-ar", str(FREQUENCE_PCM_GEMINI), "-ac", "1", *entree]
    return _ffmpeg(
        [
            *entree,
            "-c:a",
            "libopus",
            "-b:a",
            "32k",
            "-application",
            "voip",
            "-f",
            "ogg",
            "pipe:1",
        ],
        donnees,
    )

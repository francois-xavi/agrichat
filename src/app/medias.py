"""Réponses audio gardées en mémoire le temps que le canal WhatsApp vienne les chercher.

Twilio n'accepte pas de fichier joint : il télécharge l'audio depuis une URL publique.
"""

import secrets
import time
from collections import OrderedDict

_DUREE_S = 15 * 60
_MAX_FICHIERS = 50
_fichiers: OrderedDict[str, tuple[float, bytes]] = OrderedDict()


def deposer(contenu: bytes) -> str:
    """Garde l'audio et renvoie une clé impossible à deviner."""
    cle = secrets.token_urlsafe(24)
    _fichiers[cle] = (time.monotonic(), contenu)
    while len(_fichiers) > _MAX_FICHIERS:
        _fichiers.popitem(last=False)
    return cle


def lire(cle: str) -> bytes | None:
    """Renvoie l'audio s'il existe encore et n'a pas expiré."""
    entree = _fichiers.get(cle)
    if entree is None:
        return None
    depose_le, contenu = entree
    if time.monotonic() - depose_le > _DUREE_S:
        _fichiers.pop(cle, None)
        return None
    return contenu

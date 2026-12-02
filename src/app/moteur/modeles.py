"""Types communs du moteur vocal."""

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum


class Langue(StrEnum):
    """Langue d'une note vocale."""

    FRANCAIS = "fr"
    YORUBA = "yo"


class ErreurMoteur(Exception):
    """Échec d'une étape du moteur : l'appelant doit retomber sur le menu.

    Le message ne contient jamais le texte ni l'audio de l'utilisateur.
    """


class DemandeIncomplete(ErreurMoteur):
    """La note est comprise, mais le produit ou la ville manque ou n'a pas de prix.

    ``produit_id`` est renseigné quand le produit est connu : le bot peut alors
    proposer directement le menu des villes de ce produit.
    """

    def __init__(self, produit_id: int | None = None) -> None:
        """Mémorise le produit déjà identifié, s'il y en a un."""
        super().__init__("demande incomplète")
        self.produit_id = produit_id


@dataclass(frozen=True)
class Termes:
    """Ce que l'utilisateur a demandé, en noms bruts à rapprocher de la base."""

    produit: str | None = None
    ville: str | None = None


@dataclass(frozen=True)
class Reponse:
    """Réponse du moteur : le texte (avec les chiffres) est prêt tout de suite, l'audio vient ensuite.

    L'audio peut être déjà là (``audio_ogg``) ou à fabriquer (``voix``, qui peut durer
    plusieurs secondes) : l'appelant envoie le texte d'abord, puis demande ``audio()``.
    """

    texte: str
    audio_ogg: bytes | None
    langue: Langue
    voix: Callable[[], bytes | None] | None = field(
        default=None, compare=False, repr=False
    )

    def audio(self) -> bytes | None:
        """Audio de la réponse, fabriqué maintenant s'il ne l'était pas ; None s'il n'y en a pas."""
        if self.audio_ogg is None and self.voix is not None:
            return self.voix()
        return self.audio_ogg

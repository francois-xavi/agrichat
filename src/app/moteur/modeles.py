"""Types communs du moteur vocal."""

from dataclasses import dataclass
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
    """Réponse du moteur : le texte (avec les chiffres) est toujours là, l'audio si possible."""

    texte: str
    audio_ogg: bytes | None
    langue: Langue

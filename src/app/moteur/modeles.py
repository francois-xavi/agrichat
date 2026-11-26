"""Types communs du moteur vocal."""

from enum import StrEnum


class Langue(StrEnum):
    """Langue d'une note vocale."""

    FRANCAIS = "fr"
    YORUBA = "yo"


class ErreurMoteur(Exception):
    """Échec d'une étape du moteur : l'appelant doit retomber sur le menu.

    Le message ne contient jamais le texte ni l'audio de l'utilisateur.
    """

"""Outils de texte communs au moteur et au calcul du revenu net."""

import re
import unicodedata


def normaliser(texte: str) -> str:
    """Minuscules, sans accents ni ponctuation (« N'Dali » -> « n dali »)."""
    decompose = unicodedata.normalize("NFD", texte)
    sans_accents = "".join(c for c in decompose if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", sans_accents.lower()).strip()

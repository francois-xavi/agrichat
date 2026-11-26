"""Détection du produit et de la ville demandés, et rapprochement avec la base (étape 4)."""

import difflib
import re
import unicodedata
from collections.abc import Sequence
from typing import Any

from app.moteur import llm, prompts
from app.moteur.modeles import Termes

_SEUIL_RESSEMBLANCE = 0.8
_ABSENT = {"", "null", "none", "aucun", "n/a"}


def normaliser(texte: str) -> str:
    """Minuscules, sans accents ni ponctuation (« N'Dali » -> « n dali »)."""
    decompose = unicodedata.normalize("NFD", texte)
    sans_accents = "".join(c for c in decompose if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", sans_accents.lower()).strip()


def nettoyer_terme(valeur: object) -> str | None:
    """Garde un nom exploitable ; null, vide ou valeur non textuelle deviennent None."""
    if not isinstance(valeur, str):
        return None
    propre = valeur.strip()
    return None if propre.lower() in _ABSENT else propre


def rapprocher(nom: str | None, candidats: Sequence[str]) -> str | None:
    """Renvoie le candidat qui correspond à ``nom`` : nom entier, premier mot ou faute légère."""
    cible = normaliser(nom or "")
    if not cible:
        return None
    # « Maïs Grain Sec » se retrouve aussi par son premier mot : « mais », « maïs », « mai »...
    cles: dict[str, str] = {}
    for candidat in candidats:
        n = normaliser(candidat)
        cles.setdefault(n, candidat)
        cles.setdefault(n.split(" ")[0], candidat)
    if cible in cles:
        return cles[cible]
    proches = difflib.get_close_matches(
        cible, list(cles), n=1, cutoff=_SEUIL_RESSEMBLANCE
    )
    return cles[proches[0]] if proches else None


def marche_court(marche: str) -> str:
    """« Marché de Dantokpa » -> « Dantokpa »."""
    return re.sub(
        r"^march[ée]\s+(de\s+|du\s+|d')", "", marche.strip(), flags=re.IGNORECASE
    )


def descriptions_villes(marches: list[dict[str, Any]]) -> list[str]:
    """Lignes présentées au modèle : « Cotonou (marché de Dantokpa) »."""
    return [
        f"{(m['ville'] or m['marche']).title()} (marché de {marche_court(m['marche'])})"
        for m in marches
    ]


def trouver_produit(
    nom: str | None, produits: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """Produit de la base qui correspond au nom compris, ou None."""
    choisi = rapprocher(nom, [p["produit"] for p in produits])
    return next((p for p in produits if p["produit"] == choisi), None)


def trouver_marche(
    nom: str | None, marches: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """Marché dont la ville ou le nom correspond au nom compris, ou None."""
    par_alias: dict[str, dict[str, Any]] = {}
    for m in marches:
        for alias in (m["ville"], marche_court(m["marche"]), m["marche"]):
            if alias:
                par_alias.setdefault(alias, m)
    choisi = rapprocher(nom, list(par_alias))
    return par_alias.get(choisi) if choisi else None


def extraire(texte: str, produits: list[str], villes: list[str]) -> Termes:
    """Relève produit et ville dans une transcription yoruba (appel du modèle)."""
    donnees = llm.interroger_json(
        [
            {"role": "system", "content": prompts.nlu(produits, villes)},
            {"role": "user", "content": f"<<<\n{texte}\n>>>"},
        ]
    )
    return Termes(
        produit=nettoyer_terme(donnees.get("produit")),
        ville=nettoyer_terme(donnees.get("ville")),
    )

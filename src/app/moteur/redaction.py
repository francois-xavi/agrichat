"""Phrase parlée de la réponse (étape 6) : le prix vient toujours de la base."""

import json
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.moteur import llm, prompts
from app.moteur.modeles import ErreurMoteur
from app.moteur.nlu import contient_nom, marche_court, normaliser
from app.moteur.referentiel import NOMS_PRODUITS_YORUBA
from app.moteur.serveur_gpu import TAILLE_MAX_TEXTE


def prix_entier(prix: Decimal) -> int:
    """Prix arrondi au franc : on ne lit pas de décimales à l'oral."""
    return int(prix.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _unite_parlee(unite: str) -> str:
    """Unité dite à voix haute (« FCFA/kg » -> « francs CFA le kilo »)."""
    return "francs CFA le kilo" if unite == "FCFA/kg" else unite


def _lieu(ligne: dict[str, Any]) -> str:
    """Marché, suivi de la ville entre parenthèses quand on la connaît."""
    return str(ligne["marche"]) + (
        f" ({ligne['ville'].title()})" if ligne["ville"] else ""
    )


def phrase_francais(ligne: dict[str, Any]) -> str:
    """Phrase française lue par la voix : produit, marché, ville, prix et unité."""
    prix = prix_entier(ligne["prix_reference"])
    return f"{ligne['produit']} au {_lieu(ligne)} : {prix} {_unite_parlee(ligne['unite'])}."


def phrase_francais_marches(lignes: list[dict[str, Any]]) -> str:
    """Phrase française lue quand la réponse donne le prix sur plusieurs marchés."""
    morceaux = [
        f"{prix_entier(l['prix_reference'])} {_unite_parlee(l['unite'])} à "
        f"{(l['ville'] or marche_court(l['marche'])).title()}"
        for l in lignes
    ]
    return f"{lignes[0]['produit']} : {', '.join(morceaux)}."


def _verifier_yoruba(
    phrase: str, donnees: dict[str, Any], ligne: dict[str, Any], prix: int
) -> None:
    """Refuse toute phrase qui ne nomme pas le marché et le produit, ou qui contient un chiffre."""
    if not phrase or len(phrase) > TAILLE_MAX_TEXTE:
        raise ErreurMoteur("phrase yoruba vide ou trop longue")
    if any(c.isdigit() for c in phrase):
        raise ErreurMoteur("phrase yoruba : chiffres interdits")
    if donnees.get("prix") != prix:
        raise ErreurMoteur("phrase yoruba : prix différent de la base")
    lue = normaliser(phrase)
    if normaliser(marche_court(ligne["marche"])) not in lue:
        raise ErreurMoteur("phrase yoruba : marché absent")
    nom_produit = NOMS_PRODUITS_YORUBA.get(ligne["produit"])
    if nom_produit and not contient_nom(
        phrase, nom_produit, NOMS_PRODUITS_YORUBA.values()
    ):
        raise ErreurMoteur("phrase yoruba : produit absent")


def phrase_yoruba(ligne: dict[str, Any]) -> str:
    """Phrase yoruba rédigée par le modèle, avec le prix en toutes lettres, puis vérifiée."""
    prix = prix_entier(ligne["prix_reference"])
    faits: dict[str, Any] = {
        "produit": ligne["produit"],
        "marche": ligne["marche"],
        "ville": (ligne["ville"] or "").title(),
        "prix": prix,
        "unite": _unite_parlee(ligne["unite"]),
    }
    if ligne["produit"] in NOMS_PRODUITS_YORUBA:
        faits["nom_yoruba_produit"] = NOMS_PRODUITS_YORUBA[ligne["produit"]]
    donnees = llm.interroger_json(
        [
            {"role": "system", "content": prompts.redaction_yoruba()},
            {"role": "user", "content": json.dumps(faits, ensure_ascii=False)},
        ]
    )
    phrase = str(donnees.get("phrase", "")).strip()
    _verifier_yoruba(phrase, donnees, ligne, prix)
    return phrase

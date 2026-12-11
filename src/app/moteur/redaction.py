"""Phrase parlée de la réponse (étape 6) : le prix vient toujours de la base."""

import json
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.moteur import llm, prompts
from app.moteur.modeles import ErreurMoteur
from app.moteur.nlu import contient_nom, marche_court, normaliser
from app.moteur.referentiel import NOMS_PRODUITS_YORUBA
from app.moteur.serveur_gpu import TAILLE_MAX_TEXTE
from app.revenu_net import ORIGINE, Net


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


_MARCHES_LUS = 3  # à l'oral, on s'arrête aux trois meilleurs marchés


def _kilos(quantite: int) -> str:
    return "1 kilo" if quantite == 1 else f"{quantite} kilos"


def _gain_parle(net: int) -> str:
    """« vous gagneriez environ 8575 francs CFA », ou « vous perdriez » si le net est négatif."""
    verbe = "gagneriez" if net >= 0 else "perdriez"
    return f"vous {verbe} environ {abs(net)} francs CFA net"


def _lieu_parle(n: Net) -> str:
    return (
        n.ligne["ville"].title()
        if n.ligne["ville"]
        else marche_court(n.ligne["marche"])
    )


def phrase_francais_net(resultats: list[Net], direct: bool) -> str:
    """Phrase française lue par la voix pour un revenu net : montants calculés par le code.

    ``direct`` : un seul marché, celui qui était demandé ; sinon les meilleurs marchés sont lus.
    """
    premier = resultats[0]
    base = (
        f"Pour {_kilos(premier.quantite_kg)} de {premier.ligne['produit']} "
        f"vendus depuis {ORIGINE}"
    )
    if direct or len(resultats) == 1:
        return (
            f"{base} au {_lieu(premier.ligne)}, {_gain_parle(premier.net)}, "
            "après les frais. C'est une estimation."
        )
    suite = [
        f"{_lieu_parle(n)} avec {n.net} francs CFA" for n in resultats[1:_MARCHES_LUS]
    ]
    texte = (
        f"{base}, le meilleur marché est le {_lieu(premier.ligne)}, "
        f"avec environ {premier.net} francs CFA net."
    )
    if suite:
        texte += f" Ensuite : {', puis '.join(suite)}."
    return f"{texte} Ce sont des estimations."


def _verifier_forme(phrase: str) -> None:
    """Refuse une phrase vide, trop longue pour la synthèse, ou qui contient un chiffre."""
    if not phrase or len(phrase) > TAILLE_MAX_TEXTE:
        raise ErreurMoteur("phrase yoruba vide ou trop longue")
    if any(c.isdigit() for c in phrase):
        raise ErreurMoteur("phrase yoruba : chiffres interdits")


def _verifier_marche(phrase: str, ligne: dict[str, Any]) -> None:
    """Refuse une phrase qui ne nomme pas le marché."""
    if normaliser(marche_court(ligne["marche"])) not in normaliser(phrase):
        raise ErreurMoteur("phrase yoruba : marché absent")


def _verifier_produit(phrase: str, produit: str) -> None:
    """Refuse une phrase sans le mot yoruba validé du produit (quand il est connu)."""
    nom = NOMS_PRODUITS_YORUBA.get(produit)
    if nom and not contient_nom(phrase, nom, NOMS_PRODUITS_YORUBA.values()):
        raise ErreurMoteur("phrase yoruba : produit absent")


def _verifier_yoruba(
    phrase: str, donnees: dict[str, Any], ligne: dict[str, Any], prix: int
) -> None:
    """Un marché : la phrase nomme le marché et le produit, sans chiffre, avec le prix de la base."""
    _verifier_forme(phrase)
    if donnees.get("prix") != prix:
        raise ErreurMoteur("phrase yoruba : prix différent de la base")
    _verifier_marche(phrase, ligne)
    _verifier_produit(phrase, ligne["produit"])


def _faits_produit(ligne: dict[str, Any]) -> dict[str, Any]:
    """Faits communs donnés au modèle : produit, unité et, s'il est validé, son nom yoruba."""
    faits: dict[str, Any] = {
        "produit": ligne["produit"],
        "unite": _unite_parlee(ligne["unite"]),
    }
    if ligne["produit"] in NOMS_PRODUITS_YORUBA:
        faits["nom_yoruba_produit"] = NOMS_PRODUITS_YORUBA[ligne["produit"]]
    return faits


def phrase_yoruba(ligne: dict[str, Any]) -> str:
    """Phrase yoruba rédigée par le modèle, avec le prix en toutes lettres, puis vérifiée."""
    prix = prix_entier(ligne["prix_reference"])
    faits = {
        **_faits_produit(ligne),
        "marche": ligne["marche"],
        "ville": (ligne["ville"] or "").title(),
        "prix": prix,
    }
    donnees = llm.interroger_json(
        [
            {"role": "system", "content": prompts.redaction_yoruba()},
            {"role": "user", "content": json.dumps(faits, ensure_ascii=False)},
        ]
    )
    phrase = str(donnees.get("phrase", "")).strip()
    _verifier_yoruba(phrase, donnees, ligne, prix)
    return phrase


def phrase_yoruba_marches(lignes: list[dict[str, Any]]) -> str:
    """Phrase yoruba qui donne le prix sur plusieurs marchés, puis vérifiée.

    Le modèle répète les prix qu'il a écrits ; la liste doit être celle de la base, dans
    le même ordre, et chaque marché doit être nommé.
    """
    prix = [prix_entier(ligne["prix_reference"]) for ligne in lignes]
    faits = {
        **_faits_produit(lignes[0]),
        "marches": [
            {
                "marche": ligne["marche"],
                "ville": (ligne["ville"] or "").title(),
                "prix": p,
            }
            for ligne, p in zip(lignes, prix, strict=True)
        ],
    }
    donnees = llm.interroger_json(
        [
            {"role": "system", "content": prompts.redaction_yoruba_marches()},
            {"role": "user", "content": json.dumps(faits, ensure_ascii=False)},
        ]
    )
    phrase = str(donnees.get("phrase", "")).strip()
    _verifier_forme(phrase)
    if donnees.get("prix") != prix:
        raise ErreurMoteur("phrase yoruba : prix différents de la base")
    for ligne in lignes:
        _verifier_marche(phrase, ligne)
    _verifier_produit(phrase, lignes[0]["produit"])
    return phrase

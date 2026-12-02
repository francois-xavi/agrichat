# Les chiffres viennent uniquement de la base, jamais d'un LLM. Yoruba à ajouter après validation.

from datetime import date
from decimal import Decimal

from app.config import JOURS_AVANT_ALERTE

ACCUEIL = "Bonjour ! Choisissez un produit pour voir son prix sur les marchés."
CHOIX_MARCHE = "{produit} : choisissez une ville."
AUCUN_MARCHE = "Pas de prix récent pour {produit} dans nos villes de référence."
AUCUN_PRODUIT = (
    "Désolé, aucun prix n'est disponible pour le moment. Réessayez plus tard."
)
AUCUN_PRIX = "Pas de prix fiable disponible pour {produit} au {marche}."
AUCUN_PRIX_VILLE = "Pas de prix récent à {ville}."
NOUVELLE_RECHERCHE = "Envoyez un message pour faire une nouvelle recherche."
REPONDRE_NUMERO = "Répondez avec le numéro de votre choix."


def menu_numerote(texte: str, lignes: list[dict]) -> str:
    """Menu en texte simple : « 1. Cotonou (Marché de Dantokpa) », puis la consigne."""
    options = [
        f"{i}. {l['titre']}"
        + (f" ({l['description']})" if l.get("description") else "")
        for i, l in enumerate(lignes, start=1)
    ]
    return "\n".join([texte, "", *options, "", REPONDRE_NUMERO])


def montant(valeur: Decimal) -> str:
    return f"{valeur:,.2f}".replace(",", " ").replace(".", ",")


def reponse_prix(p: dict, aujourd_hui: date) -> str:
    lieu = p["marche"] + (f" ({p['ville'].title()})" if p["ville"] else "")
    lignes = [
        f"{p['produit']} au {lieu} : {montant(p['prix_reference'])} {p['unite']}."
    ]
    if p["nb_observations"] > 1 and p["prix_min"] != p["prix_max"]:
        lignes.append(
            f"Les relevés du SIM vont de {montant(p['prix_min'])} à {montant(p['prix_max'])} {p['unite']}."
        )
    if p["source"] == "FACTICE":
        lignes.append("Attention : donnée de démonstration, pas un vrai relevé.")
        lignes.append(f"Date : {p['collecte_le']:%d/%m/%Y}.")
    else:
        lignes.append(
            f"Source : SIM Agricole, collecté le {p['collecte_le']:%d/%m/%Y}."
        )
    age = (aujourd_hui - p["collecte_le"]).days
    if age > JOURS_AVANT_ALERTE:
        lignes.append(f"Attention : ce prix date de {age} jours.")
    return "\n".join(lignes)


def _ligne_marche(p: dict, plus_recent: date, aujourd_hui: date) -> str:
    lieu = p["marche"] + (f" ({p['ville'].title()})" if p["ville"] else "")
    ligne = f"• {lieu} : {montant(p['prix_reference'])} {p['unite']}"
    if p["collecte_le"] != plus_recent:
        ligne += f", relevé du {p['collecte_le']:%d/%m/%Y}"
    age = (aujourd_hui - p["collecte_le"]).days
    if age > JOURS_AVANT_ALERTE:
        ligne += f" (attention : ce prix date de {age} jours)"
    return ligne


def reponse_prix_marches(
    lignes: list[dict], aujourd_hui: date, ville_absente: str | None = None
) -> str:
    """Prix d'un produit sur plusieurs marchés, quand la personne n'a pas dit lequel."""
    plus_recent = max(p["collecte_le"] for p in lignes)
    texte = []
    if ville_absente:
        texte.append(AUCUN_PRIX_VILLE.format(ville=ville_absente))
    texte.append(f"{lignes[0]['produit']} : prix sur nos marchés de référence.")
    texte += [_ligne_marche(p, plus_recent, aujourd_hui) for p in lignes]
    if any(p["source"] == "FACTICE" for p in lignes):
        texte.append("Attention : données de démonstration, pas de vrais relevés.")
    else:
        texte.append(
            f"Source : SIM Agricole, relevé le plus récent du {plus_recent:%d/%m/%Y}."
        )
    return "\n".join(texte)

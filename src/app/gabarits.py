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

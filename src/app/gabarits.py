# Les chiffres viennent uniquement de la base, jamais d'un LLM. Yoruba à ajouter après validation.

from datetime import date
from decimal import Decimal

from app.config import JOURS_AVANT_ALERTE
from app.revenu_net import ORIGINE, QUANTITE_DEFAUT_KG, Net

ACCUEIL = "Bonjour ! Que souhaitez-vous faire ?"
ACCUEIL_SUITE = "Que souhaitez-vous faire maintenant ?"
OPTION_PRIX = "Voir un prix"
OPTION_NET = "Calculer mon revenu net"
CHOIX_PRODUIT_PRIX = "Choisissez un produit pour voir son prix sur les marchés."
CHOIX_PRODUIT_NET = "Choisissez le produit que vous voulez vendre."
CHOIX_MARCHE = "{produit} : choisissez une ville."
CHOIX_MARCHE_NET = (
    "{produit} : où voulez-vous vendre ? Choisissez une ville, "
    "ou « Tous les marchés » pour comparer."
)
OPTION_TOUS_MARCHES = "Tous les marchés"
DESCRIPTION_TOUS_MARCHES = "Comparer le revenu net"
AUCUN_NET = "Impossible de calculer le revenu net pour {produit} : pas de prix récent."
AUCUN_MARCHE = "Pas de prix récent pour {produit} dans nos villes de référence."
AUCUN_PRODUIT = (
    "Désolé, aucun prix n'est disponible pour le moment. Réessayez plus tard."
)
AUCUN_PRIX = "Pas de prix fiable disponible pour {produit} au {marche}."
AUCUN_PRIX_VILLE = "Pas de prix récent à {ville}."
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


# --- Revenu net : estimation, jamais une certitude ---
AVERTISSEMENT_NET = (
    "Estimation fondée sur des frais supposés (transport, droit de place, sacs, pertes), "
    "pas sur des coûts vérifiés."
)
CONSEIL_QUANTITE = "Pour une autre quantité, écrivez par exemple « 300 kg de maïs »."


def fcfa(valeur: int) -> str:
    """Montant entier en francs CFA, avec un espace entre les milliers (« 11 250 FCFA »)."""
    signe = "- " if valeur < 0 else ""
    return f"{signe}{abs(valeur):,}".replace(",", " ") + " FCFA"


def _lieu_net(ligne: dict) -> str:
    return ligne["marche"] + (f" ({ligne['ville'].title()})" if ligne["ville"] else "")


def _pied_net(
    resultats: list[Net], aujourd_hui: date, quantite_choisie: bool
) -> list[str]:
    """Source, alerte de prix ancien, avertissement sur les hypothèses et conseil de quantité."""
    lignes = [r.ligne for r in resultats]
    plus_recent = max(l["collecte_le"] for l in lignes)
    pied = []
    if any(l["source"] == "FACTICE" for l in lignes):
        pied.append("Attention : prix de démonstration, pas de vrais relevés.")
    else:
        pied.append(
            f"Prix : SIM Agricole, relevé le plus récent du {plus_recent:%d/%m/%Y}."
        )
    ages = [(aujourd_hui - l["collecte_le"]).days for l in lignes]
    if max(ages) > JOURS_AVANT_ALERTE:
        pied.append(
            f"Attention : certains prix datent de plus de {JOURS_AVANT_ALERTE} jours."
        )
    pied.append(AVERTISSEMENT_NET)
    if not quantite_choisie:
        pied.append(CONSEIL_QUANTITE)
    return pied


def reponse_net_marche(n: Net, aujourd_hui: date, quantite_choisie: bool) -> str:
    """Détail du revenu net pour un seul marché."""
    p = n.ligne
    return "\n".join(
        [
            f"Revenu net estimé : {n.quantite_kg} kg de {p['produit']} vendus au "
            f"{_lieu_net(p)}, depuis {ORIGINE}.",
            f"• Vente : {n.quantite_kg} kg × {montant(p['prix_reference'])} {p['unite']} "
            f"= {fcfa(n.brut)}",
            f"• Négociation : - {fcfa(n.decote)}",
            f"• Transport ({n.distance_km} km) : - {fcfa(n.transport)}",
            f"• Droit de place : - {fcfa(n.droit_de_place)}",
            f"• Sacs : - {fcfa(n.sacs)}",
            f"• Pertes : - {fcfa(n.pertes)}",
            f"Net estimé : {fcfa(n.net)}, soit {fcfa(n.net_par_kg)} par kg.",
            *_pied_net([n], aujourd_hui, quantite_choisie),
        ]
    )


def reponse_net_marches(
    resultats: list[Net],
    aujourd_hui: date,
    quantite_choisie: bool,
    ville_absente: str | None = None,
) -> str:
    """Revenu net sur plusieurs marchés, du meilleur au moins bon."""
    quantite = resultats[0].quantite_kg
    produit = resultats[0].ligne["produit"]
    texte = []
    if ville_absente:
        texte.append(AUCUN_PRIX_VILLE.format(ville=ville_absente))
    texte.append(
        f"Revenu net estimé : {quantite} kg de {produit} vendus depuis {ORIGINE}, "
        "du meilleur au moins bon marché."
    )
    for rang, r in enumerate(resultats, start=1):
        texte.append(
            f"{rang}. {_lieu_net(r.ligne)}, {r.distance_km} km : "
            f"prix {montant(r.ligne['prix_reference'])} {r.ligne['unite']}, "
            f"net {fcfa(r.net)}"
        )
    meilleur = resultats[0]
    texte.append(
        f"Meilleur choix : {_lieu_net(meilleur.ligne)}, avec {fcfa(meilleur.net)} "
        "de net estimé."
    )
    texte += _pied_net(resultats, aujourd_hui, quantite_choisie)
    return "\n".join(texte)

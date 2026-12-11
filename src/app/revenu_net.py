"""Revenu net estimé d'un agriculteur de Kétou qui apporte lui-même sa récolte sur un marché.

Cas retenu : il vend au détail, sans intermédiaire (donc pas de coefficient producteur) et
paie lui-même ses frais :

    net = quantité × prix × (1 − décote) − transport − droit de place − sacs − pertes

Tous les montants sont en francs CFA entiers. Les prix viennent de la base ; les valeurs
ci-dessous sont des HYPOTHÈSES plausibles de démonstration, à remplacer par des valeurs
vérifiées (un seul endroit à modifier). Aucun chiffre ne vient d'un modèle de langage.
"""

import logging
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.texte import normaliser

log = logging.getLogger(__name__)

ORIGINE = "Kétou"

QUANTITE_DEFAUT_KG = 100
QUANTITE_MIN_KG = 1
QUANTITE_MAX_KG = 100_000
KG_PAR_SAC = 100

# --- Hypothèses de frais (à valider avec SLAC) ---
# Distance routière approximative depuis Kétou, par marché (noms comme dans MARCHES_RETENUS).
DISTANCES_KM: dict[str, int] = {
    "MARCHE DE DANTOKPA": 130,  # Cotonou
    "MARCHE DE AVRANKOU": 90,
    "MARCHE DE BOHICON": 110,
    "MARCHE DE GLAZOUE": 170,
    "MARCHE DE ARZEKE": 400,  # Parakou
    "MARCHE DE N'DALI": 330,
}
# Baisse prudente du prix affiché : négociation, vente en gros.
DECOTE_NEGOCIATION = Decimal("0.10")
# Part de la récolte abîmée ou invendue, retirée de la vente.
PERTES = Decimal("0.02")
TRANSPORT_FORFAIT = Decimal(1000)  # par trajet
TRANSPORT_PAR_KG_KM = Decimal("0.05")  # FCFA par kilo et par kilomètre
DROIT_DE_PLACE = Decimal(500)  # par vente
PRIX_SAC = Decimal(300)  # un sac de 100 kg

_DISTANCES = {normaliser(nom): km for nom, km in DISTANCES_KM.items()}


class DistanceInconnue(ValueError):
    """Le marché n'a pas de distance connue depuis Kétou : le calcul est impossible."""


@dataclass(frozen=True)
class Net:
    """Calcul détaillé pour un marché ; ``ligne`` est la ligne de prix de la base."""

    ligne: dict[str, Any]
    quantite_kg: int
    distance_km: int
    brut: int
    decote: int
    transport: int
    droit_de_place: int
    sacs: int
    pertes: int

    @property
    def frais(self) -> int:
        """Total des frais de l'agriculteur."""
        return self.transport + self.droit_de_place + self.sacs + self.pertes

    @property
    def net(self) -> int:
        """Revenu net estimé (négatif si la vente fait perdre de l'argent)."""
        return self.brut - self.decote - self.frais

    @property
    def net_par_kg(self) -> int:
        """Revenu net estimé par kilo."""
        return arrondir(Decimal(self.net) / self.quantite_kg)


def arrondir(valeur: Decimal) -> int:
    """Arrondi au franc, la demi-unité vers le haut."""
    return int(valeur.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def distance_km(ligne: dict[str, Any]) -> int:
    """Distance depuis Kétou jusqu'au marché de la ligne ; lève DistanceInconnue sinon."""
    try:
        return _DISTANCES[normaliser(str(ligne["marche"]))]
    except KeyError as e:
        raise DistanceInconnue(str(ligne["marche"])) from e


def quantite_valide(quantite_kg: int) -> bool:
    """Quantité raisonnable pour une vente (1 kg à 100 tonnes)."""
    return QUANTITE_MIN_KG <= quantite_kg <= QUANTITE_MAX_KG


def calculer(ligne: dict[str, Any], quantite_kg: int = QUANTITE_DEFAUT_KG) -> Net:
    """Revenu net de la vente de ``quantite_kg`` au marché de ``ligne``."""
    if not quantite_valide(quantite_kg):
        raise ValueError("quantité hors limites")
    km = distance_km(ligne)
    brut = arrondir(Decimal(quantite_kg) * ligne["prix_reference"])
    decote = arrondir(brut * DECOTE_NEGOCIATION)
    return Net(
        ligne=ligne,
        quantite_kg=quantite_kg,
        distance_km=km,
        brut=brut,
        decote=decote,
        transport=arrondir(TRANSPORT_FORFAIT + TRANSPORT_PAR_KG_KM * km * quantite_kg),
        droit_de_place=arrondir(DROIT_DE_PLACE),
        sacs=arrondir(PRIX_SAC * (-(-quantite_kg // KG_PAR_SAC))),
        pertes=arrondir((brut - decote) * PERTES),
    )


def classer(
    lignes: list[dict[str, Any]], quantite_kg: int = QUANTITE_DEFAUT_KG
) -> list[Net]:
    """Calcul pour chaque marché, du plus au moins intéressant. Écarte ceux sans distance."""
    resultats = []
    for ligne in lignes:
        try:
            resultats.append(calculer(ligne, quantite_kg))
        except DistanceInconnue:
            log.warning("revenu net : pas de distance pour %s", ligne["marche"])
    return sorted(resultats, key=lambda r: (-r.net, r.distance_km))

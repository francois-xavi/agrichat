from datetime import date
from decimal import Decimal

from app import gabarits


def ligne_prix(**autres):
    p = {
        "produit": "Maïs Grain Sec",
        "marche": "Marché de DANTOKPA",
        "ville": "COTONOU",
        "prix_reference": Decimal("461.98"),
        "prix_min": Decimal("248.20"),
        "prix_max": Decimal("461.98"),
        "nb_observations": 2,
        "unite": "FCFA/kg",
        "source": "SIM",
        "collecte_le": date(2026, 11, 25),
    }
    return {**p, **autres}


def test_montant_au_format_francais():
    assert gabarits.montant(Decimal("1234.5")) == "1 234,50"


def test_reponse_avec_fourchette_et_source():
    texte = gabarits.reponse_prix(ligne_prix(), date(2026, 11, 25))
    assert "Maïs Grain Sec au Marché de DANTOKPA (Cotonou) : 461,98 FCFA/kg." in texte
    assert "de 248,20 à 461,98" in texte
    assert "collecté le 25/11/2026" in texte
    assert "Attention" not in texte


def test_pas_de_fourchette_si_un_seul_prix():
    p = ligne_prix(nb_observations=1, prix_min=Decimal("461.98"))
    assert "relevés" not in gabarits.reponse_prix(p, date(2026, 11, 25))


def test_donnee_factice_signalee():
    texte = gabarits.reponse_prix(ligne_prix(source="FACTICE"), date(2026, 11, 25))
    assert "donnée de démonstration" in texte
    assert "SIM Agricole" not in texte


def test_prix_ancien_signale():
    texte = gabarits.reponse_prix(ligne_prix(), date(2026, 12, 10))
    assert "ce prix date de 15 jours" in texte

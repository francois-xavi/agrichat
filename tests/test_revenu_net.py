from datetime import date
from decimal import Decimal

import pytest

from app import revenu_net
from app.config import MARCHES_RETENUS
from app.revenu_net import DistanceInconnue, calculer, classer, distance_km


def ligne(marche="Marché de Dantokpa", ville="COTONOU", prix="125.00"):
    return {
        "produit": "Maïs Grain Sec",
        "marche": marche,
        "ville": ville,
        "prix_reference": Decimal(prix),
        "unite": "FCFA/kg",
        "collecte_le": date(2026, 12, 8),
        "source": "SIM",
    }


def test_tous_les_marches_du_menu_ont_une_distance():
    # Sinon un marché proposé à l'utilisateur serait silencieusement absent du classement.
    manquants = [
        m
        for m in MARCHES_RETENUS
        if revenu_net.normaliser(m)
        not in {revenu_net.normaliser(k) for k in revenu_net.DISTANCES_KM}
    ]
    assert manquants == []


def test_exemple_complet_maïs_a_dantokpa_pour_100_kg():
    n = calculer(ligne())
    assert n.quantite_kg == 100 and n.distance_km == 130
    assert n.brut == 12_500  # 100 kg × 125 FCFA/kg
    assert n.decote == 1_250  # 10 % de négociation
    assert n.transport == 1_650  # 1 000 + 0,05 × 130 km × 100 kg
    assert n.droit_de_place == 500
    assert n.sacs == 300  # un sac de 100 kg
    assert n.pertes == 225  # 2 % de 11 250
    assert n.frais == 2_675
    assert n.net == 8_575
    assert n.net_par_kg == 86


def test_le_net_est_toujours_la_somme_des_lignes_affichees():
    for quantite in (1, 7, 99, 100, 101, 250, 1_000):
        n = calculer(ligne(prix="137.40"), quantite)
        assert (
            n.net
            == n.brut - n.decote - n.transport - n.droit_de_place - n.sacs - n.pertes
        )


def test_les_sacs_sont_comptes_par_tranche_de_100_kg():
    assert calculer(ligne(), 1).sacs == 300
    assert calculer(ligne(), 100).sacs == 300
    assert calculer(ligne(), 101).sacs == 600


def test_un_petit_lot_peut_donner_un_net_negatif():
    n = calculer(ligne("Marché de Arzeke", "PARAKOU", "20.00"), 10)
    assert n.net < 0


def test_la_quantite_choisie_change_le_calcul():
    assert calculer(ligne(), 300).brut == 37_500


@pytest.mark.parametrize("quantite", [0, -5, revenu_net.QUANTITE_MAX_KG + 1])
def test_quantite_hors_limites_refusee(quantite):
    with pytest.raises(ValueError):
        calculer(ligne(), quantite)


def test_marche_sans_distance_connue():
    with pytest.raises(DistanceInconnue):
        distance_km(ligne("Marché de Inconnu", "NULLE PART"))


def test_la_distance_ne_depend_ni_des_accents_ni_de_la_casse():
    assert distance_km(ligne("MARCHE DE GLAZOUE", None)) == 170
    assert distance_km(ligne("Marché de N'Dali", "N'DALI")) == 330


def test_classement_du_meilleur_au_moins_bon_net():
    proche = ligne("Marché de Avrankou", "AVRANKOU", "118.00")
    cher_et_loin = ligne("Marché de Arzeke", "PARAKOU", "160.00")
    moyen = ligne()
    ordre = classer([proche, cher_et_loin, moyen])
    assert [r.ligne["ville"] for r in ordre] == ["PARAKOU", "COTONOU", "AVRANKOU"]
    assert [r.net for r in ordre] == sorted((r.net for r in ordre), reverse=True)


def test_un_marche_proche_peut_battre_un_marche_un_peu_plus_cher_mais_loin():
    proche = ligne("Marché de Avrankou", "AVRANKOU", "125.00")
    loin = ligne("Marché de Arzeke", "PARAKOU", "128.00")
    assert classer([loin, proche])[0].ligne["ville"] == "AVRANKOU"


def test_classement_ecarte_les_marches_sans_distance():
    inconnu = ligne("Marché de Inconnu", "NULLE PART")
    assert [r.ligne["ville"] for r in classer([inconnu, ligne()])] == ["COTONOU"]
    assert classer([inconnu]) == []


def test_arrondi_au_franc_demi_vers_le_haut():
    assert revenu_net.arrondir(Decimal("2.5")) == 3
    assert revenu_net.arrondir(Decimal("2.4")) == 2

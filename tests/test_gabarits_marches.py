from datetime import date
from decimal import Decimal

from app import gabarits

AUJOURD_HUI = date(2026, 11, 27)


def ligne(marche, ville, prix, jour, source="SIM"):
    return {
        "produit": "Niébé Grain Sec",
        "marche": marche,
        "ville": ville,
        "prix_reference": Decimal(prix),
        "unite": "FCFA/kg",
        "collecte_le": date(2026, 11, jour),
        "source": source,
    }


GLAZOUE = ligne("Marché de GLAZOUE", "GLAZOUE", "950", 27)
NDALI = ligne("Marché de N'DALI", "N'DALI", "1000", 27)


def test_liste_des_marches_avec_produit_prix_et_source():
    texte = gabarits.reponse_prix_marches([GLAZOUE, NDALI], AUJOURD_HUI)
    assert texte.splitlines() == [
        "Niébé Grain Sec : prix sur nos marchés de référence.",
        "• Marché de GLAZOUE (Glazoue) : 950,00 FCFA/kg",
        "• Marché de N'DALI (N'Dali) : 1 000,00 FCFA/kg",
        "Source : SIM Agricole, relevé le plus récent du 27/11/2026.",
    ]


def test_ville_citee_sans_prix_est_annoncee_en_premier():
    texte = gabarits.reponse_prix_marches([NDALI], AUJOURD_HUI, "Lagos")
    assert texte.splitlines()[0] == "Pas de prix récent à Lagos."
    assert "N'Dali" in texte


def test_date_indiquee_seulement_pour_les_releves_plus_anciens():
    ancien = ligne("Marché de GLAZOUE", "GLAZOUE", "950", 25)
    lignes = gabarits.reponse_prix_marches([ancien, NDALI], AUJOURD_HUI).splitlines()
    assert lignes[1].endswith("950,00 FCFA/kg, relevé du 25/11/2026")
    assert lignes[2].endswith("1 000,00 FCFA/kg")


def test_alerte_sur_un_prix_trop_ancien():
    vieux = ligne("Marché de GLAZOUE", "GLAZOUE", "950", 10)
    texte = gabarits.reponse_prix_marches([vieux, NDALI], AUJOURD_HUI)
    assert "relevé du 10/11/2026 (attention : ce prix date de 17 jours)" in texte
    assert "date de" not in texte.splitlines()[2]


def test_marche_sans_ville():
    sans_ville = ligne("Marché de X", None, "500", 27)
    assert "• Marché de X : 500,00 FCFA/kg" in gabarits.reponse_prix_marches(
        [sans_ville], AUJOURD_HUI
    )


def test_donnees_de_demonstration_signalees():
    factice = ligne("Marché de GLAZOUE", "GLAZOUE", "950", 27, source="FACTICE")
    texte = gabarits.reponse_prix_marches([factice, NDALI], AUJOURD_HUI)
    assert "Attention : données de démonstration, pas de vrais relevés." in texte
    assert "Source : SIM Agricole" not in texte

from datetime import date
from decimal import Decimal

from app import gabarits, revenu_net

AUJOURD_HUI = date(2026, 12, 11)


def ligne(marche, ville, prix, source="SIM", collecte=date(2026, 12, 8)):
    return {
        "produit": "Maïs Grain Sec",
        "marche": marche,
        "ville": ville,
        "prix_reference": Decimal(prix),
        "unite": "FCFA/kg",
        "collecte_le": collecte,
        "source": source,
    }


def test_fcfa_espace_les_milliers_et_signale_le_negatif():
    assert gabarits.fcfa(8575) == "8 575 FCFA"
    assert gabarits.fcfa(1_250_000) == "1 250 000 FCFA"
    assert gabarits.fcfa(0) == "0 FCFA"
    assert gabarits.fcfa(-1824) == "- 1 824 FCFA"


def test_detail_d_un_marche_donne_chaque_ligne_du_calcul():
    n = revenu_net.calculer(ligne("Marché de Dantokpa", "COTONOU", "125"))
    texte = gabarits.reponse_net_marche(n, AUJOURD_HUI, quantite_choisie=False)
    assert texte.splitlines() == [
        "Revenu net estimé : 100 kg de Maïs Grain Sec vendus au Marché de Dantokpa "
        "(Cotonou), depuis Kétou.",
        "• Vente : 100 kg × 125,00 FCFA/kg = 12 500 FCFA",
        "• Négociation : - 1 250 FCFA",
        "• Transport (130 km) : - 1 650 FCFA",
        "• Droit de place : - 500 FCFA",
        "• Sacs : - 300 FCFA",
        "• Pertes : - 225 FCFA",
        "Net estimé : 8 575 FCFA, soit 86 FCFA par kg.",
        "Prix : SIM Agricole, relevé le plus récent du 08/12/2026.",
        gabarits.AVERTISSEMENT_NET,
        gabarits.CONSEIL_QUANTITE,
    ]


def test_le_conseil_de_quantite_disparait_quand_la_quantite_est_choisie():
    n = revenu_net.calculer(ligne("Marché de Dantokpa", "COTONOU", "125"), 300)
    texte = gabarits.reponse_net_marche(n, AUJOURD_HUI, quantite_choisie=True)
    assert "300 kg" in texte and gabarits.CONSEIL_QUANTITE not in texte


def test_classement_numerote_du_meilleur_au_moins_bon_avec_le_meilleur_choix():
    resultats = revenu_net.classer(
        [
            ligne("Marché de Dantokpa", "COTONOU", "125"),
            ligne("Marché de Arzeke", "PARAKOU", "160"),
        ]
    )
    lignes = gabarits.reponse_net_marches(resultats, AUJOURD_HUI, False).splitlines()
    assert lignes[1] == (
        "1. Marché de Arzeke (Parakou), 400 km : prix 160,00 FCFA/kg, net 10 312 FCFA"
    )
    assert lignes[2].startswith("2. Marché de Dantokpa (Cotonou), 130 km")
    assert lignes[3] == (
        "Meilleur choix : Marché de Arzeke (Parakou), avec 10 312 FCFA de net estimé."
    )


def test_classement_signale_la_ville_citee_sans_prix():
    resultats = revenu_net.classer([ligne("Marché de Dantokpa", "COTONOU", "125")])
    texte = gabarits.reponse_net_marches(resultats, AUJOURD_HUI, True, "Savalou")
    assert texte.startswith(gabarits.AUCUN_PRIX_VILLE.format(ville="Savalou"))


def test_prix_ancien_donne_une_alerte():
    ancien = ligne("Marché de Dantokpa", "COTONOU", "125", collecte=date(2026, 11, 1))
    n = revenu_net.calculer(ancien)
    texte = gabarits.reponse_net_marche(n, AUJOURD_HUI, True)
    assert "plus de 7 jours" in texte


def test_prix_de_demonstration_est_annonce_comme_tel():
    n = revenu_net.calculer(ligne("Marché de Dantokpa", "COTONOU", "125", "FACTICE"))
    texte = gabarits.reponse_net_marche(n, AUJOURD_HUI, True)
    assert "prix de démonstration" in texte and "SIM Agricole" not in texte

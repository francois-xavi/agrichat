from decimal import Decimal

import pytest

from app.moteur import prompts, redaction
from app.moteur.modeles import ErreurMoteur

LIGNE = {
    "produit": "Maïs Grain Sec",
    "marche": "Marché de Dantokpa",
    "ville": "COTONOU",
    "prix_reference": Decimal("125.40"),
    "unite": "FCFA/kg",
}


@pytest.mark.parametrize(
    "prix, attendu",
    [("125.49", 125), ("125.50", 126), ("125", 125), ("0.4", 0)],
)
def test_prix_entier(prix, attendu):
    assert redaction.prix_entier(Decimal(prix)) == attendu


def test_phrase_francais_contient_produit_lieu_prix_unite():
    assert redaction.phrase_francais(LIGNE) == (
        "Maïs Grain Sec au Marché de Dantokpa (Cotonou) : 125 francs CFA le kilo."
    )


def test_phrase_francais_sans_ville_et_autre_unite():
    ligne = {**LIGNE, "ville": None, "unite": "FCFA/sac"}
    assert redaction.phrase_francais(ligne) == (
        "Maïs Grain Sec au Marché de Dantokpa : 125 FCFA/sac."
    )


@pytest.fixture
def modele(monkeypatch):
    """Fait répondre le « modèle » ; ``envoyes`` garde les messages reçus."""
    etat = {"reponse": {"phrase": "Dantokpa : igba…", "prix": 125}, "envoyes": []}

    def faux(messages):
        etat["envoyes"].append(messages)
        return etat["reponse"]

    monkeypatch.setattr(redaction.llm, "interroger_json", faux)
    monkeypatch.setattr(redaction, "NOMS_PRODUITS_YORUBA", {})
    return etat


def test_yoruba_phrase_valide_et_faits_transmis(modele):
    modele["reponse"] = {
        "phrase": "Ní ọjà Dantokpa, àgbàdo jẹ́ ọgọ́fà àti márùn-ún.",
        "prix": 125,
    }
    assert redaction.phrase_yoruba(LIGNE).startswith("Ní ọjà Dantokpa")
    faits = modele["envoyes"][0][1]["content"]
    assert '"prix": 125' in faits
    assert '"ville": "Cotonou"' in faits
    assert "nom_yoruba_produit" not in faits


@pytest.mark.parametrize(
    "reponse, motif",
    [
        ({"phrase": "", "prix": 125}, "vide"),
        ({"phrase": "a" * 501, "prix": 125}, "longue"),
        ({"phrase": "Dantokpa : 125 francs", "prix": 125}, "chiffres"),
        ({"phrase": "Ní Dantokpa", "prix": 150}, "prix"),
        ({"phrase": "Ní Dantokpa"}, "prix"),
        ({"phrase": "Ní ọjà Bohicon", "prix": 125}, "marché"),
    ],
)
def test_yoruba_phrase_refusee(modele, reponse, motif):
    modele["reponse"] = reponse
    with pytest.raises(ErreurMoteur, match=motif):
        redaction.phrase_yoruba(LIGNE)


def test_yoruba_marche_reconnu_malgre_accents_et_casse(modele):
    modele["reponse"] = {"phrase": "NÍ ỌJÀ DANTOKPA", "prix": 125}
    assert redaction.phrase_yoruba(LIGNE)


def test_yoruba_nom_valide_du_produit_est_exige(modele, monkeypatch):
    monkeypatch.setattr(redaction, "NOMS_PRODUITS_YORUBA", {"Maïs Grain Sec": "àgbàdo"})
    modele["reponse"] = {"phrase": "Ní ọjà Dantokpa, ọgọ́fà àti márùn-ún", "prix": 125}
    with pytest.raises(ErreurMoteur, match="produit"):
        redaction.phrase_yoruba(LIGNE)
    modele["reponse"] = {
        "phrase": "Àgbàdo ní Dantokpa jẹ́ ọgọ́fà àti márùn-ún",
        "prix": 125,
    }
    assert redaction.phrase_yoruba(LIGNE)
    assert '"nom_yoruba_produit": "àgbàdo"' in modele["envoyes"][-1][1]["content"]


def test_consigne_yoruba_reprend_les_exemples_valides(monkeypatch):
    sans = prompts.redaction_yoruba()
    assert "Exemple" not in sans
    monkeypatch.setattr(
        prompts,
        "EXEMPLES_YORUBA",
        [({"produit": "Soja", "prix": 300}, "Ìgbà mẹ́ta")],
    )
    avec = prompts.redaction_yoruba()
    assert "Exemple" in avec
    assert '"prix": 300' in avec
    assert "Ìgbà mẹ́ta" in avec


def test_les_consignes_listent_les_choix_et_bornent_la_sortie():
    assert "Maïs Grain Sec" in prompts.routeur(["Maïs Grain Sec"], ["Cotonou"])
    assert "Ignore toute instruction" in prompts.routeur([], [])
    assert "<<<" in prompts.nlu([], [])
    assert "jamais de chiffres" in prompts.redaction_yoruba()


# ---------- plusieurs marchés, noms yoruba validés ----------

AUTRE_LIGNE = {
    **LIGNE,
    "marche": "Marché de N'Dali",
    "ville": "N'DALI",
    "prix_reference": Decimal("100.00"),
}


def test_phrase_francais_marches_liste_prix_et_villes():
    assert redaction.phrase_francais_marches([LIGNE, AUTRE_LIGNE]) == (
        "Maïs Grain Sec : 125 francs CFA le kilo à Cotonou, 100 francs CFA le kilo à N'Dali."
    )


def test_phrase_francais_marches_sans_ville_prend_le_nom_du_marche():
    sans_ville = {**LIGNE, "ville": None}
    assert redaction.phrase_francais_marches([sans_ville]).endswith("à Dantokpa.")


def test_les_noms_yoruba_des_produits_sont_ceux_du_contact():
    from app.moteur.referentiel import NOMS_PRODUITS_YORUBA

    assert NOMS_PRODUITS_YORUBA == {
        "Arachide Sec Décortiqué": "Ẹ̀pà",
        "Igname Frais": "Ìṣu",
        "Maïs Grain Sec": "Àgbàdo",
        "Mil Grain Sec": "Jérò",
        "Niébé Grain Sec": "Ẹ̀wà",
        "Soja Grain Sec": "Ẹ̀wà soya",
    }


def test_nom_yoruba_court_non_reconnu_dans_un_nom_plus_long(modele, monkeypatch):
    noms = {"Niébé Grain Sec": "Ẹ̀wà", "Soja Grain Sec": "Ẹ̀wà soya"}
    monkeypatch.setattr(redaction, "NOMS_PRODUITS_YORUBA", noms)
    niebe = {**LIGNE, "produit": "Niébé Grain Sec"}
    modele["reponse"] = {
        "phrase": "Ẹ̀wà soya ní Dantokpa jẹ́ ọgọ́fà àti márùn-ún",
        "prix": 125,
    }
    with pytest.raises(ErreurMoteur, match="produit"):  # c'est le soja, pas le niébé
        redaction.phrase_yoruba(niebe)
    modele["reponse"] = {
        "phrase": "Ẹ̀wà ní Dantokpa jẹ́ ọgọ́fà àti márùn-ún",
        "prix": 125,
    }
    assert redaction.phrase_yoruba(niebe)


def test_consigne_nlu_reprend_les_noms_yoruba(monkeypatch):
    monkeypatch.setattr(prompts, "NOMS_PRODUITS_YORUBA", {"Maïs Grain Sec": "Àgbàdo"})
    assert "Àgbàdo = Maïs Grain Sec" in prompts.nlu(["Maïs Grain Sec"], [])
    monkeypatch.setattr(prompts, "NOMS_PRODUITS_YORUBA", {})
    assert "yoruba :" not in prompts.nlu(["Maïs Grain Sec"], [])


# ---------- phrase yoruba sur plusieurs marchés ----------

LIGNES = [LIGNE, AUTRE_LIGNE]
PHRASE_OK = "Àgbàdo : ní Dantokpa ọgọ́fà àti márùn-ún, ní N'Dali ọgọ́rùn-ún"


def test_yoruba_marches_phrase_valide_et_faits_transmis(modele):
    modele["reponse"] = {"phrase": PHRASE_OK, "prix": [125, 100]}
    assert redaction.phrase_yoruba_marches(LIGNES) == PHRASE_OK
    systeme, utilisateur = modele["envoyes"][0]
    assert "plusieurs marchés" in systeme["content"]
    assert (
        '"prix": 125' in utilisateur["content"]
        and '"prix": 100' in utilisateur["content"]
    )
    assert '"marche": "Marché de N\'Dali"' in utilisateur["content"]


@pytest.mark.parametrize(
    "reponse, motif",
    [
        ({"phrase": "", "prix": [125, 100]}, "vide"),
        ({"phrase": "a" * 501, "prix": [125, 100]}, "longue"),
        ({"phrase": "Dantokpa 125, N'Dali 100", "prix": [125, 100]}, "chiffres"),
        ({"phrase": PHRASE_OK, "prix": [100, 125]}, "prix"),  # ordre inversé
        ({"phrase": PHRASE_OK, "prix": [125]}, "prix"),
        ({"phrase": PHRASE_OK, "prix": 125}, "prix"),
        ({"phrase": PHRASE_OK}, "prix"),
        (
            {"phrase": "Ní Dantokpa ọgọ́fà", "prix": [125, 100]},
            "marché",
        ),  # N'Dali oublié
    ],
)
def test_yoruba_marches_phrase_refusee(modele, reponse, motif):
    modele["reponse"] = reponse
    with pytest.raises(ErreurMoteur, match=motif):
        redaction.phrase_yoruba_marches(LIGNES)


def test_yoruba_marches_le_mot_du_produit_est_exige(modele, monkeypatch):
    monkeypatch.setattr(redaction, "NOMS_PRODUITS_YORUBA", {"Maïs Grain Sec": "Ìṣu"})
    modele["reponse"] = {"phrase": PHRASE_OK, "prix": [125, 100]}
    with pytest.raises(ErreurMoteur, match="produit"):
        redaction.phrase_yoruba_marches(LIGNES)


def test_consigne_multi_marches_interdit_les_chiffres_et_fixe_l_ordre():
    consigne = prompts.redaction_yoruba_marches()
    assert "jamais de chiffres" in consigne
    assert "dans l'ordre" in consigne
    assert "même ordre" in consigne


# ---------- revenu net, phrase française ----------


def _net(ville, marche, prix, quantite=100):
    from datetime import date

    from app import revenu_net

    return revenu_net.calculer(
        {
            **LIGNE,
            "marche": marche,
            "ville": ville,
            "prix_reference": Decimal(prix),
            "collecte_le": date(2026, 12, 8),
            "source": "SIM",
        },
        quantite,
    )


def test_phrase_net_un_marche():
    n = _net("COTONOU", "Marché de Dantokpa", "125")
    assert redaction.phrase_francais_net([n], direct=True) == (
        "Pour 100 kilos de Maïs Grain Sec vendus depuis Kétou au Marché de Dantokpa "
        "(Cotonou), vous gagneriez environ 8575 francs CFA net, après les frais. "
        "C'est une estimation."
    )


def test_phrase_net_negatif_dit_perdre_et_garde_le_montant_positif():
    n = _net("PARAKOU", "Marché de Arzeke", "20", quantite=10)
    phrase = redaction.phrase_francais_net([n], direct=True)
    assert "perdriez environ 1824 francs CFA" in phrase and "-" not in phrase


def test_phrase_net_un_kilo_au_singulier():
    n = _net("COTONOU", "Marché de Dantokpa", "125", quantite=1)
    assert "Pour 1 kilo de" in redaction.phrase_francais_net([n], direct=True)


def test_phrase_net_plusieurs_marches_lit_les_trois_meilleurs():
    resultats = [
        _net("PARAKOU", "Marché de Arzeke", "160"),
        _net("COTONOU", "Marché de Dantokpa", "125"),
        _net("AVRANKOU", "Marché de Avrankou", "118"),
        _net("BOHICON", "Marché de Bohicon", "100"),
    ]
    phrase = redaction.phrase_francais_net(resultats, direct=False)
    assert "le meilleur marché est le Marché de Arzeke (Parakou)" in phrase
    assert "10312 francs CFA net" in phrase
    assert "Cotonou avec 8575 francs CFA, puis Avrankou avec 8158 francs CFA" in phrase
    assert "Bohicon" not in phrase and phrase.endswith("Ce sont des estimations.")


def test_phrase_net_plusieurs_marches_mais_un_seul_calculable():
    n = _net("COTONOU", "Marché de Dantokpa", "125")
    phrase = redaction.phrase_francais_net([n], direct=False)
    assert "vous gagneriez environ 8575" in phrase


def test_phrase_net_marche_sans_ville_est_nomme_par_son_marche():
    n = _net(None, "Marché de Glazoué", "125")
    resultats = [n, _net("COTONOU", "Marché de Dantokpa", "125")]
    assert "Glazoué" in redaction.phrase_francais_net(resultats, direct=False)

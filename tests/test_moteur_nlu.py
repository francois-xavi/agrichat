import pytest

from app.moteur import nlu
from app.moteur.modeles import Termes

PRODUITS = [
    {"produit_id": 1, "produit": "Maïs Grain Sec"},
    {"produit_id": 2, "produit": "Niébé Grain Sec"},
    {"produit_id": 3, "produit": "Arachide Sec Décortiqué"},
    {"produit_id": 4, "produit": "Igname Frais"},
]
MARCHES = [
    {"marche_id": 10, "marche": "Marché de Dantokpa", "ville": "COTONOU"},
    {"marche_id": 11, "marche": "Marché de N'Dali", "ville": "N'DALI"},
    {"marche_id": 12, "marche": "Marché de Arzeke", "ville": "PARAKOU"},
    {"marche_id": 13, "marche": "Marché de Glazoué", "ville": None},
]


def test_normaliser_retire_accents_et_ponctuation():
    assert nlu.normaliser("  N'Dali ") == "n dali"
    assert nlu.normaliser("Maïs Grain-Sec") == "mais grain sec"
    assert nlu.normaliser("ẹ̀wà ọ̀kẹ́") == "ewa oke"


@pytest.mark.parametrize(
    "valeur, attendu",
    [
        ("  Maïs ", "Maïs"),
        ("null", None),
        ("None", None),
        ("", None),
        (None, None),
        (3, None),
    ],
)
def test_nettoyer_terme(valeur, attendu):
    assert nlu.nettoyer_terme(valeur) == attendu


@pytest.mark.parametrize(
    "nom, attendu",
    [
        ("Maïs Grain Sec", "Maïs Grain Sec"),
        ("mais", "Maïs Grain Sec"),
        ("Niebe", "Niébé Grain Sec"),
        ("arachid", "Arachide Sec Décortiqué"),
        ("ignames", "Igname Frais"),
        ("riz", None),
        ("", None),
        (None, None),
    ],
)
def test_rapprocher_produits(nom, attendu):
    assert nlu.rapprocher(nom, [p["produit"] for p in PRODUITS]) == attendu


def test_rapprocher_ne_confond_pas_des_noms_differents():
    assert nlu.rapprocher("manioc", ["Maïs Grain Sec", "Mil Grain Sec"]) is None


def test_trouver_produit():
    assert nlu.trouver_produit("mais", PRODUITS)["produit_id"] == 1
    assert nlu.trouver_produit("riz", PRODUITS) is None
    assert nlu.trouver_produit(None, PRODUITS) is None


@pytest.mark.parametrize(
    "nom, attendu",
    [
        ("Cotonou", 10),
        ("Dantokpa", 10),
        ("marché de dantokpa", 10),
        ("Ndali", 11),
        ("parakou", 12),
        ("Arzeke", 12),
        ("Glazoué", 13),
        ("Lagos", None),
        (None, None),
    ],
)
def test_trouver_marche_par_ville_ou_marche(nom, attendu):
    trouve = nlu.trouver_marche(nom, MARCHES)
    assert (trouve["marche_id"] if trouve else None) == attendu


def test_marche_court():
    assert nlu.marche_court("Marché de Dantokpa") == "Dantokpa"
    assert nlu.marche_court("MARCHE DE N'DALI") == "N'DALI"
    assert nlu.marche_court("Marche du Grand Nord") == "Grand Nord"
    assert nlu.marche_court("Dantokpa") == "Dantokpa"


def test_descriptions_villes():
    assert nlu.descriptions_villes(MARCHES) == [
        "Cotonou (marché de Dantokpa)",
        "N'Dali (marché de N'Dali)",
        "Parakou (marché de Arzeke)",
        "Marché De Glazoué (marché de Glazoué)",
    ]


def test_extraire_envoie_le_texte_delimite_et_les_listes(monkeypatch):
    envoyes = []

    def faux(messages):
        envoyes.append(messages)
        return {"produit": "Maïs Grain Sec", "ville": "null"}

    monkeypatch.setattr(nlu.llm, "interroger_json", faux)
    termes = nlu.extraire(
        "Ìwọ̀n àgbàdo", ["Maïs Grain Sec"], ["Cotonou (marché de Dantokpa)"]
    )
    assert termes == Termes(produit="Maïs Grain Sec", ville=None)
    systeme, utilisateur = envoyes[0]
    assert "Maïs Grain Sec" in systeme["content"]
    assert "Cotonou (marché de Dantokpa)" in systeme["content"]
    assert utilisateur["content"] == "<<<\nÌwọ̀n àgbàdo\n>>>"

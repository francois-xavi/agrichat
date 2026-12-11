import pytest

from app.moteur import nlu
from app.moteur.modeles import Langue, Termes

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


# ---------- noms yoruba des produits ----------

NOMS_YORUBA = {
    "Niébé Grain Sec": "Ẹ̀wà",
    "Soja Grain Sec": "Ẹ̀wà soya",
    "Maïs Grain Sec": "Àgbàdo",
}


@pytest.fixture
def yoruba(monkeypatch):
    monkeypatch.setattr(nlu, "NOMS_PRODUITS_YORUBA", NOMS_YORUBA)
    return list(NOMS_YORUBA)


@pytest.mark.parametrize(
    "texte, nom, attendu",
    [
        ("Ìwọ̀n ẹ̀wà wo ni?", "Ẹ̀wà", True),
        ("EWA", "Ẹ̀wà", True),
        ("ìwọ̀n ewa soya", "Ẹ̀wà", False),  # « ẹ̀wà » est dans « ẹ̀wà soya »
        ("ìwọ̀n ewa soya", "Ẹ̀wà soya", True),
        ("ewa soya ati ewa", "Ẹ̀wà", True),
        ("ewaa", "Ẹ̀wà", False),  # un mot entier, pas un morceau de mot
        ("agbado", "", False),
    ],
)
def test_contient_nom(yoruba, texte, nom, attendu):
    assert nlu.contient_nom(texte, nom, NOMS_YORUBA.values()) is attendu


@pytest.mark.parametrize(
    "texte, attendu",
    [
        ("Elo ni àgbàdo ní Cotonou?", "Maïs Grain Sec"),
        ("elo ni ewa", "Niébé Grain Sec"),
        ("elo ni ewa soya", "Soja Grain Sec"),
        ("agbado ati ewa", None),  # deux produits : on laisse le modèle trancher
        ("bonjour", None),
    ],
)
def test_produit_par_mot_yoruba(yoruba, texte, attendu):
    assert nlu.produit_par_mot_yoruba(texte, yoruba) == attendu


def test_produit_par_mot_yoruba_ignore_les_produits_hors_liste(yoruba):
    assert nlu.produit_par_mot_yoruba("agbado", ["Soja Grain Sec"]) is None


def test_extraire_le_mot_yoruba_l_emporte_sur_le_modele(monkeypatch, yoruba):
    monkeypatch.setattr(
        nlu.llm,
        "interroger_json",
        lambda m: {"produit": "Niébé Grain Sec", "ville": "Cotonou"},
    )
    termes = nlu.extraire("elo ni ewa soya", yoruba, ["Cotonou (marché de Dantokpa)"])
    assert termes == Termes(produit="Soja Grain Sec", ville="Cotonou")


def test_extraire_sans_mot_yoruba_le_modele_decide(monkeypatch, yoruba):
    monkeypatch.setattr(
        nlu.llm,
        "interroger_json",
        lambda m: {"produit": "Maïs Grain Sec", "ville": None},
    )
    assert nlu.extraire("agbado", ["Soja Grain Sec"], []).produit == "Maïs Grain Sec"


def test_extraire_choisit_la_consigne_selon_la_langue(monkeypatch):
    envoyes = []
    monkeypatch.setattr(
        nlu.llm, "interroger_json", lambda m: envoyes.append(m[0]["content"]) or {}
    )
    nlu.extraire("prix du maïs ?", [], [], Langue.FRANCAIS)
    nlu.extraire("elo ni agbado", [], [])
    assert "message écrit en français" in envoyes[0]
    assert "en yoruba" in envoyes[1]


# ---------- transcriptions imparfaites des noms yoruba ----------

TOUS_LES_NOMS = {
    "Arachide Sec Décortiqué": "Ẹ̀pà",
    "Igname Frais": "Ìṣu",
    "Maïs Grain Sec": "Àgbàdo",
    "Mil Grain Sec": "Jérò",
    "Niébé Grain Sec": "Ẹ̀wà",
    "Soja Grain Sec": "Ẹ̀wà soya",
}


@pytest.fixture
def six_produits(monkeypatch):
    monkeypatch.setattr(nlu, "NOMS_PRODUITS_YORUBA", TOUS_LES_NOMS)
    return list(TOUS_LES_NOMS)


@pytest.mark.parametrize(
    "transcription, attendu",
    [
        # exactes, avec ou sans accents ni points souscrits
        ("Ẹ̀wà", "Niébé Grain Sec"),
        ("ewa", "Niébé Grain Sec"),
        ("Ìṣu", "Igname Frais"),
        # mot coupé par la transcription
        ("Ẹ̀ wa", "Niébé Grain Sec"),
        ("ẹ wà", "Niébé Grain Sec"),
        ("ì ṣu", "Igname Frais"),
        ("àgbà dò", "Maïs Grain Sec"),
        # le soja, même coupé, ne devient pas du niébé
        ("Ẹ̀wà so ya", "Soja Grain Sec"),
        ("ewa s oya", "Soja Grain Sec"),
        ("ewa soya", "Soja Grain Sec"),
        # une faute dans un nom d'au moins 5 lettres
        ("àgbadu", "Maïs Grain Sec"),
        ("agbaddo", "Maïs Grain Sec"),
        # noms courts : pas de tolérance, un autre mot ne passe pas pour un produit
        ("Ẹ̀bà", None),
        ("Jéru", None),
        ("ewaa", None),
        ("ni wa", None),
        # deux produits cités : on laisse le modèle trancher
        ("ẹ̀wà àti àgbàdo", None),
    ],
)
def test_produit_reconnu_malgre_une_transcription_imparfaite(
    six_produits, transcription, attendu
):
    assert (
        nlu.produit_par_mot_yoruba(f"Elo ni {transcription} ?", six_produits) == attendu
    )


def test_fenetre_ignore_les_espaces_et_tolere_une_faute_seulement_pour_les_noms_longs():
    assert nlu._fenetre(["elo", "e", "wa"], "ewa") == (1, 3)
    assert nlu._fenetre(["agbadu"], "agbado") == (0, 1)
    assert nlu._fenetre(["ewo"], "ewa") is None  # 3 lettres : exact seulement
    assert nlu._fenetre(["a", "b", "c", "d"], "abcd") is None  # au plus 3 mots collés
    assert nlu._fenetre([], "ewa") is None


def test_contient_nom_retire_toutes_les_occurrences_du_nom_long():
    tous = TOUS_LES_NOMS.values()
    assert not nlu.contient_nom("ewa soya ati ewa so ya", "Ẹ̀wà", tous)
    assert nlu.contient_nom("ewa soya ati e wa", "Ẹ̀wà", tous)


# ---------- revenu net : quantité et intention ----------


@pytest.mark.parametrize(
    "texte, attendu",
    [
        ("combien si je vends 300 kg de maïs", 300),
        ("2 sacs de soja", 200),
        ("1,5 tonne de maïs", 1500),
        ("1 000 kilos", 1000),
        ("12.5 kgs", 12),
        ("10kg", 10),
        ("5 SACS", 500),
        ("je vends du maïs", None),
        ("0 kg", None),
        ("500000 kg", None),
        (None, None),
        (300, None),
    ],
)
def test_quantite_kg(texte, attendu):
    assert nlu.quantite_kg(texte) == attendu


@pytest.mark.parametrize(
    "donnees, attendu",
    [
        ({"intention": "net"}, "net"),
        ({"intention": " NET "}, "net"),
        ({"intention": "prix"}, "prix"),
        ({"intention": "autre chose"}, "prix"),
        ({"intention": None}, "prix"),
        ({}, "prix"),
    ],
)
def test_intention_de(donnees, attendu):
    assert nlu.intention_de(donnees) == attendu


def test_extraire_francais_releve_intention_et_quantite_ecrite(monkeypatch):
    monkeypatch.setattr(
        nlu.llm,
        "interroger_json",
        lambda m: {"produit": "Maïs Grain Sec", "ville": None, "intention": "net"},
    )
    termes = nlu.extraire(
        "combien je gagne si je vends 300 kg de maïs", [], [], Langue.FRANCAIS
    )
    assert termes == Termes("Maïs Grain Sec", None, intention="net", quantite_kg=300)


def test_extraire_francais_prend_la_quantite_donnee_par_le_modele_a_defaut(
    monkeypatch,
):
    monkeypatch.setattr(
        nlu.llm,
        "interroger_json",
        lambda m: {"produit": "Maïs", "intention": "net", "quantite": "deux sacs"},
    )
    assert nlu.extraire("combien je gagne", [], [], Langue.FRANCAIS).quantite_kg is None
    monkeypatch.setattr(
        nlu.llm,
        "interroger_json",
        lambda m: {"produit": "Maïs", "intention": "net", "quantite": "2 sacs"},
    )
    assert nlu.extraire("combien je gagne", [], [], Langue.FRANCAIS).quantite_kg == 200


def test_extraire_yoruba_reste_une_demande_de_prix(monkeypatch):
    monkeypatch.setattr(
        nlu.llm,
        "interroger_json",
        lambda m: {"produit": "Maïs Grain Sec", "intention": "net", "quantite": "5 kg"},
    )
    termes = nlu.extraire("elo ni agbado", [], [], Langue.YORUBA)
    assert termes.intention == "prix" and termes.quantite_kg is None

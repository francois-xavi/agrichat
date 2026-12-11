from datetime import date
from decimal import Decimal

import pytest

from app.config import MARCHES_RETENUS
from app.moteur import pipeline
from app.moteur.modeles import DemandeIncomplete, ErreurMoteur, Langue, Termes
from app.moteur.routeur import Routage

PRODUITS = [
    {"produit_id": 1, "produit": "Maïs Grain Sec"},
    {"produit_id": 2, "produit": "Soja Grain Sec"},
]
MARCHES = [
    {
        "marche_id": 10,
        "marche": "Marché de Dantokpa",
        "ville": "COTONOU",
        "nom_normalise": MARCHES_RETENUS[0],
    },
    {
        "marche_id": 11,
        "marche": "Marché de N'Dali",
        "ville": "N'DALI",
        "nom_normalise": MARCHES_RETENUS[5],
    },
]


def ligne(marche_id, marche, ville, prix):
    return {
        "produit_id": 1,
        "produit": "Maïs Grain Sec",
        "marche_id": marche_id,
        "marche": marche,
        "ville": ville,
        "collecte_le": date(2026, 12, 8),
        "source": "SIM",
        "prix_reference": Decimal(prix),
        "unite": "FCFA/kg",
    }


DANTOKPA = ligne(10, "Marché de Dantokpa", "COTONOU", "125.00")
NDALI = ligne(11, "Marché de N'Dali", "N'DALI", "150.00")


@pytest.fixture
def moteur(monkeypatch):
    """Base, routeur, NLU et voix remplacés ; ``phrases`` garde ce que la voix a dû lire."""
    etat = {
        "termes": Termes("mais", None, intention="net"),
        "lignes": [DANTOKPA, NDALI],
        "voix": b"OggS-net",
        "phrases": [],
    }
    monkeypatch.setattr(pipeline.db, "produits", lambda: PRODUITS)
    monkeypatch.setattr(pipeline.db, "marches", lambda: MARCHES)
    monkeypatch.setattr(pipeline.db, "marches_menu", lambda pid: MARCHES)
    monkeypatch.setattr(
        pipeline.db,
        "prix",
        lambda produit_id, marche_id=None: [
            l for l in etat["lignes"] if marche_id in (None, l["marche_id"])
        ],
    )
    monkeypatch.setattr(pipeline.audio, "vers_mp3_16k", lambda note: note)
    monkeypatch.setattr(
        pipeline.routeur,
        "router",
        lambda mp3, produits, villes: Routage(Langue.FRANCAIS, etat["termes"]),
    )
    monkeypatch.setattr(
        pipeline.nlu, "extraire", lambda texte, produits, villes, langue: etat["termes"]
    )

    def synthese(phrase):
        etat["phrases"].append(phrase)
        if isinstance(etat["voix"], Exception):
            raise etat["voix"]
        return etat["voix"]

    monkeypatch.setattr(pipeline.tts_francais, "synthetiser", synthese)
    return etat


def test_message_ecrit_sans_ville_compare_tous_les_marches_avec_100_kg(moteur):
    r = pipeline.repondre_texte("combien je gagne si je vends du maïs")
    assert r.langue is Langue.FRANCAIS
    assert "100 kg de Maïs Grain Sec vendus depuis Kétou" in r.texte
    assert "Meilleur choix" in r.texte
    assert r.texte.index("N'Dali") < r.texte.index(
        "Dantokpa"
    )  # le meilleur net d'abord
    assert "nouvelle recherche" not in r.texte


def test_message_ecrit_net_a_aussi_une_reponse_parlee(moteur):
    r = pipeline.repondre_texte("combien je gagne si je vends du maïs")
    assert r.audio() == b"OggS-net"
    assert "meilleur marché est le" in moteur["phrases"][0]


def test_la_voix_n_est_fabriquee_qu_a_la_demande(moteur):
    pipeline.repondre_texte("combien je gagne si je vends du maïs")
    assert moteur["phrases"] == []


def test_ville_demandee_donne_le_detail_d_un_seul_marche(moteur):
    moteur["termes"] = Termes("mais", "Cotonou", intention="net", quantite_kg=300)
    r = pipeline.repondre_texte("combien si je vends 300 kg de maïs à Cotonou")
    assert "300 kg de Maïs Grain Sec vendus au Marché de Dantokpa" in r.texte
    assert "• Transport (130 km)" in r.texte
    assert "Pour une autre quantité" not in r.texte
    r.audio()
    assert moteur["phrases"][0].startswith("Pour 300 kilos de Maïs Grain Sec")


def test_ville_sans_prix_retombe_sur_tous_les_marches_et_le_dit(moteur):
    moteur["termes"] = Termes("mais", "Savalou", intention="net")
    moteur["lignes"] = [DANTOKPA, NDALI]
    r = pipeline.repondre_texte("combien si je vends du maïs à Savalou")
    assert "Meilleur choix" in r.texte


def test_note_vocale_francaise_net(moteur):
    moteur["termes"] = Termes("mais", "Cotonou", intention="net", quantite_kg=200)
    r = pipeline.repondre(b"note")
    assert "200 kg de Maïs Grain Sec" in r.texte
    assert r.audio() == b"OggS-net"


def test_note_vocale_yoruba_ne_passe_jamais_par_le_net(moteur, monkeypatch):
    monkeypatch.setattr(
        pipeline.routeur,
        "router",
        lambda mp3, produits, villes: Routage(Langue.YORUBA, Termes()),
    )
    monkeypatch.setattr(pipeline.serveur_gpu, "transcrire", lambda note: "yoruba")
    monkeypatch.setattr(pipeline.serveur_gpu, "synthetiser", lambda p: b"yo")
    monkeypatch.setattr(pipeline.redaction, "phrase_yoruba", lambda l: "phrase yoruba")
    # Même si le NLU « voyait » une intention net, le yoruba reste un prix.
    r = pipeline.repondre(b"note")
    assert r.langue is Langue.YORUBA and "Revenu net" not in r.texte


def test_net_sans_produit_demande_le_menu_des_produits_net(moteur):
    moteur["termes"] = Termes(None, None, intention="net")
    with pytest.raises(DemandeIncomplete) as e:
        pipeline.repondre_texte("combien je gagne ?")
    assert e.value.produit_id is None and e.value.intention == "net"


def test_net_produit_sans_aucun_prix_garde_le_produit_et_l_intention(moteur):
    moteur["lignes"] = []
    with pytest.raises(DemandeIncomplete) as e:
        pipeline.repondre_texte("combien je gagne si je vends du maïs")
    assert e.value.produit_id == 1 and e.value.intention == "net"


def test_net_impossible_sans_distance_connue_est_une_erreur_du_moteur(moteur):
    moteur["lignes"] = [ligne(50, "Marché de Inconnu", "NULLE PART", "100")]
    moteur["termes"] = Termes("mais", None, intention="net")
    with pytest.raises(ErreurMoteur):
        pipeline.repondre_texte("combien je gagne si je vends du maïs")


def test_audio_en_echec_le_texte_est_deja_la_et_la_voix_donne_none(moteur):
    moteur["voix"] = ErreurMoteur("Gemini indisponible")
    r = pipeline.repondre_texte("combien je gagne si je vends du maïs")
    assert "Meilleur choix" in r.texte and r.audio() is None


# ---------- choix par menu ----------


def test_menu_un_marche(moteur):
    r = pipeline.repondre_net(1, 10)
    assert "Marché de Dantokpa" in r.texte and "• Négociation" in r.texte
    assert "100 kg" in r.texte and "Pour une autre quantité" in r.texte
    assert r.audio() == b"OggS-net"


def test_menu_tous_les_marches(moteur):
    r = pipeline.repondre_net(1, None)
    assert "Meilleur choix" in r.texte


def test_menu_produit_sans_prix(moteur):
    moteur["lignes"] = []
    with pytest.raises(DemandeIncomplete) as e:
        pipeline.repondre_net(1, None)
    assert e.value.intention == "net"

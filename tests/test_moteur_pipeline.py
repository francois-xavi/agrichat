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
        "marche": "Marché de Autre",
        "ville": "AUTRE",
        "nom_normalise": "MARCHE DE HORS DEMO",
    },
]
LIGNE = {
    "produit_id": 1,
    "produit": "Maïs Grain Sec",
    "marche_id": 10,
    "marche": "Marché de Dantokpa",
    "ville": "COTONOU",
    "collecte_le": date(2026, 11, 25),
    "source": "SIM",
    "prix_reference": Decimal("125.00"),
    "prix_min": Decimal("120.00"),
    "prix_max": Decimal("130.00"),
    "nb_observations": 3,
    "unite": "FCFA/kg",
}


@pytest.fixture
def moteur(monkeypatch):
    """Remplace la base, le routeur, le NLU et les voix ; ``journal`` garde les appels."""
    etat = {
        "langue": Langue.FRANCAIS,
        "termes": Termes("mais", "Cotonou"),
        "lignes": [LIGNE],
        "voix_fr": b"OggS-fr",
        "voix_yo": b"OggS-yo",
        "journal": [],
    }
    journal = etat["journal"]

    monkeypatch.setattr(pipeline.db, "produits", lambda: PRODUITS)
    monkeypatch.setattr(pipeline.db, "marches", lambda: MARCHES)
    monkeypatch.setattr(
        pipeline.db,
        "prix",
        lambda p, m: journal.append(("prix", p, m)) or etat["lignes"],
    )
    monkeypatch.setattr(pipeline.audio, "vers_mp3_16k", lambda note: b"mp3:" + note)

    def faux_routeur(mp3, produits, villes):
        journal.append(("routeur", mp3, produits, villes))
        return Routage(
            etat["langue"],
            etat["termes"] if etat["langue"] is Langue.FRANCAIS else Termes(),
        )

    monkeypatch.setattr(pipeline.routeur, "router", faux_routeur)
    monkeypatch.setattr(
        pipeline.serveur_gpu,
        "transcrire",
        lambda note: journal.append(("stt", note)) or "texte yoruba",
    )

    def faux_nlu(texte, produits, villes):
        journal.append(("nlu", texte))
        return etat["termes"]

    monkeypatch.setattr(pipeline.nlu, "extraire", faux_nlu)
    monkeypatch.setattr(pipeline.redaction, "phrase_francais", lambda l: "phrase fr")
    monkeypatch.setattr(pipeline.redaction, "phrase_yoruba", lambda l: "phrase yo")

    def voix(cle, nom):
        def faux(phrase):
            journal.append((nom, phrase))
            if isinstance(etat[cle], Exception):
                raise etat[cle]
            return etat[cle]

        return faux

    monkeypatch.setattr(pipeline.tts_francais, "synthetiser", voix("voix_fr", "tts_fr"))
    monkeypatch.setattr(pipeline.serveur_gpu, "synthetiser", voix("voix_yo", "tts_yo"))
    return etat


def test_francais_de_bout_en_bout(moteur):
    r = pipeline.repondre(b"note")
    assert r.langue is Langue.FRANCAIS
    assert r.audio_ogg == b"OggS-fr"
    assert "Maïs Grain Sec au Marché de Dantokpa (Cotonou)" in r.texte
    assert "125,00 FCFA/kg" in r.texte
    assert r.texte.endswith("Envoyez un message pour faire une nouvelle recherche.")
    journal = moteur["journal"]
    assert ("prix", 1, 10) in journal
    assert ("tts_fr", "phrase fr") in journal
    assert not any(e[0] in ("stt", "nlu", "tts_yo") for e in journal)


def test_le_routeur_recoit_le_mp3_et_seulement_les_marches_retenus(moteur):
    pipeline.repondre(b"note")
    _, mp3, produits, villes = moteur["journal"][0]
    assert mp3 == b"mp3:note"
    assert produits == ["Maïs Grain Sec", "Soja Grain Sec"]
    assert villes == ["Cotonou (marché de Dantokpa)"]


def test_yoruba_transcrit_comprend_puis_repond_en_yoruba(moteur):
    moteur["langue"] = Langue.YORUBA
    r = pipeline.repondre(b"note")
    assert r.langue is Langue.YORUBA
    assert r.audio_ogg == b"OggS-yo"
    assert "125,00 FCFA/kg" in r.texte  # le texte, avec les chiffres, reste en français
    journal = moteur["journal"]
    assert ("stt", b"note") in journal  # le serveur GPU reçoit la note d'origine
    assert ("nlu", "texte yoruba") in journal
    assert ("tts_yo", "phrase yo") in journal
    assert not any(e[0] == "tts_fr" for e in journal)


@pytest.mark.parametrize(
    "termes", [Termes(), Termes(None, "Cotonou"), Termes("riz", "Cotonou")]
)
def test_produit_inconnu_ou_absent(moteur, termes):
    moteur["termes"] = termes
    with pytest.raises(DemandeIncomplete) as e:
        pipeline.repondre(b"note")
    assert e.value.produit_id is None


@pytest.mark.parametrize("ville", [None, "Lagos", "Marché de Autre"])
def test_ville_absente_ou_hors_demo_propose_les_villes_du_produit(moteur, ville):
    moteur["termes"] = Termes("mais", ville)
    with pytest.raises(DemandeIncomplete) as e:
        pipeline.repondre(b"note")
    assert e.value.produit_id == 1


def test_aucun_prix_propose_les_villes_du_produit(moteur):
    moteur["lignes"] = []
    with pytest.raises(DemandeIncomplete) as e:
        pipeline.repondre(b"note")
    assert e.value.produit_id == 1


def test_voix_en_echec_le_texte_part_quand_meme(moteur):
    moteur["voix_fr"] = ErreurMoteur("saturé")
    r = pipeline.repondre(b"note")
    assert r.audio_ogg is None
    assert "125,00 FCFA/kg" in r.texte


def test_redaction_yoruba_refusee_le_texte_part_sans_audio(moteur, monkeypatch):
    moteur["langue"] = Langue.YORUBA

    def refus(ligne):
        raise ErreurMoteur("phrase yoruba : chiffres interdits")

    monkeypatch.setattr(pipeline.redaction, "phrase_yoruba", refus)
    r = pipeline.repondre(b"note")
    assert r.audio_ogg is None
    assert not any(e[0] == "tts_yo" for e in moteur["journal"])
    assert "Maïs Grain Sec" in r.texte


def test_echec_du_routeur_remonte(moteur, monkeypatch):
    def refus(mp3, produits, villes):
        raise ErreurMoteur("langue non prise en charge")

    monkeypatch.setattr(pipeline.routeur, "router", refus)
    with pytest.raises(ErreurMoteur):
        pipeline.repondre(b"note")

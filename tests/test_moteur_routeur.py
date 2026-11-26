import pytest

from app.moteur import routeur
from app.moteur.modeles import ErreurMoteur, Langue, Termes


@pytest.fixture
def modele(monkeypatch):
    """Fait répondre le « modèle » ; ``envoyes`` garde les messages reçus."""
    etat = {"reponse": {}, "envoyes": []}

    def faux(messages):
        etat["envoyes"].append(messages)
        return etat["reponse"]

    monkeypatch.setattr(routeur.llm, "interroger_json", faux)
    return etat


def test_francais_garde_produit_et_ville(modele):
    modele["reponse"] = {
        "langue": "fr",
        "produit": "Maïs Grain Sec",
        "ville": "Cotonou",
    }
    r = routeur.router(b"mp3", ["Maïs Grain Sec"], ["Cotonou (marché de Dantokpa)"])
    assert r.langue is Langue.FRANCAIS
    assert r.termes == Termes("Maïs Grain Sec", "Cotonou")


def test_yoruba_ignore_produit_et_ville(modele):
    modele["reponse"] = {"langue": "yo", "produit": "Maïs", "ville": "Cotonou"}
    r = routeur.router(b"mp3", [], [])
    assert r.langue is Langue.YORUBA
    assert r.termes == Termes()


def test_valeurs_absentes_deviennent_none(modele):
    modele["reponse"] = {"langue": " FR ", "produit": "null", "ville": None}
    r = routeur.router(b"mp3", [], [])
    assert r.langue is Langue.FRANCAIS
    assert r.termes == Termes()


@pytest.mark.parametrize("reponse", [{"langue": "autre"}, {"langue": "en"}, {}])
def test_autre_langue_refusee(modele, reponse):
    modele["reponse"] = reponse
    with pytest.raises(ErreurMoteur, match="langue"):
        routeur.router(b"mp3", [], [])


def test_l_audio_et_les_listes_sont_envoyes(modele):
    modele["reponse"] = {"langue": "fr"}
    routeur.router(b"mp3", ["Soja Grain Sec"], ["Parakou (marché de Arzeke)"])
    systeme, utilisateur = modele["envoyes"][0]
    assert "Soja Grain Sec" in systeme["content"]
    assert "Parakou (marché de Arzeke)" in systeme["content"]
    assert [p["type"] for p in utilisateur["content"]] == ["text", "input_audio"]

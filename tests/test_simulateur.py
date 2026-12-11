import base64

import pytest
from fastapi.testclient import TestClient

from app import bot, main, medias, simulateur
from app.moteur.modeles import ErreurMoteur, Langue, Reponse


@pytest.fixture
def donnees(monkeypatch):
    bot._deja_traites.clear()
    bot._menus.clear()
    monkeypatch.setattr(
        bot.db, "produits", lambda: [{"produit_id": 1, "produit": "Maïs"}]
    )
    monkeypatch.setattr(
        bot.db,
        "marches_menu",
        lambda pid: [{"marche_id": 7, "marche": "Marché de X", "ville": "COTONOU"}],
    )


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "SIMULATEUR", True)
    return TestClient(main.app)


def test_menu_puis_choix(donnees):
    reponses = simulateur.traiter("session-1", "Bonjour")
    assert reponses[0]["type"] == "texte" and "1. Voir un prix" in reponses[0]["texte"]
    assert "2. Calculer mon revenu net" in reponses[0]["texte"]
    reponses = simulateur.traiter("session-1", "1")
    assert "1. Maïs" in reponses[0]["texte"]
    reponses = simulateur.traiter("session-1", "1")
    assert "1. Cotonou (Marché de X)" in reponses[0]["texte"]


def test_canal_configure_inchange(donnees):
    simulateur.traiter("session-2", "Bonjour")
    assert bot.canal_force.get() is None


def test_note_vocale(donnees, monkeypatch):
    monkeypatch.setattr(bot, "MOTEUR_VOCAL", True)
    monkeypatch.setattr(simulateur.audio, "vers_ogg", lambda brut: b"OggS-note")
    recu = []

    def repondre(note):
        recu.append(note)
        return Reponse("Maïs : 120 FCFA/kg", b"OggS-voix", Langue.FRANCAIS)

    monkeypatch.setattr(bot.pipeline, "repondre", repondre)
    note = base64.b64encode(b"webm").decode()
    reponses = simulateur.traiter("session-3", "", note)
    assert recu == [b"OggS-note"]
    assert reponses[0] == {"type": "texte", "texte": "Maïs : 120 FCFA/kg"}
    cle = reponses[1]["url"].removeprefix("/medias/").removesuffix(".ogg")
    assert medias.lire(cle) == b"OggS-voix"


def test_audio_invalide(monkeypatch):
    with pytest.raises(ValueError):
        simulateur.lire_audio("pas du base64 !")
    with pytest.raises(ValueError):
        simulateur.lire_audio("")

    def panne(brut):
        raise ErreurMoteur("ffmpeg")

    monkeypatch.setattr(simulateur.audio, "vers_ogg", panne)
    with pytest.raises(ValueError):
        simulateur.lire_audio(base64.b64encode(b"x").decode())


def test_note_expiree():
    with pytest.raises(ErreurMoteur):
        simulateur.Conversation().telecharger_audio("inconnue")


def test_routes_desactivees_par_defaut(monkeypatch):
    monkeypatch.setattr(main, "SIMULATEUR", False)
    c = TestClient(main.app)
    assert c.get("/demo").status_code == 404
    assert c.post("/demo/messages", json={"session": "x" * 8}).status_code == 404


def test_routes_demo(client, donnees):
    assert "AgriChat" in client.get("/demo").text
    r = client.post("/demo/messages", json={"session": "s" * 8, "texte": "Bonjour"})
    assert r.status_code == 200 and "Voir un prix" in r.json()["reponses"][0]["texte"]
    vide = client.post("/demo/messages", json={"session": "s" * 8, "texte": " "})
    assert vide.status_code == 422
    mauvais = client.post("/demo/messages", json={"session": "s" * 8, "audio": "%%%"})
    assert mauvais.status_code == 422

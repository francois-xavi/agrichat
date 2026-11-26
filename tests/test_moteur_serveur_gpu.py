import pytest
import requests

from app.moteur import serveur_gpu
from app.moteur.modeles import ErreurMoteur


class FausseReponse:
    def __init__(self, statut=200, contenu=b"", donnees=None):
        self.status_code = statut
        self.content = contenu
        self._donnees = donnees

    def json(self):
        if self._donnees is None:
            raise ValueError("pas de JSON")
        return self._donnees


@pytest.fixture
def serveur(monkeypatch):
    """Serveur configuré ; ``appels`` mémorise les requêtes, ``reponse`` est modifiable."""
    monkeypatch.setattr(serveur_gpu, "KAGGLE_API_URL", "https://gpu.exemple")
    monkeypatch.setattr(serveur_gpu, "KAGGLE_API_KEY", "cle-partagee")
    etat = {"appels": [], "reponse": FausseReponse(), "erreur": None}

    def faux_post(url, **options):
        etat["appels"].append((url, options))
        if etat["erreur"]:
            raise etat["erreur"]
        return etat["reponse"]

    monkeypatch.setattr(serveur_gpu.requests, "post", faux_post)
    return etat


def test_transcrire_envoie_cle_et_audio(serveur):
    serveur["reponse"] = FausseReponse(donnees={"texte": "  pẹ́lẹ́ o  "})
    assert serveur_gpu.transcrire(b"ogg") == "pẹ́lẹ́ o"
    url, options = serveur["appels"][0]
    assert url == "https://gpu.exemple/stt"
    assert options["headers"]["X-API-Key"] == "cle-partagee"
    assert options["headers"]["ngrok-skip-browser-warning"] == "1"
    assert options["files"]["audio"][1] == b"ogg"


@pytest.mark.parametrize(
    "reponse",
    [
        FausseReponse(statut=401),
        FausseReponse(statut=503),
        FausseReponse(donnees=None),
        FausseReponse(donnees={"autre": "x"}),
        FausseReponse(donnees={"texte": "   "}),
    ],
)
def test_transcrire_refuse_les_reponses_inutilisables(serveur, reponse):
    serveur["reponse"] = reponse
    with pytest.raises(ErreurMoteur):
        serveur_gpu.transcrire(b"ogg")


def test_serveur_injoignable_devient_erreur_moteur(serveur):
    serveur["erreur"] = requests.ConnectionError("coupé")
    with pytest.raises(ErreurMoteur, match="injoignable"):
        serveur_gpu.transcrire(b"ogg")
    serveur["erreur"] = requests.Timeout("trop long")
    with pytest.raises(ErreurMoteur):
        serveur_gpu.synthetiser("texte")


@pytest.mark.parametrize("champ", ["KAGGLE_API_URL", "KAGGLE_API_KEY"])
def test_serveur_non_configure_aucun_appel(serveur, monkeypatch, champ):
    monkeypatch.setattr(serveur_gpu, champ, "")
    with pytest.raises(ErreurMoteur, match="non configuré"):
        serveur_gpu.transcrire(b"ogg")
    assert serveur["appels"] == []


def test_synthetiser_demande_de_l_ogg(serveur):
    serveur["reponse"] = FausseReponse(contenu=b"OggS-audio")
    assert serveur_gpu.synthetiser("  Ẹ káàbọ̀  ") == b"OggS-audio"
    url, options = serveur["appels"][0]
    assert url == "https://gpu.exemple/tts"
    assert options["json"] == {"texte": "Ẹ káàbọ̀", "format": "ogg"}


def test_synthetiser_refuse_audio_invalide(serveur):
    serveur["reponse"] = FausseReponse(contenu=b"<html>page d'avertissement</html>")
    with pytest.raises(ErreurMoteur, match="invalide"):
        serveur_gpu.synthetiser("texte")


@pytest.mark.parametrize("texte", ["", "   ", "a" * (serveur_gpu.TAILLE_MAX_TEXTE + 1)])
def test_synthetiser_refuse_texte_vide_ou_trop_long(serveur, texte):
    with pytest.raises(ErreurMoteur):
        serveur_gpu.synthetiser(texte)
    assert serveur["appels"] == []


def test_les_erreurs_ne_contiennent_jamais_le_texte(serveur):
    serveur["reponse"] = FausseReponse(statut=500)
    with pytest.raises(ErreurMoteur) as e:
        serveur_gpu.synthetiser("phrase secrete de l'utilisateur")
    assert "secrete" not in str(e.value)

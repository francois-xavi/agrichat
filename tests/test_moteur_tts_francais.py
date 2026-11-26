import base64

import pytest
import requests

from app.moteur import tts_francais
from app.moteur.modeles import ErreurMoteur


class FausseReponse:
    def __init__(self, statut=200, donnees=None):
        self.status_code = statut
        self._donnees = donnees

    def json(self):
        if self._donnees is None:
            raise ValueError("pas de JSON")
        return self._donnees


def reponse_audio(octets):
    partie = {"inlineData": {"data": base64.b64encode(octets).decode()}}
    return FausseReponse(donnees={"candidates": [{"content": {"parts": [partie]}}]})


@pytest.fixture
def gemini(monkeypatch):
    """Rejoue une réponse par modèle ; ``conversions`` garde les appels à ffmpeg."""
    monkeypatch.setattr(tts_francais, "GEMINI_API_KEY", "cle")
    monkeypatch.setattr(
        tts_francais, "GEMINI_MODELES_TTS", ["gemini-3.8-x", "gemini-2.5-x"]
    )
    monkeypatch.setattr(tts_francais, "GEMINI_VOIX_TTS", "Kore")
    etat = {"scenario": {}, "appels": [], "conversions": []}

    def faux_post(url, **options):
        etat["appels"].append((url, options))
        resultat = etat["scenario"][url.split("/models/")[1].split(":")[0]]
        if isinstance(resultat, Exception):
            raise resultat
        return resultat

    def fausse_conversion(donnees, brut_pcm_16_bits=False):
        etat["conversions"].append((donnees, brut_pcm_16_bits))
        return b"OggS-converti"

    monkeypatch.setattr(tts_francais.requests, "post", faux_post)
    monkeypatch.setattr(tts_francais.audio, "vers_ogg_opus", fausse_conversion)
    return etat


def test_wav_complet_converti_sans_declarer_de_pcm(gemini):
    gemini["scenario"] = {"gemini-3.8-x": reponse_audio(b"RIFF....wav")}
    assert tts_francais.synthetiser("Bonjour") == b"OggS-converti"
    assert gemini["conversions"] == [(b"RIFF....wav", False)]


def test_echantillons_bruts_declares_comme_pcm(gemini):
    gemini["scenario"] = {"gemini-3.8-x": reponse_audio(b"\x01\x02\x03\x04")}
    tts_francais.synthetiser("Bonjour")
    assert gemini["conversions"] == [(b"\x01\x02\x03\x04", True)]


def test_requete_serie_3_et_cle_dans_l_entete(gemini):
    gemini["scenario"] = {"gemini-3.8-x": reponse_audio(b"RIFF")}
    tts_francais.synthetiser("Bonjour")
    url, options = gemini["appels"][0]
    assert url.endswith("/models/gemini-3.8-x:generateContent")
    assert options["headers"] == {"x-goog-api-key": "cle"}
    assert options["json"]["contents"][0]["parts"][0]["text"] == "Bonjour"
    assert options["json"]["generationConfig"]["responseModalities"] == ["AUDIO"]
    assert options["json"]["generationConfig"]["speechConfig"] == {
        "voiceConfig": {"voice": "Kore"}
    }


def test_ancienne_serie_decrit_la_voix_autrement():
    corps = tts_francais._corps("gemini-2.5-flash-preview-tts", "Bonjour")
    assert corps["generationConfig"]["speechConfig"] == {
        "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Kore"}}
    }


@pytest.mark.parametrize(
    "premier",
    [
        FausseReponse(statut=503),
        FausseReponse(donnees=None),
        FausseReponse(donnees={"candidates": []}),
        reponse_audio(b""),
        requests.Timeout("trop long"),
    ],
)
def test_modele_defaillant_le_suivant_prend_le_relais(gemini, premier):
    gemini["scenario"] = {
        "gemini-3.8-x": premier,
        "gemini-2.5-x": reponse_audio(b"RIFF"),
    }
    assert tts_francais.synthetiser("Bonjour") == b"OggS-converti"
    assert [u.split("/models/")[1].split(":")[0] for u, _ in gemini["appels"]] == [
        "gemini-3.8-x",
        "gemini-2.5-x",
    ]


def test_tous_les_modeles_echouent(gemini):
    gemini["scenario"] = {
        "gemini-3.8-x": FausseReponse(statut=503),
        "gemini-2.5-x": FausseReponse(statut=429),
    }
    with pytest.raises(ErreurMoteur, match="indisponible"):
        tts_francais.synthetiser("phrase secrete")


def test_sans_cle_aucun_appel(gemini, monkeypatch):
    monkeypatch.setattr(tts_francais, "GEMINI_API_KEY", "")
    with pytest.raises(ErreurMoteur, match="clé"):
        tts_francais.synthetiser("Bonjour")
    assert gemini["appels"] == []

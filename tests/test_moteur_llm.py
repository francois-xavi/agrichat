import base64
from types import SimpleNamespace

import openai
import pytest

from app.moteur import llm
from app.moteur.modeles import ErreurMoteur


def reponse(contenu):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=contenu))]
    )


class FauxClient:
    """Rejoue une réponse (ou une erreur) par modèle appelé et mémorise les appels."""

    def __init__(self, scenario):
        self.scenario = dict(scenario)
        self.appels = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **options):
        self.appels.append(options)
        resultat = self.scenario[options["model"]]
        if isinstance(resultat, Exception):
            raise resultat
        return reponse(resultat)


@pytest.fixture
def gemini(monkeypatch):
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "cle")
    monkeypatch.setattr(llm, "GEMINI_MODELES_LLM", ["m1", "m2"])

    def installer(scenario):
        faux = FauxClient(scenario)
        monkeypatch.setattr(llm, "_client", lambda: faux)
        return faux

    return installer


def erreur_connexion():
    # Erreur de la bibliothèque, sans requête réelle : le client HTTP interne a changé de nom selon les versions.
    return openai.OpenAIError("modèle saturé")


def test_premier_modele_suffit(gemini):
    faux = gemini({"m1": '{"langue": "fr"}'})
    messages = [{"role": "user", "content": "x"}]
    assert llm.interroger_json(messages) == {"langue": "fr"}
    assert [a["model"] for a in faux.appels] == ["m1"]
    assert faux.appels[0]["temperature"] == 0
    assert faux.appels[0]["messages"] == messages


def test_modele_sature_le_suivant_prend_le_relais(gemini):
    faux = gemini({"m1": erreur_connexion(), "m2": '{"ok": 1}'})
    assert llm.interroger_json([]) == {"ok": 1}
    assert [a["model"] for a in faux.appels] == ["m1", "m2"]


def test_reponse_sans_json_est_ecartee(gemini):
    gemini({"m1": "désolé, je ne sais pas", "m2": '{"ok": 2}'})
    assert llm.interroger_json([]) == {"ok": 2}


def test_json_entoure_de_texte_et_de_code(gemini):
    gemini({"m1": 'Voici :\n```json\n{"produit": "Maïs"}\n```'})
    assert llm.interroger_json([]) == {"produit": "Maïs"}


@pytest.mark.parametrize("contenu", ["[1, 2]", "{cassé", None, ""])
def test_json_inutilisable_passe_au_modele_suivant(gemini, contenu):
    gemini({"m1": contenu, "m2": '{"ok": 3}'})
    assert llm.interroger_json([]) == {"ok": 3}


def test_aucun_modele_ne_repond(gemini):
    gemini({"m1": erreur_connexion(), "m2": "pas de json"})
    with pytest.raises(ErreurMoteur, match="aucun modèle"):
        llm.interroger_json([{"role": "user", "content": "phrase secrete"}])


def test_sans_cle_aucun_appel(gemini, monkeypatch):
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "")
    monkeypatch.setattr(llm, "_client", lambda: pytest.fail("client créé sans clé"))
    with pytest.raises(ErreurMoteur, match="clé"):
        llm.interroger_json([])


def test_les_erreurs_ne_contiennent_pas_la_question(gemini):
    gemini({"m1": erreur_connexion(), "m2": erreur_connexion()})
    with pytest.raises(ErreurMoteur) as e:
        llm.interroger_json([{"role": "user", "content": "phrase secrete"}])
    assert "secrete" not in str(e.value)


def test_partie_audio_encode_en_base64():
    partie = llm.partie_audio_mp3(b"\x00\x01mp3")
    assert partie["type"] == "input_audio"
    assert partie["input_audio"]["format"] == "mp3"
    assert base64.b64decode(partie["input_audio"]["data"]) == b"\x00\x01mp3"


def test_client_vise_le_point_d_acces_compatible(monkeypatch):
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "cle-test")
    monkeypatch.setattr(llm, "GEMINI_BASE_URL", "https://exemple.test/openai/")
    client = llm._client()
    assert str(client.base_url) == "https://exemple.test/openai/"
    assert client.api_key == "cle-test"

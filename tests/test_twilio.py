import base64
import hashlib
import hmac

import pytest
from fastapi.testclient import TestClient

from app import bot, gowa, main, medias, twilio_wa
from app.moteur.modeles import DemandeIncomplete, ErreurMoteur, Langue, Reponse

URL = "https://agrichat.exemple"


@pytest.fixture
def config(monkeypatch):
    monkeypatch.setattr(twilio_wa, "TWILIO_AUTH_TOKEN", "jeton")
    monkeypatch.setattr(twilio_wa, "TWILIO_ACCOUNT_SID", "AC123")
    monkeypatch.setattr(twilio_wa, "TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
    monkeypatch.setattr(twilio_wa, "URL_PUBLIQUE", URL)


def signer(parametres):
    donnees = URL + twilio_wa.CHEMIN_WEBHOOK
    donnees += "".join(k + parametres[k] for k in sorted(parametres))
    return base64.b64encode(
        hmac.new(b"jeton", donnees.encode(), hashlib.sha1).digest()
    ).decode()


FORMULAIRE = {
    "MessageSid": "SM1",
    "From": "whatsapp:+22997000000",
    "Body": "Bonjour",
    "NumMedia": "0",
}


def test_signature(config):
    assert twilio_wa.signature_valide(FORMULAIRE, signer(FORMULAIRE))
    assert not twilio_wa.signature_valide(FORMULAIRE, "faux")
    assert not twilio_wa.signature_valide(
        {**FORMULAIRE, "Body": "x"}, signer(FORMULAIRE)
    )


def test_signature_refusee_sans_configuration(monkeypatch):
    monkeypatch.setattr(twilio_wa, "TWILIO_AUTH_TOKEN", "")
    assert not twilio_wa.signature_valide(FORMULAIRE, "x")


def test_messages_texte_audio_et_ignores():
    assert twilio_wa.messages_entrants(FORMULAIRE) == [
        {
            "id": "SM1",
            "numero": "whatsapp:+22997000000",
            "choix": "",
            "texte": "Bonjour",
            "audio": None,
        }
    ]
    note = {
        **FORMULAIRE,
        "Body": "",
        "NumMedia": "1",
        "MediaUrl0": "https://api.twilio.com/media/ME1",
        "MediaContentType0": "audio/ogg",
    }
    assert twilio_wa.messages_entrants(note)[0]["audio"] == (
        "https://api.twilio.com/media/ME1"
    )
    image = {**note, "MediaContentType0": "image/jpeg"}
    assert twilio_wa.messages_entrants(image)[0]["audio"] is None
    assert twilio_wa.messages_entrants({**FORMULAIRE, "From": "+229"}) == []


class Rep:
    status_code = 201
    text = ""
    content = b"OggS..."

    def raise_for_status(self):
        pass


def test_envoi_texte_et_audio(config, monkeypatch):
    envois = []
    monkeypatch.setattr(
        twilio_wa.requests,
        "post",
        lambda url, data, auth, timeout: envois.append((url, data, auth)) or Rep(),
    )
    twilio_wa.envoyer_texte("whatsapp:+229", "x" * 2000)
    twilio_wa.envoyer_audio("whatsapp:+229", b"OggS-audio")
    url, data, auth = envois[0]
    assert url.endswith("/Accounts/AC123/Messages.json")
    assert auth == ("AC123", "jeton")
    assert data["From"] == "whatsapp:+14155238886" and len(data["Body"]) == 1600
    lien = envois[1][1]["MediaUrl"]
    assert lien.startswith(f"{URL}/medias/") and lien.endswith(".ogg")
    cle = lien.rsplit("/", 1)[1].removesuffix(".ogg")
    assert medias.lire(cle) == b"OggS-audio"


def test_audio_impossible_sans_url_publique(monkeypatch):
    monkeypatch.setattr(twilio_wa, "URL_PUBLIQUE", "")
    with pytest.raises(ErreurMoteur):
        twilio_wa.envoyer_audio("whatsapp:+229", b"OggS")


def test_telechargement_note(config, monkeypatch):
    monkeypatch.setattr(twilio_wa.requests, "get", lambda url, auth, timeout: Rep())
    assert twilio_wa.telecharger_audio("https://api.twilio.com/m") == b"OggS..."

    def panne(url, auth, timeout):
        raise twilio_wa.requests.ConnectionError()

    monkeypatch.setattr(twilio_wa.requests, "get", panne)
    with pytest.raises(ErreurMoteur):
        twilio_wa.telecharger_audio("https://api.twilio.com/m")


def test_medias_expirent(monkeypatch):
    cle = medias.deposer(b"a")
    assert medias.lire(cle) == b"a"
    assert medias.lire("inconnue") is None
    temps = medias.time.monotonic() + 3600
    monkeypatch.setattr(medias.time, "monotonic", lambda: temps)
    assert medias.lire(cle) is None


def test_route_webhook_et_medias(config, monkeypatch):
    recus = []
    monkeypatch.setattr(bot, "traiter", recus.append)
    client = TestClient(main.app)
    entetes = {"Content-Type": "application/x-www-form-urlencoded"}
    r = client.post(
        "/webhook/twilio",
        data=FORMULAIRE,
        headers={**entetes, "X-Twilio-Signature": "faux"},
    )
    assert r.status_code == 401
    r = client.post(
        "/webhook/twilio",
        data=FORMULAIRE,
        headers={**entetes, "X-Twilio-Signature": signer(FORMULAIRE)},
    )
    assert r.status_code == 200 and recus[0]["id"] == "SM1"

    cle = medias.deposer(b"OggS")
    r = client.get(f"/medias/{cle}.ogg")
    assert r.content == b"OggS" and r.headers["content-type"] == "audio/ogg"
    assert client.get("/medias/inconnue.ogg").status_code == 404


def test_gowa_lit_seulement_dans_son_dossier(tmp_path, monkeypatch):
    (tmp_path / "statics" / "media").mkdir(parents=True)
    (tmp_path / "statics" / "media" / "n.ogg").write_bytes(b"OggS")
    (tmp_path / "secret.txt").write_text("x")
    monkeypatch.setattr(gowa, "GOWA_MEDIAS_DIR", str(tmp_path / "statics" / ".."))
    assert gowa.telecharger_audio("statics/media/n.ogg") == b"OggS"
    monkeypatch.setattr(gowa, "GOWA_MEDIAS_DIR", str(tmp_path / "statics"))
    with pytest.raises(ErreurMoteur):
        gowa.telecharger_audio("../secret.txt")


class CanalVocal:
    def __init__(self):
        self.envois = []

    def telecharger_audio(self, reference):
        return b"note"

    def envoyer_texte(self, numero, texte):
        self.envois.append(("texte", texte))

    def envoyer_audio(self, numero, ogg):
        self.envois.append(("audio", ogg))

    def envoyer_menu(self, numero, texte, bouton, titre_section, lignes):
        self.envois.append(("menu", [l["id"] for l in lignes]))


@pytest.fixture
def vocal(monkeypatch):
    c = CanalVocal()
    monkeypatch.setattr(bot, "canal", c)
    monkeypatch.setattr(bot, "MOTEUR_VOCAL", True)
    bot._deja_traites.clear()
    monkeypatch.setattr(
        bot.db, "produits", lambda: [{"produit_id": 1, "produit": "Maïs"}]
    )
    monkeypatch.setattr(
        bot.db,
        "marches_menu",
        lambda pid: [{"marche_id": 7, "marche": "Marché de X", "ville": "COTONOU"}],
    )
    return c


def note(id_):
    return {"id": id_, "numero": "229", "texte": "", "choix": "", "audio": "ref"}


def test_note_vocale_repondue_en_texte_et_audio(vocal, monkeypatch):
    monkeypatch.setattr(
        bot.pipeline,
        "repondre",
        lambda audio: Reponse("Maïs : 461,98 FCFA/kg", b"OggS", Langue.YORUBA),
    )
    bot.traiter(note("1"))
    assert vocal.envois == [
        ("texte", "Maïs : 461,98 FCFA/kg"),
        ("audio", b"OggS"),
        ("menu", ["a:prix", "a:net"]),
    ]


def test_note_vocale_produit_compris_sans_ville(vocal, monkeypatch):
    def incomplete(audio):
        raise DemandeIncomplete(produit_id=1)

    monkeypatch.setattr(bot.pipeline, "repondre", incomplete)
    bot.traiter(note("1"))
    assert vocal.envois == [("menu", ["m:1:7"])]


def test_note_vocale_incomprise_menu_d_accueil(vocal, monkeypatch):
    def echec(audio):
        raise ErreurMoteur("langue non prise en charge")

    monkeypatch.setattr(bot.pipeline, "repondre", echec)
    bot.traiter(note("1"))
    assert vocal.envois == [("menu", ["a:prix", "a:net"])]


def test_note_vocale_moteur_eteint(vocal, monkeypatch):
    monkeypatch.setattr(bot, "MOTEUR_VOCAL", False)
    bot.traiter(note("1"))
    assert vocal.envois == [("menu", ["a:prix", "a:net"])]

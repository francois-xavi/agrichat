import hashlib
import hmac

from app import gowa, whatsapp


def evenement_gowa(**payload):
    base = {
        "id": "M1",
        "chat_id": "22997000000@s.whatsapp.net",
        "from": "22997000000@s.whatsapp.net",
        "is_from_me": False,
        "body": "Bonjour",
    }
    return {"event": "message", "payload": {**base, **payload}}


def test_gowa_message_prive_normalise():
    assert gowa.messages_entrants(evenement_gowa()) == [
        {
            "id": "M1",
            "numero": "22997000000@s.whatsapp.net",
            "choix": "",
            "texte": "Bonjour",
            "audio": None,
        }
    ]


def test_gowa_ignore_nos_messages_groupes_et_autres_evenements():
    assert gowa.messages_entrants(evenement_gowa(is_from_me=True)) == []
    assert gowa.messages_entrants(evenement_gowa(chat_id="1203@g.us")) == []
    assert gowa.messages_entrants({"event": "message.ack", "payload": {}}) == []


def test_gowa_signature(monkeypatch):
    monkeypatch.setattr(gowa, "GOWA_WEBHOOK_SECRET", "cle")
    corps = b'{"event":"message"}'
    bonne = "sha256=" + hmac.new(b"cle", corps, hashlib.sha256).hexdigest()
    assert gowa.signature_valide(corps, bonne)
    assert not gowa.signature_valide(corps, "sha256=faux")
    assert not gowa.signature_valide(corps, None)


def test_gowa_sans_secret_refuse_tout(monkeypatch):
    monkeypatch.setattr(gowa, "GOWA_WEBHOOK_SECRET", "")
    assert not gowa.signature_valide(b"{}", "sha256=")


def test_gowa_menu_numerote(monkeypatch):
    envois = []
    monkeypatch.setattr(
        gowa, "envoyer_texte", lambda numero, texte: envois.append(texte)
    )
    lignes = [
        {"id": "p:1", "titre": "Maïs"},
        {"id": "p:2", "titre": "Soja", "description": "Grain"},
    ]
    gowa.envoyer_menu("229", "Choisissez :", "Produits", "Produits", lignes)
    assert envois == [
        "Choisissez :\n\n1. Maïs\n2. Soja (Grain)\n\n" + gowa.gabarits.REPONDRE_NUMERO
    ]


def test_meta_normalise_liste_et_texte():
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "field": "messages",
                        "value": {
                            "messages": [
                                {
                                    "id": "w1",
                                    "from": "229",
                                    "interactive": {"list_reply": {"id": "p:1"}},
                                },
                                {"id": "w2", "from": "229", "text": {"body": "2"}},
                            ]
                        },
                    }
                ]
            }
        ]
    }
    messages = whatsapp.messages_entrants(payload)
    assert [m["choix"] for m in messages] == ["p:1", ""]
    assert [m["texte"] for m in messages] == ["", "2"]

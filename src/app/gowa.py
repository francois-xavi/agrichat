# Canal WhatsApp non officiel : GOWA (github.com/aldinokemal/go-whatsapp-web-multidevice).
# Pas de listes interactives : les menus sont envoyés en texte numéroté.

import hashlib
import hmac
import logging

import requests

from app import gabarits
from app.config import GOWA_BASIC_AUTH, GOWA_URL, GOWA_WEBHOOK_SECRET

log = logging.getLogger(__name__)

# Conversations individuelles uniquement : ni groupes, ni statuts, ni chaînes.
_DISCUSSIONS_PRIVEES = ("@s.whatsapp.net", "@lid")


def signature_valide(corps: bytes, entete: str | None) -> bool:
    if not GOWA_WEBHOOK_SECRET or not entete or not entete.startswith("sha256="):
        return False
    attendu = hmac.new(GOWA_WEBHOOK_SECRET.encode(), corps, hashlib.sha256).hexdigest()
    return hmac.compare_digest(attendu, entete.removeprefix("sha256="))


def _auth() -> tuple[str, str] | None:
    if not GOWA_BASIC_AUTH:
        return None
    utilisateur, _, mot_de_passe = GOWA_BASIC_AUTH.split(",")[0].partition(":")
    return utilisateur, mot_de_passe


def envoyer_texte(destinataire: str, texte: str) -> None:
    r = requests.post(
        f"{GOWA_URL}/send/message",
        json={"phone": destinataire, "message": texte},
        auth=_auth(),
        timeout=30,
    )
    if r.status_code >= 400:
        log.error("envoi GOWA refusé (%s) : %s", r.status_code, r.text)
    r.raise_for_status()


def envoyer_menu(
    destinataire: str, texte: str, bouton: str, titre_section: str, lignes: list[dict]
) -> None:
    options = [
        f"{i}. {l['titre']}"
        + (f" ({l['description']})" if l.get("description") else "")
        for i, l in enumerate(lignes, start=1)
    ]
    envoyer_texte(
        destinataire, "\n".join([texte, "", *options, "", gabarits.REPONDRE_NUMERO])
    )


def messages_entrants(evenement: dict) -> list[dict]:
    if evenement.get("event") != "message":
        return []
    p = evenement.get("payload") or {}
    discussion = p.get("chat_id", "")
    # is_from_me : nos propres réponses reviennent aussi par le webhook, il faut les ignorer.
    if p.get("is_from_me") or not discussion.endswith(_DISCUSSIONS_PRIVEES):
        return []
    return [
        {
            "id": p.get("id", ""),
            "numero": (p.get("from") or discussion).split(" in ")[0],
            "choix": "",
            "texte": p.get("body") or "",
            "audio": p.get("audio"),
        }
    ]

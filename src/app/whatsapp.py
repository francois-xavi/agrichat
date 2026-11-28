import hashlib
import hmac
import logging

import requests

from app.config import (
    GRAPH_API_VERSION,
    WHATSAPP_APP_SECRET,
    WHATSAPP_PHONE_NUMBER_ID,
    WHATSAPP_TOKEN,
)

log = logging.getLogger(__name__)

# Limites de WhatsApp pour les listes interactives.
MAX_LIGNES = 10
MAX_TITRE_LIGNE = 24
MAX_DESCRIPTION = 72
MAX_BOUTON = 20


def signature_valide(corps: bytes, entete: str | None) -> bool:
    if not WHATSAPP_APP_SECRET or not entete or not entete.startswith("sha256="):
        return False
    attendu = hmac.new(WHATSAPP_APP_SECRET.encode(), corps, hashlib.sha256).hexdigest()
    return hmac.compare_digest(attendu, entete.removeprefix("sha256="))


def _envoyer(payload: dict) -> None:
    url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    r = requests.post(
        url,
        json={"messaging_product": "whatsapp", **payload},
        headers={"Authorization": f"Bearer {WHATSAPP_TOKEN}"},
        timeout=15,
    )
    if r.status_code >= 400:
        log.error("envoi WhatsApp refusé (%s) : %s", r.status_code, r.text)
    r.raise_for_status()


def envoyer_texte(destinataire: str, texte: str) -> None:
    _envoyer({"to": destinataire, "type": "text", "text": {"body": texte}})


def envoyer_menu(
    destinataire: str, texte: str, bouton: str, titre_section: str, lignes: list[dict]
) -> None:
    rows = [
        {
            "id": l["id"],
            "title": l["titre"][:MAX_TITRE_LIGNE],
            **(
                {"description": l["description"][:MAX_DESCRIPTION]}
                if l.get("description")
                else {}
            ),
        }
        for l in lignes[:MAX_LIGNES]
    ]
    _envoyer(
        {
            "to": destinataire,
            "type": "interactive",
            "interactive": {
                "type": "list",
                "body": {"text": texte},
                "action": {
                    "button": bouton[:MAX_BOUTON],
                    "sections": [
                        {"title": titre_section[:MAX_TITRE_LIGNE], "rows": rows}
                    ],
                },
            },
        }
    )


def messages_entrants(payload: dict) -> list[dict]:
    return [
        {
            "id": m.get("id", ""),
            "numero": m["from"],
            "choix": m.get("interactive", {}).get("list_reply", {}).get("id", ""),
            "texte": m.get("text", {}).get("body", ""),
            "audio": m.get("audio", {}).get("id"),
        }
        for entry in payload.get("entry", [])
        for change in entry.get("changes", [])
        if change.get("field") == "messages"
        for m in change.get("value", {}).get("messages", [])
    ]

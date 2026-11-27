"""Canal WhatsApp officiel via Twilio (sandbox pour les tests, numéro Meta en production).

Les menus partent en texte numéroté, comme avec GOWA. Les réponses audio sont
publiées sur /medias/<clé> et Twilio vient les télécharger.
"""

import base64
import hashlib
import hmac
import logging

import requests

from app import gabarits, medias
from app.config import (
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_WHATSAPP_FROM,
    URL_PUBLIQUE,
)
from app.moteur.modeles import ErreurMoteur

log = logging.getLogger(__name__)

_API = "https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
# Limite de Twilio pour le corps d'un message WhatsApp.
_TAILLE_MAX = 1600
_DELAI_S = 30
CHEMIN_WEBHOOK = "/webhook/twilio"


def _auth() -> tuple[str, str]:
    """Identifiants du compte Twilio (authentification HTTP basique)."""
    return TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN


def signature_valide(parametres: dict[str, str], entete: str | None) -> bool:
    """Vérifie X-Twilio-Signature : HMAC-SHA1 de l'URL suivie des paramètres triés."""
    if not TWILIO_AUTH_TOKEN or not URL_PUBLIQUE or not entete:
        return False
    donnees = URL_PUBLIQUE + CHEMIN_WEBHOOK
    donnees += "".join(cle + parametres[cle] for cle in sorted(parametres))
    empreinte = hmac.new(
        TWILIO_AUTH_TOKEN.encode(), donnees.encode(), hashlib.sha1
    ).digest()
    return hmac.compare_digest(base64.b64encode(empreinte).decode(), entete)


def _envoyer(destinataire: str, corps: dict[str, str]) -> None:
    """Envoie un message par l'API REST de Twilio."""
    r = requests.post(
        _API.format(sid=TWILIO_ACCOUNT_SID),
        data={"From": TWILIO_WHATSAPP_FROM, "To": destinataire, **corps},
        auth=_auth(),
        timeout=_DELAI_S,
    )
    if r.status_code >= 400:
        log.error("envoi Twilio refusé (%s) : %s", r.status_code, r.text[:300])
    r.raise_for_status()


def envoyer_texte(destinataire: str, texte: str) -> None:
    """Envoie un message texte (tronqué à la limite de Twilio)."""
    _envoyer(destinataire, {"Body": texte[:_TAILLE_MAX]})


def envoyer_menu(
    destinataire: str, texte: str, bouton: str, titre_section: str, lignes: list[dict]
) -> None:
    """Envoie un menu en texte numéroté."""
    options = [
        f"{i}. {l['titre']}"
        + (f" ({l['description']})" if l.get("description") else "")
        for i, l in enumerate(lignes, start=1)
    ]
    envoyer_texte(
        destinataire, "\n".join([texte, "", *options, "", gabarits.REPONDRE_NUMERO])
    )


def envoyer_audio(destinataire: str, ogg: bytes) -> None:
    """Publie l'audio sur notre API et demande à Twilio de l'envoyer."""
    if not URL_PUBLIQUE:
        raise ErreurMoteur("URL_PUBLIQUE manquante : audio impossible à publier")
    cle = medias.deposer(ogg)
    _envoyer(destinataire, {"MediaUrl": f"{URL_PUBLIQUE}/medias/{cle}.ogg"})


def telecharger_audio(url: str) -> bytes:
    """Télécharge la note vocale reçue (URL Twilio protégée par les identifiants)."""
    try:
        r = requests.get(url, auth=_auth(), timeout=_DELAI_S)
        r.raise_for_status()
    except requests.RequestException as e:
        raise ErreurMoteur("note vocale Twilio impossible à télécharger") from e
    return bytes(r.content)


def messages_entrants(parametres: dict[str, str]) -> list[dict]:
    """Transforme le formulaire envoyé par Twilio en message du bot."""
    expediteur = parametres.get("From", "")
    if not expediteur.startswith("whatsapp:") or not parametres.get("MessageSid"):
        return []
    audio = None
    if parametres.get("MediaContentType0", "").startswith("audio/"):
        audio = parametres.get("MediaUrl0")
    return [
        {
            "id": parametres["MessageSid"],
            "numero": expediteur,
            "choix": "",
            "texte": parametres.get("Body", ""),
            "audio": audio,
        }
    ]

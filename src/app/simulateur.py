"""Canal simulé : la conversation WhatsApp rejouée dans une page web (démo sans numéro).

Le message passe par exactement le même bot (menus, prix, moteur vocal) ; seules
l'arrivée et l'envoi changent : les réponses sont collectées puis renvoyées à la page.
"""

import base64
import binascii
import uuid

from app import bot, gabarits, medias
from app.moteur import audio
from app.moteur.modeles import ErreurMoteur

# Note vocale de quelques secondes : largement sous cette limite.
TAILLE_MAX_AUDIO = 5_000_000


class Conversation:
    """Canal qui garde les réponses du bot au lieu de les envoyer sur WhatsApp."""

    def __init__(self) -> None:
        self.reponses: list[dict[str, str]] = []

    def envoyer_texte(self, numero: str, texte: str) -> None:
        self.reponses.append({"type": "texte", "texte": texte})

    def envoyer_menu(
        self,
        numero: str,
        texte: str,
        bouton: str,
        titre_section: str,
        lignes: list[dict],
    ) -> None:
        self.envoyer_texte(numero, gabarits.menu_numerote(texte, lignes))

    def envoyer_audio(self, numero: str, ogg: bytes) -> None:
        self.reponses.append(
            {"type": "audio", "url": f"/medias/{medias.deposer(ogg)}.ogg"}
        )

    def telecharger_audio(self, cle: str) -> bytes:
        contenu = medias.lire(cle)
        if contenu is None:
            raise ErreurMoteur("note vocale de démo expirée")
        return contenu


def lire_audio(base64_audio: str) -> bytes:
    """Décode la note envoyée par la page et la convertit en ogg/opus, comme WhatsApp."""
    try:
        brut = base64.b64decode(base64_audio, validate=True)
    except (binascii.Error, ValueError) as e:
        raise ValueError("audio illisible") from e
    if not brut or len(brut) > TAILLE_MAX_AUDIO:
        raise ValueError("audio vide ou trop long")
    try:
        return audio.vers_ogg(brut)
    except ErreurMoteur as e:
        raise ValueError("audio illisible") from e


def traiter(
    session: str, texte: str = "", base64_audio: str | None = None
) -> list[dict]:
    """Fait traiter un message par le bot et renvoie ses réponses (texte, menus, audio)."""
    conversation = Conversation()
    message = {
        "id": uuid.uuid4().hex,
        "numero": f"demo:{session}",
        "choix": "",
        "texte": texte,
        "audio": medias.deposer(lire_audio(base64_audio)) if base64_audio else None,
    }
    jeton = bot.canal_force.set(conversation)
    try:
        bot.traiter(message)
    finally:
        bot.canal_force.reset(jeton)
    return conversation.reponses

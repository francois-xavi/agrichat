"""Orchestre le moteur : note vocale -> langue -> demande -> prix de la base -> réponse écrite et parlée."""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from app import db, gabarits
from app.config import MARCHES_RETENUS
from app.moteur import audio, nlu, redaction, routeur, serveur_gpu, tts_francais
from app.moteur.modeles import DemandeIncomplete, ErreurMoteur, Langue, Reponse, Termes

log = logging.getLogger(__name__)

_FUSEAU_BENIN = timezone(timedelta(hours=1))


def _referentiel() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Produits de la base et marchés retenus pour la démo (un par ville)."""
    marches = [m for m in db.marches() if m["nom_normalise"] in MARCHES_RETENUS]
    return db.produits(), marches


def _comprendre(
    note: bytes, produits: list[dict[str, Any]], marches: list[dict[str, Any]]
) -> tuple[Langue, Termes]:
    """Langue de la note, puis produit et ville demandés (étapes 1 à 4)."""
    noms = [p["produit"] for p in produits]
    villes = nlu.descriptions_villes(marches)
    routage = routeur.router(audio.vers_mp3_16k(note), noms, villes)
    if routage.langue is Langue.YORUBA:
        texte = serveur_gpu.transcrire(note)
        return routage.langue, nlu.extraire(texte, noms, villes)
    return routage.langue, routage.termes


def _chercher_ligne(
    termes: Termes, produits: list[dict[str, Any]], marches: list[dict[str, Any]]
) -> dict[str, Any]:
    """Ligne de prix demandée (étape 5), ou DemandeIncomplete si l'on ne peut pas la désigner."""
    produit = nlu.trouver_produit(termes.produit, produits)
    if produit is None:
        raise DemandeIncomplete()
    marche = nlu.trouver_marche(termes.ville, marches)
    if marche is None:
        raise DemandeIncomplete(produit["produit_id"])
    lignes = db.prix(produit["produit_id"], marche["marche_id"])
    if not lignes:
        raise DemandeIncomplete(produit["produit_id"])
    return lignes[0]


def _voix(langue: Langue, ligne: dict[str, Any]) -> bytes | None:
    """Réponse parlée (étapes 6 à 8) ; None si elle échoue, le texte part alors seul."""
    try:
        if langue is Langue.YORUBA:
            return serveur_gpu.synthetiser(redaction.phrase_yoruba(ligne))
        return tts_francais.synthetiser(redaction.phrase_francais(ligne))
    except ErreurMoteur as e:
        log.warning("réponse envoyée sans audio : %s", e)
        return None


def repondre(note: bytes) -> Reponse:
    """Répond à une note vocale (ogg de WhatsApp).

    Le texte, avec produit, marché, ville et prix en chiffres, vient du gabarit
    existant et part toujours. Lève DemandeIncomplete ou ErreurMoteur quand la note
    n'est pas exploitable : l'appelant retombe alors sur le menu.
    """
    produits, marches = _referentiel()
    langue, termes = _comprendre(note, produits, marches)
    ligne = _chercher_ligne(termes, produits, marches)
    texte = gabarits.reponse_prix(ligne, datetime.now(_FUSEAU_BENIN).date())
    return Reponse(
        texte=f"{texte}\n\n{gabarits.NOUVELLE_RECHERCHE}",
        audio_ogg=_voix(langue, ligne),
        langue=langue,
    )

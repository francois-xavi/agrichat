"""Orchestre le moteur : demande (note vocale ou texte) -> prix de la base -> réponse écrite et parlée."""

import logging
from datetime import datetime, timedelta, timezone
from functools import partial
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
        return routage.langue, nlu.extraire(texte, noms, villes, Langue.YORUBA)
    return routage.langue, routage.termes


def _lignes_tous_marches(produit_id: int) -> list[dict[str, Any]]:
    """Dernier prix du produit dans chaque marché retenu, dans l'ordre des villes de référence."""
    ordre = [m["marche_id"] for m in db.marches_menu(produit_id)]
    par_marche = {ligne["marche_id"]: ligne for ligne in db.prix(produit_id)}
    return [par_marche[i] for i in ordre if i in par_marche]


def _chercher_lignes(
    termes: Termes, produits: list[dict[str, Any]], marches: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], str | None]:
    """Lignes de prix demandées (étape 5) et la ville citée mais sans prix, s'il y en a une.

    Marché désigné et connu : une seule ligne. Sinon (ville absente, inconnue ou sans
    prix) : le prix du produit dans chaque marché retenu. Lève DemandeIncomplete si le
    produit est inconnu, ou s'il n'a de prix nulle part.
    """
    produit = nlu.trouver_produit(termes.produit, produits)
    if produit is None:
        raise DemandeIncomplete()
    marche = nlu.trouver_marche(termes.ville, marches)
    if marche is not None:
        lignes = db.prix(produit["produit_id"], marche["marche_id"])
        if lignes:
            return lignes[:1], None
    lignes = _lignes_tous_marches(produit["produit_id"])
    if not lignes:
        raise DemandeIncomplete(produit["produit_id"])
    return lignes, termes.ville


def _voix(langue: Langue, lignes: list[dict[str, Any]], direct: bool) -> bytes | None:
    """Réponse parlée (étapes 6 à 8) ; None si elle échoue, le texte est alors déjà parti seul.

    ``direct`` : un seul marché, celui qui était demandé ; sinon la liste des marchés est lue.
    """
    try:
        if langue is Langue.YORUBA:
            phrase = (
                redaction.phrase_yoruba(lignes[0])
                if direct
                else redaction.phrase_yoruba_marches(lignes)
            )
            return serveur_gpu.synthetiser(phrase)
        phrase = (
            redaction.phrase_francais(lignes[0])
            if direct
            else redaction.phrase_francais_marches(lignes)
        )
        return tts_francais.synthetiser(phrase)
    except ErreurMoteur as e:
        log.warning("réponse envoyée sans audio : %s", e)
        return None


def _construire(
    langue: Langue,
    termes: Termes,
    produits: list[dict[str, Any]],
    marches: list[dict[str, Any]],
    avec_voix: bool,
) -> Reponse:
    """Réponse à une demande comprise : texte du gabarit tout de suite, voix à fabriquer ensuite."""
    lignes, ville_absente = _chercher_lignes(termes, produits, marches)
    aujourd_hui = datetime.now(_FUSEAU_BENIN).date()
    direct = len(lignes) == 1 and ville_absente is None
    if direct:
        texte = gabarits.reponse_prix(lignes[0], aujourd_hui)
    else:
        texte = gabarits.reponse_prix_marches(lignes, aujourd_hui, ville_absente)
    return Reponse(
        texte=f"{texte}\n\n{gabarits.NOUVELLE_RECHERCHE}",
        audio_ogg=None,
        langue=langue,
        voix=partial(_voix, langue, lignes, direct) if avec_voix else None,
    )


def repondre(note: bytes) -> Reponse:
    """Répond à une note vocale (ogg de WhatsApp), en texte et à l'oral.

    Le texte, avec produit, marché, ville et prix en chiffres, vient du gabarit
    existant et part toujours, avant l'audio (``Reponse.audio()``, plus long à produire). Lève DemandeIncomplete ou ErreurMoteur quand la note
    n'est pas exploitable : l'appelant retombe alors sur le menu.
    """
    produits, marches = _referentiel()
    langue, termes = _comprendre(note, produits, marches)
    return _construire(langue, termes, produits, marches, avec_voix=True)


def repondre_texte(texte: str) -> Reponse:
    """Répond à un message écrit en français : même compréhension, réponse écrite seulement."""
    if not texte.strip():
        raise DemandeIncomplete()
    produits, marches = _referentiel()
    termes = nlu.extraire(
        texte,
        [p["produit"] for p in produits],
        nlu.descriptions_villes(marches),
        Langue.FRANCAIS,
    )
    return _construire(Langue.FRANCAIS, termes, produits, marches, avec_voix=False)

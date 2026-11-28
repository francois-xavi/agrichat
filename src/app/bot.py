import logging
from collections import OrderedDict
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone

from app import db, gabarits, gowa, twilio_wa, whatsapp
from app.config import MOTEUR_VOCAL, WHATSAPP_FOURNISSEUR
from app.moteur import pipeline
from app.moteur.modeles import DemandeIncomplete, ErreurMoteur

log = logging.getLogger(__name__)

BENIN = timezone(timedelta(hours=1))
canal = {"gowa": gowa, "twilio": twilio_wa}.get(WHATSAPP_FOURNISSEUR, whatsapp)
# Canal imposé le temps d'un message (simulateur de démo) ; sinon le canal configuré.
canal_force: ContextVar = ContextVar("canal_force", default=None)


def _canal():
    return canal_force.get() or canal


_MAX_MEMOIRE = 1000
# Les webhooks peuvent livrer le même message plusieurs fois : on ignore les identifiants déjà traités.
_deja_traites: OrderedDict[str, None] = OrderedDict()
# Dernier menu envoyé à chaque numéro, pour comprendre une réponse « 2 ».
# En mémoire : un redémarrage ramène simplement l'utilisateur au menu produits.
_menus: OrderedDict[str, list[str]] = OrderedDict()


def _retenir(memoire: OrderedDict, cle: str, valeur) -> None:
    memoire[cle] = valeur
    memoire.move_to_end(cle)
    if len(memoire) > _MAX_MEMOIRE:
        memoire.popitem(last=False)


def _nouveau(message_id: str) -> bool:
    if message_id in _deja_traites:
        return False
    _retenir(_deja_traites, message_id, None)
    return True


def _envoyer_menu(numero: str, texte: str, bouton: str, lignes: list[dict]) -> None:
    _canal().envoyer_menu(numero, texte, bouton, bouton, lignes)
    _retenir(_menus, numero, [l["id"] for l in lignes])


def envoyer_menu_produits(numero: str) -> None:
    liste = db.produits()
    if not liste:
        _canal().envoyer_texte(numero, gabarits.AUCUN_PRODUIT)
        return
    _envoyer_menu(
        numero,
        gabarits.ACCUEIL,
        "Produits",
        [{"id": f"p:{p['produit_id']}", "titre": p["produit"]} for p in liste],
    )


def envoyer_menu_marches(numero: str, produit_id: int) -> None:
    marches = db.marches_menu(produit_id)
    produit = next(
        (p["produit"] for p in db.produits() if p["produit_id"] == produit_id), None
    )
    if produit is None:
        envoyer_menu_produits(numero)
        return
    if not marches:
        _canal().envoyer_texte(numero, gabarits.AUCUN_MARCHE.format(produit=produit))
        envoyer_menu_produits(numero)
        return
    # Un marché par ville : l'utilisateur choisit sa ville, le marché est précisé à côté.
    _envoyer_menu(
        numero,
        gabarits.CHOIX_MARCHE.format(produit=produit),
        "Villes",
        [
            {
                "id": f"m:{produit_id}:{m['marche_id']}",
                "titre": (m["ville"] or m["marche"]).title(),
                "description": m["marche"],
            }
            for m in marches
        ],
    )


def envoyer_prix(numero: str, produit_id: int, marche_id: int) -> None:
    lignes = db.prix(produit_id, marche_id)
    if not lignes:
        envoyer_menu_produits(numero)
        return
    texte = gabarits.reponse_prix(lignes[0], datetime.now(BENIN).date())
    _menus.pop(numero, None)
    _canal().envoyer_texte(numero, f"{texte}\n\n{gabarits.NOUVELLE_RECHERCHE}")


def _choix(message: dict) -> str:
    if message.get("choix"):
        return message["choix"]
    reponse = (message.get("texte") or "").strip().rstrip(".)")
    options = _menus.get(message["numero"], [])
    if reponse.isdigit() and 1 <= int(reponse) <= len(options):
        return options[int(reponse) - 1]
    return ""


def repondre_note_vocale(numero: str, reference: str) -> None:
    """Note vocale : moteur IA (langue, produit, ville), sinon retour au menu."""
    try:
        reponse = pipeline.repondre(_canal().telecharger_audio(reference))
    except DemandeIncomplete as e:
        if e.produit_id is not None:
            envoyer_menu_marches(numero, e.produit_id)
        else:
            envoyer_menu_produits(numero)
        return
    except ErreurMoteur as e:
        log.warning("note vocale non traitée : %s", e)
        envoyer_menu_produits(numero)
        return
    _menus.pop(numero, None)
    # Le texte (avec les chiffres) part toujours ; l'audio en plus quand il existe.
    _canal().envoyer_texte(numero, reponse.texte)
    if reponse.audio_ogg:
        try:
            _canal().envoyer_audio(numero, reponse.audio_ogg)
        except Exception:
            log.exception("réponse audio non envoyée")


def traiter(message: dict) -> None:
    if not _nouveau(message["id"]):
        return
    numero = message["numero"]
    try:
        if message.get("audio") and MOTEUR_VOCAL and hasattr(_canal(), "envoyer_audio"):
            repondre_note_vocale(numero, message["audio"])
            return
        match _choix(message).split(":"):
            case ["p", produit_id]:
                envoyer_menu_marches(numero, int(produit_id))
            case ["m", produit_id, marche_id]:
                envoyer_prix(numero, int(produit_id), int(marche_id))
            case _:
                # Texte libre, note vocale ou numéro hors menu : on propose le menu (secours prévu par le DAT).
                envoyer_menu_produits(numero)
    except Exception:
        log.exception("échec du traitement du message %s", message["id"])

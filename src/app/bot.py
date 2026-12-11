import logging
from collections import OrderedDict
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone

from app import db, gabarits, gowa, twilio_wa, whatsapp
from app.config import MOTEUR_VOCAL, WHATSAPP_FOURNISSEUR
from app.moteur import pipeline
from app.moteur.modeles import (
    INTENTION_NET,
    DemandeIncomplete,
    ErreurMoteur,
    Langue,
    Reponse,
)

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


def envoyer_menu_accueil(numero: str, texte: str = gabarits.ACCUEIL) -> None:
    """Les deux choix de départ : voir un prix, ou calculer un revenu net."""
    _envoyer_menu(
        numero,
        texte,
        "Choisir",
        [
            {"id": "a:prix", "titre": gabarits.OPTION_PRIX},
            {"id": "a:net", "titre": gabarits.OPTION_NET},
        ],
    )


def envoyer_menu_produits(numero: str, net: bool = False) -> None:
    liste = db.produits()
    if not liste:
        _canal().envoyer_texte(numero, gabarits.AUCUN_PRODUIT)
        return
    _envoyer_menu(
        numero,
        gabarits.CHOIX_PRODUIT_NET if net else gabarits.CHOIX_PRODUIT_PRIX,
        "Produits",
        [
            {"id": f"{'np' if net else 'p'}:{p['produit_id']}", "titre": p["produit"]}
            for p in liste
        ],
    )


def envoyer_menu_marches(numero: str, produit_id: int, net: bool = False) -> None:
    marches = db.marches_menu(produit_id)
    produit = next(
        (p["produit"] for p in db.produits() if p["produit_id"] == produit_id), None
    )
    if produit is None:
        envoyer_menu_produits(numero, net)
        return
    if not marches:
        _canal().envoyer_texte(numero, gabarits.AUCUN_MARCHE.format(produit=produit))
        envoyer_menu_produits(numero, net)
        return
    # Un marché par ville : l'utilisateur choisit sa ville, le marché est précisé à côté.
    prefixe = "nm" if net else "m"
    lignes = [
        {
            "id": f"{prefixe}:{produit_id}:{m['marche_id']}",
            "titre": (m["ville"] or m["marche"]).title(),
            "description": m["marche"],
        }
        for m in marches
    ]
    if net:
        lignes.append(
            {
                "id": f"nm:{produit_id}:0",
                "titre": gabarits.OPTION_TOUS_MARCHES,
                "description": gabarits.DESCRIPTION_TOUS_MARCHES,
            }
        )
    modele = gabarits.CHOIX_MARCHE_NET if net else gabarits.CHOIX_MARCHE
    _envoyer_menu(numero, modele.format(produit=produit), "Villes", lignes)


def _envoyer_reponse(numero: str, reponse: Reponse) -> None:
    """Texte d'abord (avec les chiffres, sans attendre l'audio), puis l'audio s'il y en a un, puis le menu."""
    _menus.pop(numero, None)
    _canal().envoyer_texte(numero, reponse.texte)
    try:
        audio = reponse.audio()
        if audio and hasattr(_canal(), "envoyer_audio"):
            _canal().envoyer_audio(numero, audio)
    except Exception:
        log.exception("réponse audio non envoyée")
    envoyer_menu_accueil(numero, gabarits.ACCUEIL_SUITE)


def envoyer_prix(numero: str, produit_id: int, marche_id: int) -> None:
    lignes = db.prix(produit_id, marche_id)
    if not lignes:
        envoyer_menu_accueil(numero)
        return
    texte = gabarits.reponse_prix(lignes[0], datetime.now(BENIN).date())
    _envoyer_reponse(numero, Reponse(texte, None, Langue.FRANCAIS))


def envoyer_net(numero: str, produit_id: int, marche_id: int) -> None:
    """Revenu net d'un produit dans un marché (``marche_id`` 0 : tous les marchés, pour comparer)."""
    try:
        reponse = pipeline.repondre_net(produit_id, marche_id or None)
    except DemandeIncomplete as e:
        _proposer_menu(numero, e.produit_id, e.intention)
        return
    except ErreurMoteur as e:
        log.warning("revenu net non calculé : %s", e)
        envoyer_menu_accueil(numero)
        return
    _envoyer_reponse(numero, reponse)


def _choix(message: dict) -> str:
    if message.get("choix"):
        return message["choix"]
    reponse = (message.get("texte") or "").strip().rstrip(".)")
    options = _menus.get(message["numero"], [])
    if reponse.isdigit() and 1 <= int(reponse) <= len(options):
        return options[int(reponse) - 1]
    return ""


def _proposer_menu(numero: str, produit_id: int | None, intention: str) -> None:
    """Menu des villes du produit compris ; sinon le menu qui correspond à ce qui a été compris.

    Produit connu : ses villes, pour un prix ou pour un revenu net. Produit inconnu mais
    revenu net voulu : les produits du net. Rien compris : le menu d'accueil.
    """
    net = intention == INTENTION_NET
    if produit_id is not None:
        envoyer_menu_marches(numero, produit_id, net)
    elif net:
        envoyer_menu_produits(numero, net=True)
    else:
        envoyer_menu_accueil(numero)


def repondre_note_vocale(numero: str, reference: str) -> None:
    """Note vocale : moteur IA (langue, produit, ville), sinon retour au menu."""
    try:
        reponse = pipeline.repondre(_canal().telecharger_audio(reference))
    except DemandeIncomplete as e:
        _proposer_menu(numero, e.produit_id, e.intention)
        return
    except ErreurMoteur as e:
        log.warning("note vocale non traitée : %s", e)
        envoyer_menu_accueil(numero)
        return
    _envoyer_reponse(numero, reponse)


def repondre_message_ecrit(numero: str, texte: str) -> None:
    """Message écrit en français : moteur IA (produit, ville, prix ou revenu net), sinon menu.

    Sans ville, la réponse donne le prix, ou le revenu net, dans chaque marché de référence.
    """
    try:
        reponse = pipeline.repondre_texte(texte)
    except DemandeIncomplete as e:
        _proposer_menu(numero, e.produit_id, e.intention)
        return
    except ErreurMoteur as e:
        log.warning("message écrit non traité : %s", e)
        envoyer_menu_accueil(numero)
        return
    _envoyer_reponse(numero, reponse)


def _question_libre(message: dict) -> bool:
    """Texte qui n'est pas un numéro : une vraie question, à comprendre par le moteur."""
    texte = (message.get("texte") or "").strip()
    return bool(texte) and not texte.rstrip(".)").isdigit()


def _repondre_choix(numero: str, choix: str) -> None:
    """Réponse à un choix de menu (« a:net », « p:1 », « nm:1:7 »), sinon menu d'accueil."""
    match choix.split(":"):
        case ["a", "prix"]:
            envoyer_menu_produits(numero)
        case ["a", "net"]:
            envoyer_menu_produits(numero, net=True)
        case ["p", produit_id]:
            envoyer_menu_marches(numero, int(produit_id))
        case ["np", produit_id]:
            envoyer_menu_marches(numero, int(produit_id), net=True)
        case ["m", produit_id, marche_id]:
            envoyer_prix(numero, int(produit_id), int(marche_id))
        case ["nm", produit_id, marche_id]:
            envoyer_net(numero, int(produit_id), int(marche_id))
        case _:
            # Texte libre, note vocale ou numéro hors menu : on propose le menu d'accueil (secours prévu par le DAT).
            envoyer_menu_accueil(numero)


def _aiguiller(message: dict) -> None:
    """Note vocale ou question écrite -> moteur IA (s'il est activé) ; sinon choix de menu."""
    numero = message["numero"]
    if message.get("audio") and MOTEUR_VOCAL and hasattr(_canal(), "envoyer_audio"):
        repondre_note_vocale(numero, message["audio"])
        return
    choix = _choix(message)
    if not choix and MOTEUR_VOCAL and _question_libre(message):
        repondre_message_ecrit(numero, message["texte"])
        return
    _repondre_choix(numero, choix)


def traiter(message: dict) -> None:
    if not _nouveau(message["id"]):
        return
    try:
        _aiguiller(message)
    except Exception:
        log.exception("échec du traitement du message %s", message["id"])

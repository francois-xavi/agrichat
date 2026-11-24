import logging
from collections import OrderedDict
from datetime import datetime, timedelta, timezone

from app import db, gabarits, whatsapp

log = logging.getLogger(__name__)

BENIN = timezone(timedelta(hours=1))

# Meta peut renvoyer le même message plusieurs fois : on ignore les identifiants déjà traités.
_deja_traites: OrderedDict[str, None] = OrderedDict()
_MAX_MEMOIRE = 1000


def _nouveau(message_id: str) -> bool:
    if message_id in _deja_traites:
        return False
    _deja_traites[message_id] = None
    if len(_deja_traites) > _MAX_MEMOIRE:
        _deja_traites.popitem(last=False)
    return True


def envoyer_menu_produits(numero: str) -> None:
    liste = db.produits()
    if not liste:
        whatsapp.envoyer_texte(numero, gabarits.AUCUN_PRODUIT)
        return
    whatsapp.envoyer_liste(
        numero,
        gabarits.ACCUEIL,
        "Produits",
        "Produits",
        [{"id": f"p:{p['produit_id']}", "titre": p["produit"]} for p in liste],
    )


def envoyer_menu_marches(numero: str, produit_id: int) -> None:
    marches = db.marches_menu(produit_id)
    produit = next((p["produit"] for p in db.produits() if p["produit_id"] == produit_id), None)
    if not marches or produit is None:
        envoyer_menu_produits(numero)
        return
    whatsapp.envoyer_liste(
        numero,
        gabarits.CHOIX_MARCHE.format(produit=produit),
        "Marchés",
        "Marchés",
        [
            {
                "id": f"m:{produit_id}:{m['marche_id']}",
                "titre": m["marche"].removeprefix("Marché de ").strip(),
                "description": (m["ville"] or "").title(),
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
    whatsapp.envoyer_texte(numero, f"{texte}\n\n{gabarits.NOUVELLE_RECHERCHE}")


def traiter(message: dict) -> None:
    if not _nouveau(message.get("id", "")):
        return
    numero = message["from"]
    choix = message.get("interactive", {}).get("list_reply", {}).get("id", "")
    try:
        match choix.split(":"):
            case ["p", produit_id]:
                envoyer_menu_marches(numero, int(produit_id))
            case ["m", produit_id, marche_id]:
                envoyer_prix(numero, int(produit_id), int(marche_id))
            case _:
                # Texte, note vocale ou autre : on propose le menu (secours prévu par le DAT).
                envoyer_menu_produits(numero)
    except Exception:
        log.exception("échec du traitement du message %s", message.get("id"))

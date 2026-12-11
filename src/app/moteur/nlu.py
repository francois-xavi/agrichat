"""Détection du produit et de la ville demandés, et rapprochement avec la base (étape 4)."""

import difflib
import re
from collections.abc import Iterable, Sequence
from decimal import Decimal
from typing import Any

from app.moteur import llm, prompts
from app.moteur.modeles import INTENTION_NET, INTENTION_PRIX, Langue, Termes
from app.moteur.referentiel import NOMS_PRODUITS_YORUBA
from app.revenu_net import KG_PAR_SAC, QUANTITE_MAX_KG, QUANTITE_MIN_KG
from app.texte import normaliser

_SEUIL_RESSEMBLANCE = 0.8
_ABSENT = {"", "null", "none", "aucun", "n/a"}


def nettoyer_terme(valeur: object) -> str | None:
    """Garde un nom exploitable ; null, vide ou valeur non textuelle deviennent None."""
    if not isinstance(valeur, str):
        return None
    propre = valeur.strip()
    return None if propre.lower() in _ABSENT else propre


_QUANTITE = re.compile(
    r"(\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+(?:[.,]\d+)?)\s*"
    r"(kilogrammes?|kilos?|kgs?|tonnes?|sacs?)\b",
    re.IGNORECASE,
)


def quantite_kg(texte: object) -> int | None:
    """Quantité en kilos citée dans un texte (« 300 kg », « 2 sacs », « 1,5 tonne »), ou None.

    Un sac vaut 100 kg. Une quantité absente, ou hors des limites d'une vente, donne None.
    """
    if not isinstance(texte, str):
        return None
    trouve = _QUANTITE.search(texte)
    if trouve is None:
        return None
    nombre = Decimal(re.sub(r"[ \u00a0\u202f]", "", trouve.group(1)).replace(",", "."))
    unite = trouve.group(2).lower()
    facteur = (
        1000 if unite.startswith("t") else KG_PAR_SAC if unite.startswith("s") else 1
    )
    kilos = int(nombre * facteur)
    return kilos if QUANTITE_MIN_KG <= kilos <= QUANTITE_MAX_KG else None


def rapprocher(nom: str | None, candidats: Sequence[str]) -> str | None:
    """Renvoie le candidat qui correspond à ``nom`` : nom entier, premier mot ou faute légère."""
    cible = normaliser(nom or "")
    if not cible:
        return None
    # « Maïs Grain Sec » se retrouve aussi par son premier mot : « mais », « maïs », « mai »...
    cles: dict[str, str] = {}
    for candidat in candidats:
        n = normaliser(candidat)
        cles.setdefault(n, candidat)
        cles.setdefault(n.split(" ")[0], candidat)
    if cible in cles:
        return cles[cible]
    proches = difflib.get_close_matches(
        cible, list(cles), n=1, cutoff=_SEUIL_RESSEMBLANCE
    )
    return cles[proches[0]] if proches else None


def marche_court(marche: str) -> str:
    """« Marché de Dantokpa » -> « Dantokpa »."""
    return re.sub(
        r"^march[ée]\s+(de\s+|du\s+|d')", "", marche.strip(), flags=re.IGNORECASE
    )


def descriptions_villes(marches: list[dict[str, Any]]) -> list[str]:
    """Lignes présentées au modèle : « Cotonou (marché de Dantokpa) »."""
    return [
        f"{(m['ville'] or m['marche']).title()} (marché de {marche_court(m['marche'])})"
        for m in marches
    ]


def trouver_produit(
    nom: str | None, produits: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """Produit de la base qui correspond au nom compris, ou None."""
    choisi = rapprocher(nom, [p["produit"] for p in produits])
    return next((p for p in produits if p["produit"] == choisi), None)


def trouver_marche(
    nom: str | None, marches: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """Marché dont la ville ou le nom correspond au nom compris, ou None."""
    par_alias: dict[str, dict[str, Any]] = {}
    for m in marches:
        for alias in (m["ville"], marche_court(m["marche"]), m["marche"]):
            if alias:
                par_alias.setdefault(alias, m)
    choisi = rapprocher(nom, list(par_alias))
    return par_alias.get(choisi) if choisi else None


_MAX_MOTS_COLLES = 3  # une transcription peut couper un mot : « ẹ wà », « ẹ̀wà so ya »
_MIN_LETTRES_TOLERANCE = 5  # sous 5 lettres, une faute change de mot (« ẹ̀wà » / « ẹ̀bà ») : pas de tolérance


def _fenetre(mots: list[str], nom: str) -> tuple[int, int] | None:
    """Première suite de mots du texte qui s'écrit comme ``nom`` (espaces ignorés).

    Une faute de frappe est tolérée pour les noms d'au moins 5 lettres. Renvoie la
    position (début, fin) de la suite, ou None.
    """
    cible = nom.replace(" ", "")
    for taille in range(1, _MAX_MOTS_COLLES + 1):
        for debut in range(len(mots) - taille + 1):
            candidat = "".join(mots[debut : debut + taille])
            exact = candidat == cible
            proche = (
                len(cible) >= _MIN_LETTRES_TOLERANCE
                and difflib.SequenceMatcher(None, candidat, cible).ratio()
                >= _SEUIL_RESSEMBLANCE
            )
            if exact or proche:
                return debut, debut + taille
    return None


def contient_nom(texte: str, nom: str, tous_les_noms: Iterable[str]) -> bool:
    """Le mot ``nom`` figure dans ``texte``, même coupé en deux ou avec une faute légère.

    Les noms plus longs qui contiennent ``nom`` sont d'abord retirés du texte :
    « Ẹ̀wà » (niébé) ne doit pas être reconnu dans « Ẹ̀wà soya » (soja), même écrit
    « ẹ̀wà so ya ».
    """
    cible = normaliser(nom)
    if not cible:
        return False
    mots = normaliser(texte).split()
    for autre in sorted({normaliser(a) for a in tous_les_noms}, key=len, reverse=True):
        if len(autre) > len(cible) and f" {cible} " in f" {autre} ":
            while (place := _fenetre(mots, autre)) is not None:
                del mots[place[0] : place[1]]
    return _fenetre(mots, cible) is not None


def produit_par_mot_yoruba(texte: str, produits: Sequence[str]) -> str | None:
    """Produit dont le nom yoruba validé figure dans le texte, s'il y en a un seul."""
    noms = {p: NOMS_PRODUITS_YORUBA[p] for p in produits if p in NOMS_PRODUITS_YORUBA}
    trouves = [p for p, n in noms.items() if contient_nom(texte, n, noms.values())]
    return trouves[0] if len(trouves) == 1 else None


def intention_de(donnees: dict[str, Any]) -> str:
    """Intention relevée par le modèle : revenu net si elle est dite, prix dans tous les autres cas."""
    voulu = str(donnees.get("intention", "")).strip().lower()
    return INTENTION_NET if voulu == INTENTION_NET else INTENTION_PRIX


def extraire(
    texte: str,
    produits: list[str],
    villes: list[str],
    langue: Langue = Langue.YORUBA,
) -> Termes:
    """Relève produit et ville dans une demande écrite (transcription yoruba ou message français).

    Un nom de produit yoruba validé trouvé dans le texte l'emporte sur le modèle.
    """
    donnees = llm.interroger_json(
        [
            {"role": "system", "content": prompts.nlu(produits, villes, langue)},
            {"role": "user", "content": f"<<<\n{texte}\n>>>"},
        ]
    )
    produit = produit_par_mot_yoruba(texte, produits)
    if langue is Langue.YORUBA:
        return Termes(
            produit=produit or nettoyer_terme(donnees.get("produit")),
            ville=nettoyer_terme(donnees.get("ville")),
        )
    return Termes(
        produit=produit or nettoyer_terme(donnees.get("produit")),
        ville=nettoyer_terme(donnees.get("ville")),
        intention=intention_de(donnees),
        quantite_kg=quantite_kg(texte) or quantite_kg(donnees.get("quantite")),
    )

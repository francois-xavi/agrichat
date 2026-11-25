import re
import time
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

import requests

from collector.config import MAX_PAGES, PAUSE_ENTRE_APPELS_S, SIM_BASE_URL

session = requests.Session()
session.headers.update(
    {"Accept": "application/json", "User-Agent": "agri-prix-collecte/1.0"}
)


def normaliser(nom: str) -> str:
    nom = unicodedata.normalize("NFD", nom.strip())
    nom = "".join(c for c in nom if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", nom).upper()


@dataclass
class Observation:
    rang_carte: int
    marche: str
    prix: Decimal


@dataclass
class ResultatProduit:
    nom: str
    sim_id: int
    pages: list[dict]
    observations: list[Observation]


class ErreurSim(Exception):
    pass


def _get(chemin: str, params: dict | None = None) -> dict:
    for essai in range(3):
        try:
            r = session.get(f"{SIM_BASE_URL}/{chemin}", params=params, timeout=30)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            if essai == 2:
                raise ErreurSim(f"{chemin} {params}: {e}") from e
            time.sleep(5 * (essai + 1))


def villes_et_marches() -> dict[str, list[str]]:
    data = _get("city-markets")
    return {
        ville["name"].strip(): [m.strip() for m in ville["market"]]
        for ville in data["cities_markets"].values()
    }


def _sim_id(carte: dict) -> int:
    return int(carte["product"]["image"].rstrip("/").rsplit("/", 1)[-1])


def collecter_produit(nom: str) -> ResultatProduit:
    pages, cartes = [], []
    for page in range(1, MAX_PAGES + 1):
        data = _get(
            "markets-products", {"search": nom, "city": "", "market": "", "page": page}
        )
        if "data" not in data:
            # last_page annonce parfois une page de plus que ce qui existe.
            if page == 1:
                raise ErreurSim(f"aucun résultat pour {nom!r} : {data.get('message')}")
            break
        pages.append(data)
        cartes.extend(data["data"])
        if page >= data["pagination"]["last_page"]:
            break
        time.sleep(PAUSE_ENTRE_APPELS_S)

    cartes = [c for c in cartes if c["product"]["name"].strip() == nom]
    if not cartes:
        raise ErreurSim(f"aucune carte avec le nom exact {nom!r}")

    ids = {_sim_id(c) for c in cartes}
    if len(ids) != 1:
        raise ErreurSim(f"{nom!r} renvoie plusieurs identifiants SIM : {sorted(ids)}")

    observations = []
    for rang, carte in enumerate(cartes):
        for m in carte["markets"]:
            try:
                prix = Decimal(str(m["price"]))
            except (InvalidOperation, KeyError, TypeError):
                continue
            if prix > 0 and m.get("name", "").strip():
                observations.append(Observation(rang, m["name"].strip(), prix))

    if not observations:
        raise ErreurSim(f"aucun prix valide pour {nom!r}")
    return ResultatProduit(nom, ids.pop(), pages, observations)

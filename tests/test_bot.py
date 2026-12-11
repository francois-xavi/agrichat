from datetime import date
from decimal import Decimal

import pytest

from app import bot


class CanalFactice:
    def __init__(self):
        self.envois = []

    def envoyer_texte(self, numero, texte):
        self.envois.append(("texte", texte))

    def envoyer_menu(self, numero, texte, bouton, titre_section, lignes):
        self.envois.append(("menu", [l["id"] for l in lignes]))


@pytest.fixture
def canal(monkeypatch):
    c = CanalFactice()
    monkeypatch.setattr(bot, "canal", c)
    bot._deja_traites.clear()
    bot._menus.clear()
    monkeypatch.setattr(
        bot.db,
        "produits",
        lambda: [
            {"produit_id": 1, "produit": "Maïs"},
            {"produit_id": 2, "produit": "Soja"},
        ],
    )
    monkeypatch.setattr(
        bot.db,
        "marches_menu",
        lambda pid: [
            {"marche_id": 7, "marche": "Marché de DANTOKPA", "ville": "COTONOU"}
        ],
    )
    monkeypatch.setattr(
        bot.db,
        "prix",
        lambda pid, mid: [
            {
                "produit": "Maïs",
                "marche": "Marché de DANTOKPA",
                "ville": "COTONOU",
                "prix_reference": Decimal("461.98"),
                "prix_min": Decimal("461.98"),
                "prix_max": Decimal("461.98"),
                "nb_observations": 1,
                "unite": "FCFA/kg",
                "source": "SIM",
                "collecte_le": date(2026, 11, 25),
            }
        ],
    )
    return c


def message(id_, texte="", choix=""):
    return {"id": id_, "numero": "229", "texte": texte, "choix": choix, "audio": None}


def test_conversation_numerotee(canal):
    bot.traiter(message("1", "Bonjour"))
    bot.traiter(message("2", "1"))
    bot.traiter(message("3", "1"))
    bot.traiter(message("4", "1."))
    assert canal.envois[0] == ("menu", ["a:prix", "a:net"])
    assert canal.envois[1] == ("menu", ["p:1", "p:2"])
    assert canal.envois[2] == ("menu", ["m:1:7"])
    assert canal.envois[3][0] == "texte"
    assert "461,98 FCFA/kg" in canal.envois[3][1]
    assert canal.envois[4] == ("menu", ["a:prix", "a:net"])


def test_choix_de_liste_meta(canal):
    bot.traiter(message("1", choix="m:1:7"))
    assert "461,98" in canal.envois[0][1]


def test_numero_hors_menu_et_doublon(canal):
    bot.traiter(message("1", "Bonjour"))
    bot.traiter(message("2", "9"))
    bot.traiter(message("2", "9"))
    assert canal.envois == [("menu", ["a:prix", "a:net"])] * 2


def test_apres_un_prix_le_menu_d_accueil_revient(canal):
    bot.traiter(message("1", choix="m:1:7"))
    assert canal.envois[-1] == ("menu", ["a:prix", "a:net"])
    bot.traiter(message("2", "1"))
    assert canal.envois[-1] == ("menu", ["p:1", "p:2"])


def test_produit_sans_ville_retenue(canal, monkeypatch):
    monkeypatch.setattr(bot.db, "marches_menu", lambda pid: [])
    bot.traiter(message("1", choix="p:2"))
    assert canal.envois[0] == (
        "texte",
        bot.gabarits.AUCUN_MARCHE.format(produit="Soja"),
    )
    assert canal.envois[1] == ("menu", ["p:1", "p:2"])


def test_menu_limite_aux_marches_retenus_dans_l_ordre(monkeypatch):
    marches = [
        {"marche_id": 1, "nom_normalise": "MARCHE DE N'DALI"},
        {"marche_id": 2, "nom_normalise": "MARCHE DE SAVALOU"},
        {"marche_id": 3, "nom_normalise": "MARCHE DE DANTOKPA"},
    ]
    monkeypatch.setattr(bot.db, "marches", lambda pid: marches)
    assert [m["marche_id"] for m in bot.db.marches_menu(1)] == [3, 1]


def test_erreur_de_base_ne_fait_pas_planter(canal, monkeypatch):
    def panne():
        raise RuntimeError("base indisponible")

    monkeypatch.setattr(bot.db, "produits", panne)
    bot.traiter(message("1", choix="a:prix"))
    assert canal.envois == []

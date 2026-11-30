import pytest

from app import bot
from app.moteur.modeles import DemandeIncomplete, ErreurMoteur, Langue, Reponse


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
    monkeypatch.setattr(bot, "MOTEUR_VOCAL", True)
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
        lambda pid: [{"marche_id": 7, "marche": "Marché de X", "ville": "COTONOU"}],
    )
    return c


def ecrit(id_, texte):
    return {"id": id_, "numero": "229", "texte": texte, "choix": "", "audio": None}


@pytest.fixture
def moteur(monkeypatch):
    """Le moteur reçoit les messages écrits ; ``recus`` les garde, ``reponse`` est modifiable."""
    etat = {
        "recus": [],
        "reponse": Reponse("Maïs : 125 FCFA/kg", None, Langue.FRANCAIS),
    }

    def faux(texte):
        etat["recus"].append(texte)
        if isinstance(etat["reponse"], Exception):
            raise etat["reponse"]
        return etat["reponse"]

    monkeypatch.setattr(bot.pipeline, "repondre_texte", faux)
    return etat


def test_question_ecrite_repondue_par_le_moteur_en_texte_seul(canal, moteur):
    bot.traiter(ecrit("1", "quel est le prix du maïs ?"))
    assert canal.envois == [("texte", "Maïs : 125 FCFA/kg")]
    assert moteur["recus"] == ["quel est le prix du maïs ?"]


def test_salutation_sans_demande_renvoie_le_menu_des_produits(canal, moteur):
    moteur["reponse"] = DemandeIncomplete()
    bot.traiter(ecrit("1", "bonjour"))
    assert canal.envois == [("menu", ["p:1", "p:2"])]


def test_produit_compris_mais_aucun_prix_propose_ses_villes(canal, moteur):
    moteur["reponse"] = DemandeIncomplete(produit_id=1)
    bot.traiter(ecrit("1", "prix du maïs"))
    assert canal.envois == [("menu", ["m:1:7"])]


def test_echec_du_moteur_renvoie_le_menu_des_produits(canal, moteur):
    moteur["reponse"] = ErreurMoteur("Gemini indisponible")
    bot.traiter(ecrit("1", "prix du maïs"))
    assert canal.envois == [("menu", ["p:1", "p:2"])]


def test_un_numero_du_menu_reste_un_choix_et_ne_sollicite_pas_le_moteur(canal, moteur):
    bot.traiter(ecrit("1", "bonjour"))  # sans réponse de moteur : menu
    canal.envois.clear()
    moteur["recus"].clear()
    bot._menus["229"] = ["p:1", "p:2"]
    bot.traiter(ecrit("2", "1"))
    assert canal.envois == [("menu", ["m:1:7"])]
    assert moteur["recus"] == []


@pytest.mark.parametrize("texte", ["7", "1.", "  ", ""])
def test_numero_hors_menu_ou_message_vide_va_au_menu_sans_moteur(canal, moteur, texte):
    bot.traiter(ecrit("1", texte))
    assert canal.envois == [("menu", ["p:1", "p:2"])]
    assert moteur["recus"] == []


def test_moteur_eteint_le_texte_libre_va_au_menu(canal, moteur, monkeypatch):
    monkeypatch.setattr(bot, "MOTEUR_VOCAL", False)
    bot.traiter(ecrit("1", "prix du maïs"))
    assert canal.envois == [("menu", ["p:1", "p:2"])]
    assert moteur["recus"] == []


def test_apres_la_reponse_le_menu_en_attente_est_oublie(canal, moteur):
    bot._menus["229"] = ["p:1", "p:2"]
    bot.traiter(ecrit("1", "prix du maïs"))
    assert "229" not in bot._menus

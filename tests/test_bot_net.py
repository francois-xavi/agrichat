from datetime import date
from decimal import Decimal

import pytest

from app import bot
from app.config import MARCHES_RETENUS
from app.moteur import pipeline
from app.moteur.modeles import Langue, Termes

MENU_ACCUEIL = ("menu", ["a:prix", "a:net"])


class Canal:
    def __init__(self):
        self.envois = []

    def envoyer_texte(self, numero, texte):
        self.envois.append(("texte", texte))

    def envoyer_menu(self, numero, texte, bouton, titre_section, lignes):
        self.envois.append(("menu", [l["id"] for l in lignes]))

    def envoyer_audio(self, numero, ogg):
        self.envois.append(("audio", ogg))


class CanalSansAudio(Canal):
    envoyer_audio = (
        None  # un canal qui ne sait pas envoyer d'audio (hasattr est faux ci-dessous)
    )


def lignes_prix(marche_id=None):
    base = [
        {
            "produit_id": 1,
            "produit": "Maïs",
            "marche_id": 7,
            "marche": "Marché de Dantokpa",
            "ville": "COTONOU",
            "prix_reference": Decimal("125.00"),
            "unite": "FCFA/kg",
            "source": "SIM",
            "collecte_le": date(2026, 12, 8),
        },
        {
            "produit_id": 1,
            "produit": "Maïs",
            "marche_id": 8,
            "marche": "Marché de Arzeke",
            "ville": "PARAKOU",
            "prix_reference": Decimal("160.00"),
            "unite": "FCFA/kg",
            "source": "SIM",
            "collecte_le": date(2026, 12, 8),
        },
    ]
    return [l for l in base if marche_id in (None, l["marche_id"])]


@pytest.fixture
def canal(monkeypatch):
    c = Canal()
    monkeypatch.setattr(bot, "canal", c)
    monkeypatch.setattr(bot, "MOTEUR_VOCAL", True)
    bot._deja_traites.clear()
    bot._menus.clear()
    produits = [
        {"produit_id": 1, "produit": "Maïs"},
        {"produit_id": 2, "produit": "Soja"},
    ]
    marches = [
        {"marche_id": 7, "marche": "Marché de Dantokpa", "ville": "COTONOU"},
        {"marche_id": 8, "marche": "Marché de Arzeke", "ville": "PARAKOU"},
    ]
    monkeypatch.setattr(bot.db, "produits", lambda: produits)
    monkeypatch.setattr(bot.db, "marches_menu", lambda pid: marches)
    monkeypatch.setattr(bot.db, "prix", lambda pid, mid=None: lignes_prix(mid))
    monkeypatch.setattr(
        pipeline.tts_francais, "synthetiser", lambda phrase: b"OggS-net"
    )
    monkeypatch.setattr(
        pipeline.nlu, "extraire", lambda texte, produits, villes, langue: Termes()
    )
    monkeypatch.setattr(pipeline.db, "marches", lambda: [])
    return c


def msg(id_, texte="", choix=""):
    return {"id": id_, "numero": "229", "texte": texte, "choix": choix, "audio": None}


def test_le_menu_d_accueil_propose_prix_et_net(canal):
    bot.traiter(msg("1", "Bonjour"))
    assert canal.envois == [MENU_ACCUEIL]


def test_choisir_le_net_propose_les_produits_du_net(canal):
    bot.traiter(msg("1", "Bonjour"))
    bot.traiter(msg("2", "2"))
    assert canal.envois[-1] == ("menu", ["np:1", "np:2"])


def test_apres_le_produit_net_les_villes_et_tous_les_marches(canal):
    bot.traiter(msg("1", choix="np:1"))
    assert canal.envois == [("menu", ["nm:1:7", "nm:1:8", "nm:1:0"])]


def test_net_dans_un_marche_texte_puis_audio_puis_menu(canal):
    bot.traiter(msg("1", choix="nm:1:7"))
    types = [e[0] for e in canal.envois]
    assert types == ["texte", "audio", "menu"]
    assert "Marché de Dantokpa" in canal.envois[0][1] and "100 kg" in canal.envois[0][1]
    assert canal.envois[1] == ("audio", b"OggS-net")
    assert canal.envois[2] == MENU_ACCUEIL


def test_net_tous_les_marches_compare_et_classe(canal):
    bot.traiter(msg("1", choix="nm:1:0"))
    texte = canal.envois[0][1]
    assert "Meilleur choix" in texte and texte.index("Arzeke") < texte.index("Dantokpa")
    assert canal.envois[-1] == MENU_ACCUEIL


def test_parcours_complet_par_numeros(canal):
    for i, reponse in enumerate(["Bonjour", "2", "1", "3"], start=1):
        bot.traiter(msg(str(i), reponse))
    assert "Meilleur choix" in canal.envois[3][1]
    assert canal.envois[-1] == MENU_ACCUEIL
    bot.traiter(msg("9", "1"))  # le menu d'accueil est revenu : 1 = voir un prix
    assert canal.envois[-1] == ("menu", ["p:1", "p:2"])


def test_phrase_libre_net_avec_quantite_repond_sans_passer_par_le_menu(
    canal, monkeypatch
):
    monkeypatch.setattr(
        pipeline.nlu,
        "extraire",
        lambda texte, produits, villes, langue: Termes(
            "Maïs", "Cotonou", intention="net", quantite_kg=300
        ),
    )
    monkeypatch.setattr(
        pipeline.db, "produits", lambda: [{"produit_id": 1, "produit": "Maïs"}]
    )
    monkeypatch.setattr(
        pipeline.db,
        "marches",
        lambda: [
            {
                "marche_id": 7,
                "marche": "Marché de Dantokpa",
                "ville": "COTONOU",
                "nom_normalise": MARCHES_RETENUS[0],
            }
        ],
    )
    monkeypatch.setattr(pipeline.db, "marches_menu", lambda pid: [])
    monkeypatch.setattr(pipeline.db, "prix", lambda pid, mid=None: lignes_prix(mid))
    bot.traiter(msg("1", "combien je gagne si je vends 300 kg de maïs à Cotonou"))
    assert "300 kg de Maïs vendus au Marché de Dantokpa" in canal.envois[0][1]
    assert [e[0] for e in canal.envois] == ["texte", "audio", "menu"]


def test_phrase_libre_net_sans_produit_propose_les_produits_du_net(canal, monkeypatch):
    monkeypatch.setattr(
        pipeline.nlu,
        "extraire",
        lambda texte, produits, villes, langue: Termes(None, None, intention="net"),
    )
    monkeypatch.setattr(
        pipeline.db, "produits", lambda: [{"produit_id": 1, "produit": "Maïs"}]
    )
    monkeypatch.setattr(pipeline.db, "marches", lambda: [])
    bot.traiter(msg("1", "combien je gagne ?"))
    assert canal.envois == [("menu", ["np:1"])]


def test_phrase_libre_net_produit_connu_propose_ses_villes_net(canal, monkeypatch):
    monkeypatch.setattr(
        pipeline.nlu,
        "extraire",
        lambda texte, produits, villes, langue: Termes("Maïs", None, intention="net"),
    )
    monkeypatch.setattr(
        pipeline.db, "produits", lambda: [{"produit_id": 1, "produit": "Maïs"}]
    )
    monkeypatch.setattr(pipeline.db, "marches", lambda: [])
    monkeypatch.setattr(pipeline.db, "prix", lambda pid, mid=None: [])
    bot.traiter(msg("1", "combien je gagne avec du maïs ?"))
    assert canal.envois == [("menu", ["nm:1:7", "nm:1:8", "nm:1:0"])]


def test_net_sans_prix_en_base_revient_au_menu_des_villes_du_net(canal, monkeypatch):
    monkeypatch.setattr(bot.db, "prix", lambda pid, mid=None: [])
    bot.traiter(msg("1", choix="nm:1:0"))
    assert canal.envois == [("menu", ["nm:1:7", "nm:1:8", "nm:1:0"])]


def test_net_impossible_revient_au_menu_d_accueil(canal, monkeypatch):
    inconnu = {**lignes_prix()[0], "marche": "Marché de Inconnu", "ville": "AILLEURS"}
    monkeypatch.setattr(bot.db, "prix", lambda pid, mid=None: [inconnu])
    bot.traiter(msg("1", choix="nm:1:0"))
    assert canal.envois == [MENU_ACCUEIL]


def test_voix_en_echec_le_texte_et_le_menu_sont_quand_meme_envoyes(canal, monkeypatch):
    def plante(phrase):
        raise RuntimeError("Gemini TTS hors service")

    monkeypatch.setattr(pipeline.tts_francais, "synthetiser", plante)
    bot.traiter(msg("1", choix="nm:1:7"))
    assert [e[0] for e in canal.envois] == ["texte", "menu"]


def test_canal_sans_audio_le_texte_et_le_menu_suffisent(canal, monkeypatch):
    class SansAudio:
        def __init__(self):
            self.envois = []

        def envoyer_texte(self, numero, texte):
            self.envois.append(("texte", texte))

        def envoyer_menu(self, numero, texte, bouton, titre_section, lignes):
            self.envois.append(("menu", [l["id"] for l in lignes]))

    sans = SansAudio()
    monkeypatch.setattr(bot, "canal", sans)
    bot.traiter(msg("1", choix="nm:1:7"))
    assert [e[0] for e in sans.envois] == ["texte", "menu"]


def test_produit_inconnu_pour_le_net_revient_aux_produits_du_net(canal, monkeypatch):
    monkeypatch.setattr(
        bot.db, "produits", lambda: [{"produit_id": 1, "produit": "Maïs"}]
    )
    bot.traiter(msg("1", choix="np:99"))
    assert canal.envois == [("menu", ["np:1"])]


def test_produit_du_net_sans_aucune_ville_previent_puis_propose_les_produits_du_net(
    canal, monkeypatch
):
    monkeypatch.setattr(bot.db, "marches_menu", lambda pid: [])
    bot.traiter(msg("1", choix="np:2"))
    assert canal.envois[0][0] == "texte"
    assert canal.envois[1] == ("menu", ["np:1", "np:2"])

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


MENU_ACCUEIL = ("menu", ["a:prix", "a:net"])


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


def test_question_ecrite_repondue_par_le_moteur_en_texte_puis_menu(canal, moteur):
    bot.traiter(ecrit("1", "quel est le prix du maïs ?"))
    assert canal.envois == [("texte", "Maïs : 125 FCFA/kg"), MENU_ACCUEIL]
    assert moteur["recus"] == ["quel est le prix du maïs ?"]


def test_salutation_sans_demande_renvoie_le_menu_d_accueil(canal, moteur):
    moteur["reponse"] = DemandeIncomplete()
    bot.traiter(ecrit("1", "bonjour"))
    assert canal.envois == [MENU_ACCUEIL]


def test_revenu_net_voulu_sans_produit_renvoie_les_produits_du_net(canal, moteur):
    moteur["reponse"] = DemandeIncomplete(intention="net")
    bot.traiter(ecrit("1", "combien je gagne ?"))
    assert canal.envois == [("menu", ["np:1", "np:2"])]


def test_revenu_net_produit_compris_renvoie_ses_villes_du_net(canal, moteur):
    moteur["reponse"] = DemandeIncomplete(produit_id=1, intention="net")
    bot.traiter(ecrit("1", "combien je gagne avec du maïs ?"))
    assert canal.envois == [("menu", ["nm:1:7", "nm:1:0"])]


def test_produit_compris_mais_aucun_prix_propose_ses_villes(canal, moteur):
    moteur["reponse"] = DemandeIncomplete(produit_id=1)
    bot.traiter(ecrit("1", "prix du maïs"))
    assert canal.envois == [("menu", ["m:1:7"])]


def test_echec_du_moteur_renvoie_le_menu_d_accueil(canal, moteur):
    moteur["reponse"] = ErreurMoteur("Gemini indisponible")
    bot.traiter(ecrit("1", "prix du maïs"))
    assert canal.envois == [MENU_ACCUEIL]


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
    assert canal.envois == [MENU_ACCUEIL]
    assert moteur["recus"] == []


def test_moteur_eteint_le_texte_libre_va_au_menu(canal, moteur, monkeypatch):
    monkeypatch.setattr(bot, "MOTEUR_VOCAL", False)
    bot.traiter(ecrit("1", "prix du maïs"))
    assert canal.envois == [MENU_ACCUEIL]
    assert moteur["recus"] == []


def test_apres_la_reponse_le_menu_en_attente_est_remplace_par_l_accueil(canal, moteur):
    bot._menus["229"] = ["p:1", "p:2"]
    bot.traiter(ecrit("1", "prix du maïs"))
    assert bot._menus["229"] == ["a:prix", "a:net"]


# ---------- note vocale : le texte part avant l'audio, et ne dépend pas de lui ----------


class CanalVocal(CanalFactice):
    def telecharger_audio(self, reference):
        return b"note"

    def envoyer_audio(self, numero, ogg):
        self.envois.append(("audio", ogg))


@pytest.fixture
def vocal(monkeypatch, canal):
    c = CanalVocal()
    monkeypatch.setattr(bot, "canal", c)
    return c


def note(id_):
    return {"id": id_, "numero": "229", "texte": "", "choix": "", "audio": "ref"}


def reponse_a_voix(c, voix):
    """Réponse dont l'audio est fabriqué par ``voix`` ; note dans ``c.envois`` quand il l'est."""

    def fabriquer():
        c.envois.append(("voix demandée",))
        return voix()

    return Reponse("Maïs : 125 FCFA/kg", None, Langue.FRANCAIS, voix=fabriquer)


def test_le_texte_part_avant_que_l_audio_soit_fabrique(vocal, monkeypatch):
    r = reponse_a_voix(vocal, lambda: b"OggS")
    monkeypatch.setattr(bot.pipeline, "repondre", lambda audio: r)
    bot.traiter(note("1"))
    assert vocal.envois == [
        ("texte", "Maïs : 125 FCFA/kg"),
        ("voix demandée",),
        ("audio", b"OggS"),
        MENU_ACCUEIL,
    ]


def test_audio_en_echec_le_texte_est_deja_parti(vocal, monkeypatch):
    def plante():
        raise RuntimeError("Kaggle hors service")

    r = reponse_a_voix(vocal, plante)
    monkeypatch.setattr(bot.pipeline, "repondre", lambda audio: r)
    bot.traiter(note("1"))
    assert vocal.envois == [
        ("texte", "Maïs : 125 FCFA/kg"),
        ("voix demandée",),
        MENU_ACCUEIL,
    ]


def test_audio_vide_rien_n_est_envoye_apres_le_texte(vocal, monkeypatch):
    r = reponse_a_voix(vocal, lambda: None)
    monkeypatch.setattr(bot.pipeline, "repondre", lambda audio: r)
    bot.traiter(note("1"))
    assert [e[0] for e in vocal.envois] == ["texte", "voix demandée", "menu"]


def test_reponse_avec_audio_deja_pret_est_envoyee_telle_quelle(vocal, monkeypatch):
    r = Reponse("Maïs : 125 FCFA/kg", b"OggS", Langue.YORUBA)
    monkeypatch.setattr(bot.pipeline, "repondre", lambda audio: r)
    bot.traiter(note("1"))
    assert vocal.envois == [
        ("texte", "Maïs : 125 FCFA/kg"),
        ("audio", b"OggS"),
        MENU_ACCUEIL,
    ]


def test_envoi_de_l_audio_refuse_le_texte_est_deja_parti(vocal, monkeypatch):
    def refuse(numero, ogg):
        raise OSError("GOWA refuse")

    monkeypatch.setattr(vocal, "envoyer_audio", refuse)
    r = Reponse("Maïs : 125 FCFA/kg", b"OggS", Langue.YORUBA)
    monkeypatch.setattr(bot.pipeline, "repondre", lambda audio: r)
    bot.traiter(note("1"))
    assert vocal.envois == [("texte", "Maïs : 125 FCFA/kg"), MENU_ACCUEIL]

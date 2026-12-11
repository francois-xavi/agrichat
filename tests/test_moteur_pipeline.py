from datetime import date
from decimal import Decimal

import pytest

from app.config import MARCHES_RETENUS
from app.moteur import pipeline
from app.moteur.modeles import DemandeIncomplete, ErreurMoteur, Langue, Termes
from app.moteur.routeur import Routage

PRODUITS = [
    {"produit_id": 1, "produit": "Maïs Grain Sec"},
    {"produit_id": 2, "produit": "Soja Grain Sec"},
]
MARCHES = [
    {
        "marche_id": 10,
        "marche": "Marché de Dantokpa",
        "ville": "COTONOU",
        "nom_normalise": MARCHES_RETENUS[0],
    },
    {
        "marche_id": 11,
        "marche": "Marché de N'Dali",
        "ville": "N'DALI",
        "nom_normalise": MARCHES_RETENUS[5],
    },
    {
        "marche_id": 99,
        "marche": "Marché de Autre",
        "ville": "AUTRE",
        "nom_normalise": "MARCHE DE HORS DEMO",
    },
]


def ligne(marche_id, marche, ville, prix):
    return {
        "produit_id": 1,
        "produit": "Maïs Grain Sec",
        "marche_id": marche_id,
        "marche": marche,
        "ville": ville,
        "collecte_le": date(2026, 11, 25),
        "source": "SIM",
        "prix_reference": Decimal(prix),
        "prix_min": Decimal(prix),
        "prix_max": Decimal(prix),
        "nb_observations": 1,
        "unite": "FCFA/kg",
    }


DANTOKPA = ligne(10, "Marché de Dantokpa", "COTONOU", "125.00")
NDALI = ligne(11, "Marché de N'Dali", "N'DALI", "100.00")


@pytest.fixture
def moteur(monkeypatch):
    """Remplace la base, le routeur, le NLU et les voix ; ``journal`` garde les appels."""
    etat = {
        "langue": Langue.FRANCAIS,
        "termes": Termes("mais", "Cotonou"),
        "lignes": [DANTOKPA, NDALI],
        "voix_fr": b"OggS-fr",
        "voix_yo": b"OggS-yo",
        "journal": [],
    }
    journal = etat["journal"]

    monkeypatch.setattr(pipeline.db, "produits", lambda: PRODUITS)
    monkeypatch.setattr(pipeline.db, "marches", lambda: MARCHES)
    monkeypatch.setattr(
        pipeline.db,
        "marches_menu",
        lambda pid: [m for m in MARCHES if m["nom_normalise"] in MARCHES_RETENUS],
    )

    def faux_prix(produit_id, marche_id=None):
        journal.append(("prix", produit_id, marche_id))
        return [l for l in etat["lignes"] if marche_id in (None, l["marche_id"])]

    monkeypatch.setattr(pipeline.db, "prix", faux_prix)
    monkeypatch.setattr(pipeline.audio, "vers_mp3_16k", lambda note: b"mp3:" + note)

    def faux_routeur(mp3, produits, villes):
        journal.append(("routeur", mp3, produits, villes))
        termes = etat["termes"] if etat["langue"] is Langue.FRANCAIS else Termes()
        return Routage(etat["langue"], termes)

    monkeypatch.setattr(pipeline.routeur, "router", faux_routeur)
    monkeypatch.setattr(
        pipeline.serveur_gpu,
        "transcrire",
        lambda note: journal.append(("stt", note)) or "texte yoruba",
    )

    def faux_nlu(texte, produits, villes, langue):
        journal.append(("nlu", texte, langue, produits, villes))
        return etat["termes"]

    monkeypatch.setattr(pipeline.nlu, "extraire", faux_nlu)
    monkeypatch.setattr(pipeline.redaction, "phrase_francais", lambda l: "phrase fr")
    monkeypatch.setattr(
        pipeline.redaction, "phrase_francais_marches", lambda ls: "phrase fr marches"
    )
    monkeypatch.setattr(pipeline.redaction, "phrase_yoruba", lambda l: "phrase yo")
    monkeypatch.setattr(
        pipeline.redaction, "phrase_yoruba_marches", lambda ls: "phrase yo marches"
    )

    def voix(cle, nom):
        def faux(phrase):
            journal.append((nom, phrase))
            if isinstance(etat[cle], Exception):
                raise etat[cle]
            return etat[cle]

        return faux

    monkeypatch.setattr(pipeline.tts_francais, "synthetiser", voix("voix_fr", "tts_fr"))
    monkeypatch.setattr(pipeline.serveur_gpu, "synthetiser", voix("voix_yo", "tts_yo"))
    return etat


def noms(journal):
    return [e[0] for e in journal]


# ---------- note vocale, un marché désigné ----------


def test_francais_de_bout_en_bout(moteur):
    r = pipeline.repondre(b"note")
    assert r.langue is Langue.FRANCAIS
    assert r.audio() == b"OggS-fr"
    assert "Maïs Grain Sec au Marché de Dantokpa (Cotonou)" in r.texte
    assert "125,00 FCFA/kg" in r.texte
    assert (
        "nouvelle recherche" not in r.texte
    )  # le menu d'accueil suit, envoyé par le bot
    assert ("prix", 1, 10) in moteur["journal"]
    assert ("tts_fr", "phrase fr") in moteur["journal"]
    assert not {"stt", "nlu", "tts_yo"} & set(noms(moteur["journal"]))


def test_le_routeur_recoit_le_mp3_et_seulement_les_marches_retenus(moteur):
    pipeline.repondre(b"note")
    _, mp3, produits, villes = moteur["journal"][0]
    assert mp3 == b"mp3:note"
    assert produits == ["Maïs Grain Sec", "Soja Grain Sec"]
    assert villes == [
        "Cotonou (marché de Dantokpa)",
        "N'Dali (marché de N'Dali)",
    ]


def test_yoruba_transcrit_comprend_puis_repond_en_yoruba(moteur):
    moteur["langue"] = Langue.YORUBA
    r = pipeline.repondre(b"note")
    assert r.langue is Langue.YORUBA
    assert r.audio() == b"OggS-yo"
    assert "125,00 FCFA/kg" in r.texte  # le texte, avec les chiffres, reste en français
    journal = moteur["journal"]
    assert ("stt", b"note") in journal  # le serveur GPU reçoit la note d'origine
    assert any(e[:3] == ("nlu", "texte yoruba", Langue.YORUBA) for e in journal)
    assert ("tts_yo", "phrase yo") in journal
    assert "tts_fr" not in noms(journal)


# ---------- ville absente, inconnue ou sans prix : tous les marchés ----------


def test_ville_absente_donne_le_prix_dans_chaque_marche(moteur):
    moteur["termes"] = Termes("mais", None)
    r = pipeline.repondre(b"note")
    assert "prix sur nos marchés de référence" in r.texte
    assert "Marché de Dantokpa (Cotonou) : 125,00 FCFA/kg" in r.texte
    assert "Marché de N'Dali (N'Dali) : 100,00 FCFA/kg" in r.texte
    assert "Pas de prix récent" not in r.texte
    assert ("prix", 1, None) in moteur["journal"]
    assert r.audio() == b"OggS-fr"
    assert ("tts_fr", "phrase fr marches") in moteur["journal"]  # la liste est lue


def test_marche_hors_demo_est_exclu_de_la_liste(moteur):
    moteur["lignes"] = [DANTOKPA, ligne(99, "Marché de Autre", "AUTRE", "300.00")]
    moteur["termes"] = Termes("mais", None)
    r = pipeline.repondre(b"note")
    assert "Dantokpa" in r.texte
    assert "Autre" not in r.texte


@pytest.mark.parametrize("ville", ["Lagos", "Marché de Autre"])
def test_ville_inconnue_est_signalee_puis_liste_des_marches(moteur, ville):
    moteur["termes"] = Termes("mais", ville)
    r = pipeline.repondre(b"note")
    assert f"Pas de prix récent à {ville}." in r.texte
    assert "Dantokpa" in r.texte and "N'Dali" in r.texte


def test_ville_sans_prix_pour_ce_produit_autre_marche_seul_reste_signale(moteur):
    moteur["lignes"] = [NDALI]  # rien à Cotonou
    r = pipeline.repondre(b"note")
    assert "Pas de prix récent à Cotonou." in r.texte
    assert "N'Dali (N'Dali) : 100,00 FCFA/kg" in r.texte
    r.audio()
    # La liste est lue, pas la phrase d'un marché « direct » : la ville demandée n'est pas celle-là.
    assert ("tts_fr", "phrase fr marches") in moteur["journal"]


def test_un_seul_marche_suivi_et_aucune_ville_citee_reponse_directe(moteur):
    moteur["lignes"] = [NDALI]
    moteur["termes"] = Termes("mais", None)
    r = pipeline.repondre(b"note")
    assert "Maïs Grain Sec au Marché de N'Dali (N'Dali) : 100,00 FCFA/kg." in r.texte
    r.audio()
    assert ("tts_fr", "phrase fr") in moteur["journal"]


def test_yoruba_plusieurs_marches_texte_et_audio(moteur):
    moteur["langue"] = Langue.YORUBA
    moteur["termes"] = Termes("mais", None)
    r = pipeline.repondre(b"note")
    assert "Dantokpa" in r.texte and "N'Dali" in r.texte
    assert r.audio() == b"OggS-yo"
    assert ("tts_yo", "phrase yo marches") in moteur["journal"]
    assert "tts_fr" not in noms(moteur["journal"])


# ---------- le texte est prêt avant l'audio, et ne dépend pas de lui ----------


def test_la_voix_n_est_fabriquee_qu_a_la_demande(moteur):
    r = pipeline.repondre(b"note")
    assert r.audio_ogg is None
    assert "125,00 FCFA/kg" in r.texte
    assert not {"tts_fr", "tts_yo"} & set(
        noms(moteur["journal"])
    )  # rien n'a été synthétisé
    assert r.audio() == b"OggS-fr"
    assert ("tts_fr", "phrase fr") in moteur["journal"]


# ---------- demande inexploitable ----------


@pytest.mark.parametrize(
    "termes", [Termes(), Termes(None, "Cotonou"), Termes("riz", "Cotonou")]
)
def test_produit_inconnu_ou_absent(moteur, termes):
    moteur["termes"] = termes
    with pytest.raises(DemandeIncomplete) as e:
        pipeline.repondre(b"note")
    assert e.value.produit_id is None


def test_produit_sans_aucun_prix_propose_les_villes_du_produit(moteur):
    moteur["lignes"] = []
    with pytest.raises(DemandeIncomplete) as e:
        pipeline.repondre(b"note")
    assert e.value.produit_id == 1


def test_echec_du_routeur_remonte(moteur, monkeypatch):
    def refus(mp3, produits, villes):
        raise ErreurMoteur("langue non prise en charge")

    monkeypatch.setattr(pipeline.routeur, "router", refus)
    with pytest.raises(ErreurMoteur):
        pipeline.repondre(b"note")


# ---------- la voix ne bloque jamais le texte ----------


def test_voix_en_echec_le_texte_part_quand_meme(moteur):
    moteur["voix_fr"] = ErreurMoteur("saturé")
    r = pipeline.repondre(b"note")
    assert "125,00 FCFA/kg" in r.texte
    assert r.audio() is None


def test_redaction_yoruba_refusee_le_texte_part_sans_audio(moteur, monkeypatch):
    moteur["langue"] = Langue.YORUBA

    def refus(ligne):
        raise ErreurMoteur("phrase yoruba : chiffres interdits")

    monkeypatch.setattr(pipeline.redaction, "phrase_yoruba", refus)
    r = pipeline.repondre(b"note")
    assert "Maïs Grain Sec" in r.texte
    assert r.audio() is None
    assert "tts_yo" not in noms(moteur["journal"])


# ---------- message écrit ----------


def test_message_ecrit_un_marche_texte_seul(moteur):
    r = pipeline.repondre_texte("prix du maïs à Cotonou ?")
    assert r.langue is Langue.FRANCAIS
    assert r.voix is None and r.audio() is None
    assert "Maïs Grain Sec au Marché de Dantokpa (Cotonou) : 125,00 FCFA/kg." in r.texte
    journal = moteur["journal"]
    assert not {"routeur", "stt", "tts_fr", "tts_yo"} & set(noms(journal))
    _, texte, langue, produits, villes = next(e for e in journal if e[0] == "nlu")
    assert (texte, langue) == ("prix du maïs à Cotonou ?", Langue.FRANCAIS)
    assert produits == ["Maïs Grain Sec", "Soja Grain Sec"]
    assert villes[0] == "Cotonou (marché de Dantokpa)"


def test_message_ecrit_sans_ville_donne_tous_les_marches(moteur):
    moteur["termes"] = Termes("mais", None)
    r = pipeline.repondre_texte("quel est le prix du maïs ?")
    assert "Marché de Dantokpa (Cotonou) : 125,00 FCFA/kg" in r.texte
    assert "Marché de N'Dali (N'Dali) : 100,00 FCFA/kg" in r.texte
    assert r.audio() is None


def test_message_ecrit_sans_produit_demande_le_menu(moteur):
    moteur["termes"] = Termes()
    with pytest.raises(DemandeIncomplete) as e:
        pipeline.repondre_texte("bonjour")
    assert e.value.produit_id is None


@pytest.mark.parametrize("texte", ["", "   ", "\n"])
def test_message_vide_ne_sollicite_pas_le_modele(moteur, texte):
    with pytest.raises(DemandeIncomplete):
        pipeline.repondre_texte(texte)
    assert moteur["journal"] == []

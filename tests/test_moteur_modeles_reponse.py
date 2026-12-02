from app.moteur.modeles import Langue, Reponse


def test_audio_deja_pret_n_appelle_pas_la_voix():
    appels = []
    r = Reponse(
        "t", b"OggS", Langue.FRANCAIS, voix=lambda: appels.append(1) or b"autre"
    )
    assert r.audio() == b"OggS"
    assert appels == []


def test_audio_differe_est_fabrique_a_la_demande():
    appels = []
    r = Reponse("t", None, Langue.FRANCAIS, voix=lambda: appels.append(1) or b"OggS")
    assert appels == []
    assert r.audio() == b"OggS"
    assert appels == [1]


def test_sans_audio_ni_voix():
    assert Reponse("t", None, Langue.FRANCAIS).audio() is None


def test_la_voix_ne_compte_ni_dans_la_comparaison_ni_dans_l_affichage():
    avec = Reponse("t", None, Langue.FRANCAIS, voix=lambda: b"x")
    assert avec == Reponse("t", None, Langue.FRANCAIS)
    assert "voix" not in repr(avec)
